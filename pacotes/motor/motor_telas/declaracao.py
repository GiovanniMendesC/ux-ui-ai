"""Cada app descreve o que existe nele: recursos, campos, ações e perfis.

Os campos são anotados no próprio modelo de dados com `campo`. Coluna sem anotação não existe
para a biblioteca: esquecer esconde, não vaza.

`sincronizar` copia a declaração para as tabelas de acesso, que é de onde as permissões são
lidas. A declaração é a fonte: o que for alterado só no banco de dados é desfeito.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from sqlalchemy import select
from sqlalchemy.orm import Session, mapped_column

from motor_telas.modelos import Campo, NivelAcesso, Perfil, Permissao, PermissaoCampo

_CHAVE = "motor_telas"
VER = "ver"
TIPOS = ("texto", "numero", "dinheiro", "data", "booleano", "opcao")


@dataclass(frozen=True)
class _Anotacao:
    rotulo: str
    sensivel: bool
    nome: str | None
    tipo: str | None
    opcoes: tuple


def campo(
    rotulo: str,
    *args,
    sensivel: bool,
    nome: str | None = None,
    tipo: str | None = None,
    opcoes: list[str] | None = None,
    **kwargs,
):
    """`mapped_column` que também apresenta a coluna à biblioteca.

    `nome` e `tipo` só são precisos quando não dá para tirar da coluna (o nome público de
    `valor_centavos` é `valor`, e o tipo é dinheiro). `sensivel` é obrigatório de propósito.
    """
    anotacao = _Anotacao(rotulo, sensivel, nome, tipo, tuple(opcoes or ()))
    return mapped_column(*args, info={_CHAVE: anotacao}, **kwargs)


@dataclass(frozen=True)
class CampoDeclarado:
    nome: str
    rotulo: str
    tipo: str
    sensivel: bool
    opcoes: tuple = ()


@dataclass(frozen=True)
class Calculado:
    """Campo que não é coluna.

    Sem `de`, o valor vem pronto do `buscar` e o campo entra no catálogo como os outros. Com `de`,
    é calculado a partir daquele campo e só existe para quem o vê.
    """

    nome: str
    rotulo: str
    tipo: str
    sensivel: bool = False
    de: str | None = None
    calcular: Callable[[dict], object] | None = None
    opcoes: tuple = ()
    exige: tuple = ()  # campos de outros recursos ("recurso.campo") que também precisam ser visíveis
    rotulo_do_valor: str = "{}"  # como o valor aparece num gráfico
    # (opção, "positivo" ou "negativo"): dividido por este campo, o gráfico põe lado a lado
    tons: tuple = ()


def _tipo_da_coluna(coluna) -> str:
    if isinstance(getattr(coluna.type, "enum_class", None), type):
        return "opcao"
    tipo = coluna.type.python_type
    if issubclass(tipo, bool):
        return "booleano"
    if issubclass(tipo, int):
        return "numero"
    if issubclass(tipo, date):
        return "data"
    if issubclass(tipo, (str, Enum)):
        return "texto"
    raise TypeError(f"Informe o tipo de {coluna.table.name}.{coluna.key}")


@dataclass
class Recurso:
    modelo: type
    # Devolve os registros de quem está logado, já na ordem de exibição, com os nomes públicos.
    buscar: Callable[[Session, object], list[dict]] | None = None
    descricao: str = ""  # vai para a IA
    essenciais: list[str] = field(default_factory=list)  # sem eles o recurso não é mostrado
    data: str | None = None  # campo usado em períodos e no agrupamento no tempo
    mensal: bool = False  # um registro por mês
    valor: str | None = None  # o que se soma quando o pedido não diz
    agrupar_padrao: str | None = None
    dividir_padrao: str | None = None  # usado nas colunas empilhadas
    # O valor é negativo para saída: ao somar, mostra o tamanho e não o sinal.
    magnitude: bool = False
    filtro_ao_somar: dict[str, str] = field(default_factory=dict)  # evita somar entradas e saídas
    tom: str = "negativo"  # cor do gráfico no tempo: "positivo" ou "negativo"
    como_item: Callable[[dict], dict] | None = None  # quando é juntado a outra lista
    calculados: list[Calculado] = field(default_factory=list)
    ignorados: list[str] = field(default_factory=list)  # colunas que ficam de fora de propósito
    acoes: list[str] = field(default_factory=list)  # além de "ver"

    @property
    def nome(self) -> str:
        return self.modelo.__tablename__

    def campos(self) -> list[CampoDeclarado]:
        declarados = []
        for coluna in self.modelo.__table__.columns:
            if anotacao := coluna.info.get(_CHAVE):
                tipo = anotacao.tipo or _tipo_da_coluna(coluna)
                opcoes = anotacao.opcoes
                if not opcoes and (enum := getattr(coluna.type, "enum_class", None)):
                    opcoes = tuple(item.value for item in enum)
                declarados.append(
                    CampoDeclarado(
                        anotacao.nome or coluna.key,
                        anotacao.rotulo,
                        tipo,
                        anotacao.sensivel,
                        opcoes,
                    )
                )
        declarados += [
            CampoDeclarado(c.nome, c.rotulo, c.tipo, c.sensivel, c.opcoes)
            for c in self.calculados
            if not c.de
        ]
        return declarados

    def derivados(self) -> list[Calculado]:
        return [c for c in self.calculados if c.de]

    def sem_classificacao(self) -> list[str]:
        """Colunas que ninguém decidiu mostrar nem esconder. Chaves estrangeiras não contam."""
        return [
            coluna.key
            for coluna in self.modelo.__table__.columns
            if _CHAVE not in coluna.info
            and not coluna.foreign_keys
            and coluna.key not in self.ignorados
        ]


@dataclass
class PerfilDeclarado:
    pode: dict[str, list[str]]  # recurso -> ações
    excecoes: dict[str, str] = field(default_factory=dict)  # "recurso.campo" -> nível


@dataclass
class App:
    nome: str
    recursos: list[Recurso]
    perfis: dict[str, PerfilDeclarado]
    descricao: str = ""  # vai para a IA
    atalhos: dict[str, tuple[str, str]] = field(default_factory=dict)  # destino -> recurso, ação

    def recurso(self, nome: str) -> Recurso | None:
        return next((r for r in self.recursos if r.nome == nome), None)

    def __post_init__(self) -> None:
        """Erro de digitação na declaração aparece ao subir o app, não como tela incompleta."""
        recursos = {r.nome: r for r in self.recursos}
        campos = set()
        for recurso in self.recursos:
            nomes = [c.nome for c in recurso.campos()]
            if len(nomes) != len(set(nomes)):
                raise ValueError(f"Campo repetido em {recurso.nome}")
            if desconhecidos := {c.tipo for c in recurso.campos()} - set(TIPOS):
                raise ValueError(f"Tipo desconhecido em {recurso.nome}: {desconhecidos}")
            campos |= {f"{recurso.nome}.{nome}" for nome in nomes}
            todos = {*nomes, *(c.nome for c in recurso.derivados())}
            citados = [
                *recurso.essenciais,
                *(c.de for c in recurso.derivados()),
                *recurso.filtro_ao_somar,
                recurso.data,
                recurso.valor,
                recurso.agrupar_padrao,
                recurso.dividir_padrao,
            ]
            if faltam := {c for c in citados if c} - todos:
                raise ValueError(f"{recurso.nome}: campos não declarados {faltam}")

        for destino, (recurso, acao) in self.atalhos.items():
            if recurso not in recursos or acao not in {VER, *recursos[recurso].acoes}:
                raise ValueError(f"Atalho {destino}: {recurso}.{acao} não declarado")

        for nome_perfil, perfil in self.perfis.items():
            for recurso, acoes in perfil.pode.items():
                if recurso not in recursos:
                    raise ValueError(f"Perfil {nome_perfil}: recurso {recurso} não declarado")
                if invalidas := set(acoes) - {VER, *recursos[recurso].acoes}:
                    raise ValueError(f"Perfil {nome_perfil}: ações não declaradas {invalidas}")
            for chave, nivel in perfil.excecoes.items():
                if chave not in campos:
                    raise ValueError(f"Perfil {nome_perfil}: campo {chave} não declarado")
                NivelAcesso(nivel)


def _sincronizar_campos(sessao: Session, app: App) -> tuple[dict[str, Campo], bool]:
    atuais = {f"{c.recurso}.{c.nome}": c for c in sessao.scalars(select(Campo))}
    finais, mudou = {}, False
    for recurso in app.recursos:
        for declarado in recurso.campos():
            chave = f"{recurso.nome}.{declarado.nome}"
            registro = atuais.pop(chave, None)
            if registro is None:
                registro = Campo(recurso=recurso.nome, nome=declarado.nome)
                sessao.add(registro)
                mudou = True
            for atributo in ("rotulo", "tipo", "sensivel"):
                if getattr(registro, atributo) != getattr(declarado, atributo):
                    setattr(registro, atributo, getattr(declarado, atributo))
                    mudou = True
            finais[chave] = registro
    if atuais:  # deixaram de ser declarados
        ids = [c.id for c in atuais.values()]
        for excecao in sessao.scalars(
            select(PermissaoCampo).where(PermissaoCampo.campo_id.in_(ids))
        ):
            sessao.delete(excecao)
        for registro in atuais.values():
            sessao.delete(registro)
        mudou = True
    sessao.flush()
    return finais, mudou


def _sincronizar_perfis(sessao: Session, app: App, campos: dict[str, Campo]) -> bool:
    perfis = {p.nome: p for p in sessao.scalars(select(Perfil))}
    mudou = False
    for nome in {*perfis, *app.perfis}:
        # Perfil que saiu da declaração continua existindo (há usuários nele), mas sem acesso.
        declarado = app.perfis.get(nome, PerfilDeclarado(pode={}))
        perfil = perfis.get(nome)
        if perfil is None:
            perfil = Perfil(nome=nome)
            sessao.add(perfil)
            mudou = True

        desejadas = [(r, a) for r, acoes in declarado.pode.items() for a in acoes]
        existentes = {(p.recurso, p.acao): p for p in perfil.permissoes}
        for chave, permissao in existentes.items():
            if chave not in desejadas:
                perfil.permissoes.remove(permissao)
                mudou = True
        for recurso, acao in desejadas:
            if (recurso, acao) not in existentes:
                perfil.permissoes.append(Permissao(recurso=recurso, acao=acao))
                mudou = True

        niveis = {campos[chave].id: NivelAcesso(n) for chave, n in declarado.excecoes.items()}
        atuais = {e.campo_id: e for e in perfil.excecoes}
        for campo_id, excecao in atuais.items():
            if campo_id not in niveis:
                perfil.excecoes.remove(excecao)
                mudou = True
        for chave, nivel in declarado.excecoes.items():
            registro = campos[chave]
            excecao = atuais.get(registro.id)
            if excecao is None:
                perfil.excecoes.append(PermissaoCampo(campo=registro, nivel=NivelAcesso(nivel)))
                mudou = True
            elif excecao.nivel != NivelAcesso(nivel):
                excecao.nivel = NivelAcesso(nivel)
                mudou = True
    return mudou


def sincronizar(sessao: Session, app: App) -> bool:
    """Deixa as tabelas de acesso iguais à declaração. Devolve se algo mudou."""
    campos, mudou_campos = _sincronizar_campos(sessao, app)
    mudou_perfis = _sincronizar_perfis(sessao, app, campos)
    sessao.commit()
    return mudou_campos or mudou_perfis
