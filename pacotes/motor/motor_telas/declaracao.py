"""Cada app descreve o que existe nele: recursos, campos, ações e perfis.

Os campos são anotados no próprio modelo de dados com `campo`. Coluna sem anotação não existe
para a biblioteca: esquecer esconde, não vaza.

`sincronizar` copia a declaração para as tabelas de acesso, que é de onde as permissões são
lidas. A declaração é a fonte: o que for alterado só no banco de dados é desfeito.
"""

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


def campo(
    rotulo: str, *args, sensivel: bool, nome: str | None = None, tipo: str | None = None, **kwargs
):
    """`mapped_column` que também apresenta a coluna à biblioteca.

    `nome` e `tipo` só são precisos quando não dá para tirar da coluna (o nome público de
    `valor_centavos` é `valor`, e o tipo é dinheiro). `sensivel` é obrigatório de propósito.
    """
    anotacao = _Anotacao(rotulo, sensivel, nome, tipo)
    return mapped_column(*args, info={_CHAVE: anotacao}, **kwargs)


@dataclass(frozen=True)
class CampoDeclarado:
    nome: str
    rotulo: str
    tipo: str
    sensivel: bool


@dataclass(frozen=True)
class Calculado:
    """Campo que não é coluna: vem de outro registro ou é calculado pelo app."""

    nome: str
    rotulo: str
    tipo: str
    sensivel: bool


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
                declarados.append(
                    CampoDeclarado(
                        anotacao.nome or coluna.key, anotacao.rotulo, tipo, anotacao.sensivel
                    )
                )
        declarados += [
            CampoDeclarado(c.nome, c.rotulo, c.tipo, c.sensivel) for c in self.calculados
        ]
        return declarados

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
