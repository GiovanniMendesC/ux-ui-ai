"""Confere cada bloco contra a declaração e as permissões, e busca os dados.

A IA não participa daqui. Regra principal: campo oculto ou mascarado não filtra, não agrupa nem
é somado, porque o resultado revelaria o valor escondido.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy.orm import Session

from motor_telas.declaracao import VER, App, Recurso
from motor_telas.modelos import NivelAcesso, Usuario
from motor_telas.permissoes import campos_visiveis, filtrar, pode
from motor_telas.tela import FORMAS_DE_PARTES, FORMAS_NO_TEMPO, Abas, Atalho, Consulta

MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
NOMES_DOS_MESES = (
    "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro"
).split()

SEM_PERMISSAO, INVALIDO = "sem_permissao", "invalido"


@dataclass(frozen=True)
class _Campo:
    nome: str
    tipo: str
    opcoes: tuple
    nivel: NivelAcesso
    rotulo_do_valor: str = "{}"
    tons: tuple = ()


def _campos(app: App, usuario: Usuario, recurso: Recurso) -> dict[str, _Campo]:
    """Os campos que este usuário alcança no recurso, inclusive os calculados."""
    if not pode(usuario, recurso.nome, VER):
        return {}
    visiveis = campos_visiveis(usuario, recurso.nome)
    calculados = {c.nome: c for c in recurso.calculados}

    def liberado(nome: str) -> bool:
        for exigido in getattr(calculados.get(nome), "exige", ()):
            outro, campo = exigido.split(".")
            if not pode(usuario, outro, VER) or campo not in campos_visiveis(usuario, outro):
                return False
        return True

    campos = {
        c.nome: _Campo(
            c.nome, c.tipo, c.opcoes, visiveis[c.nome],
            getattr(calculados.get(c.nome), "rotulo_do_valor", "{}"),
        )
        for c in recurso.campos()
        if c.nome in visiveis and liberado(c.nome)
    }
    for c in recurso.derivados():
        if c.de in campos and liberado(c.nome):
            campos[c.nome] = _Campo(
                c.nome, c.tipo, c.opcoes, campos[c.de].nivel, c.rotulo_do_valor, c.tons
            )
    return campos


def _resolver(recurso: Recurso, bloco: Consulta) -> dict:
    """Preenche o que a IA deixou para o padrão do recurso."""
    agrupar, dividir, mostrar, por = bloco.agrupar, bloco.dividir, bloco.mostrar, bloco.por
    if mostrar in FORMAS_NO_TEMPO:
        agrupar = agrupar or recurso.data
        if agrupar != recurso.data:  # só o tempo vira colunas; o resto vira barras
            mostrar = "barras"
        elif mostrar == "empilhadas":
            dividir = dividir or recurso.dividir_padrao
    if mostrar in (*FORMAS_DE_PARTES, "barras"):
        agrupar = agrupar or recurso.agrupar_padrao
    if recurso.mensal:
        por = "mes"
    soma = bloco.operacao == "soma" and mostrar != "lista"
    medida = (bloco.campo or recurso.valor) if soma else None
    return {
        "mostrar": mostrar, "agrupar": agrupar, "dividir": dividir, "por": por,
        "soma": soma, "medida": medida,
    }


def _problema_da_consulta(app: App, usuario: Usuario, bloco: Consulta) -> str | None:
    recurso = app.recurso(bloco.fonte)
    if recurso is None:
        return INVALIDO
    campos = _campos(app, usuario, recurso)
    if not campos or not set(recurso.essenciais) <= campos.keys():
        return SEM_PERMISSAO
    plano = _resolver(recurso, bloco)
    declarados = {c.nome for c in recurso.campos()} | {c.nome for c in recurso.derivados()}

    usados = [f.campo for f in bloco.filtros]
    por_mes = bloco.mostrar == "lista" and plano["agrupar"]
    if plano["mostrar"] != "lista" or por_mes:
        usados += [plano["agrupar"], plano["dividir"], plano["medida"]]
    if por_mes:  # os totais de cada mês somam o valor
        if plano["agrupar"] != recurso.data or not recurso.valor:
            return INVALIDO
        usados.append(recurso.valor)
    if bloco.periodo != "tudo":
        usados.append(recurso.data or "")
    for nome in (u for u in usados if u is not None):
        if nome not in declarados:
            return INVALIDO
        if nome not in campos or campos[nome].nivel != NivelAcesso.TOTAL:
            return SEM_PERMISSAO

    for filtro in bloco.filtros:
        opcoes = campos[filtro.campo].opcoes
        if opcoes and filtro.igual.casefold() not in {o.casefold() for o in opcoes}:
            return INVALIDO
    if plano["mostrar"] in (*FORMAS_DE_PARTES, "barras") and not plano["agrupar"]:
        return INVALIDO
    if plano["mostrar"] in FORMAS_NO_TEMPO and not plano["agrupar"]:
        return INVALIDO
    if plano["soma"] and (
        not plano["medida"] or campos[plano["medida"]].tipo not in ("dinheiro", "numero")
    ):
        return INVALIDO
    return None


def problema(app: App, usuario: Usuario, bloco) -> str | None:
    """Por que o bloco não pode existir para este usuário, se não puder."""
    if isinstance(bloco, Atalho):
        if bloco.destino not in app.atalhos:
            return INVALIDO
        return None if pode(usuario, *app.atalhos[bloco.destino]) else SEM_PERMISSAO
    return _problema_da_consulta(app, usuario, bloco)


def _juntaveis(app: App, usuario: Usuario, bloco: Consulta) -> list[Recurso]:
    """Recursos que podem entrar na lista por mês."""
    recursos = [app.recurso(nome) for nome in bloco.juntar]
    return [
        r
        for r in recursos
        if r and r.como_item and r.data
        and {r.data, r.valor, *r.essenciais} <= _campos(app, usuario, r).keys()
    ]


def limpar(app: App, usuario: Usuario, blocos: list) -> tuple[list, set[str]]:
    """Tira o que não pode existir. Devolve os blocos e os motivos do que saiu."""
    ficam, motivos = [], set()
    for bloco in blocos:
        if isinstance(bloco, Abas):
            abas = []
            for aba in bloco.abas:
                dentro, saiu = limpar(app, usuario, aba.blocos)
                motivos |= saiu
                if dentro:
                    abas.append(aba.model_copy(update={"blocos": dentro}))
            if abas:
                ficam.append(bloco.model_copy(update={"abas": abas}))
        elif motivo := problema(app, usuario, bloco):
            motivos.add(motivo)
        elif isinstance(bloco, Consulta) and bloco.juntar:
            aceitos = [r.nome for r in _juntaveis(app, usuario, bloco)]
            if len(aceitos) < len(bloco.juntar):
                motivos.add(SEM_PERMISSAO)
            ficam.append(bloco.model_copy(update={"juntar": aceitos}))
        else:
            ficam.append(bloco)
    return ficam, motivos


def contexto_para_ia(app: App, usuario: Usuario) -> dict:
    """Só a estrutura do que o usuário pode ver e fazer. Nenhum registro."""
    recursos = {}
    for recurso in app.recursos:
        campos = _campos(app, usuario, recurso)
        if not campos or not set(recurso.essenciais) <= campos.keys():
            continue
        rotulos = {c.nome: c.rotulo for c in [*recurso.campos(), *recurso.derivados()]}
        descricao = {
            "campos": [
                {"nome": c.nome, "rotulo": rotulos[c.nome], "tipo": c.tipo}
                | ({"opcoes": list(c.opcoes)} if c.opcoes else {})
                | ({} if c.nivel == NivelAcesso.TOTAL else {"apenas_exibir": True})
                for c in campos.values()
                if c.nome != "id"
            ]
        }
        if recurso.descricao:
            descricao["descricao"] = recurso.descricao
        recursos[recurso.nome] = descricao
    atalhos = [destino for destino, exige in app.atalhos.items() if pode(usuario, *exige)]
    return {"recursos": recursos, "atalhos": atalhos}


# ---- execução ----------------------------------------------------------------------------


def _registros(app: App, sessao: Session, usuario: Usuario, recurso: Recurso) -> list[dict]:
    registros = recurso.buscar(sessao, usuario)
    for derivado in recurso.derivados():
        registros = [r | {derivado.nome: derivado.calcular(r)} for r in registros]
    return registros


def _data(valor) -> date:
    return valor if isinstance(valor, date) else date.fromisoformat(valor)


def _no_periodo(recurso: Recurso, registros: list[dict], periodo: str) -> list[dict]:
    if periodo == "tudo":
        return registros
    hoje = date.today()
    inicio = hoje.replace(day=1) if periodo == "mes_atual" else hoje - timedelta(days=30)
    if recurso.mensal:
        inicio = inicio.replace(day=1)
    return [r for r in registros if _data(r[recurso.data]) >= inicio]


def _igual(valor, procurado: str) -> bool:
    if isinstance(valor, bool):
        return valor == (procurado.casefold() in ("sim", "true", "verdadeiro"))
    return valor is not None and str(valor).casefold() == procurado.casefold()


def _filtrados(recurso: Recurso, registros: list[dict], filtros: list, periodo: str) -> list[dict]:
    for filtro in filtros:
        registros = [r for r in registros if _igual(r[filtro.campo], filtro.igual)]
    return _no_periodo(recurso, registros, periodo)


def _medir(recurso: Recurso, registros: list[dict], medida: str | None) -> int:
    if medida is None:
        return len(registros)
    total = sum(r[medida] for r in registros)
    return abs(total) if recurso.magnitude else total


def _agrupar(registros: list[dict], chave) -> dict:
    grupos: dict = {}
    for r in registros:
        if (valor := chave(r)) is not None:  # sem valor (Pix não tem cartão) fica de fora
            grupos.setdefault(valor, []).append(r)
    return grupos


def _por_valor(recurso: Recurso, registros: list[dict], plano: dict) -> list[tuple]:
    """Uma linha por valor do campo agrupado, da maior para a menor."""
    grupos = _agrupar(registros, lambda r: r[plano["agrupar"]])
    totais = [(k, _medir(recurso, rs, plano["medida"])) for k, rs in grupos.items()]
    return sorted(totais, key=lambda par: -par[1])


def _inicio(data: date, por: str) -> date:
    """Primeiro dia da semana (segunda) ou do mês."""
    return data.replace(day=1) if por == "mes" else data - timedelta(days=data.weekday())


def _seguinte(inicio: date, por: str) -> date:
    if por == "mes":
        return (inicio + timedelta(days=32)).replace(day=1)
    return inicio + timedelta(weeks=1)


def _no_tempo(recurso: Recurso, registros: list[dict], plano: dict) -> list[dict]:
    """Um item por semana ou mês, incluindo os vazios, no máximo os 8 últimos."""
    por, dividir = plano["por"], plano["dividir"]
    periodos = _agrupar(registros, lambda r: _inicio(_data(r[recurso.data]), por))
    if not periodos:
        return []
    inicio, ultimo = min(periodos), max(periodos)
    itens = []
    while inicio <= ultimo:
        dentro = periodos.get(inicio, [])
        partes = _agrupar(dentro, lambda r: r[dividir]) if dividir else {}
        itens.append(
            {
                "rotulo": MESES[inicio.month - 1] if por == "mes" else f"{inicio:%d/%m}",
                "valor": _medir(recurso, dentro, plano["medida"]),
                "partes": [
                    {"chave": str(chave), "valor": _medir(recurso, rs, plano["medida"])}
                    for chave, rs in partes.items()
                ],
            }
        )
        inicio = _seguinte(inicio, por)
    return itens[-8:]


def _item(app: App, usuario: Usuario, recurso: Recurso, registro: dict) -> dict:
    """O registro como sai da API: só o que o usuário pode ver."""
    liberados = _campos(app, usuario, recurso)
    dados = filtrar(usuario, recurso.nome, registro)
    return {nome: valor for nome, valor in dados.items() if nome in liberados}


def _por_mes(
    app: App, sessao: Session, usuario: Usuario, bloco: Consulta, recurso: Recurso,
    registros: list[dict],
) -> list[dict]:
    """Um grupo por mês, do mais recente ao mais antigo, com os totais de cada um.

    O limite do bloco não vale aqui: cortaria meses ao meio e os totais não bateriam.
    """
    meses: dict[date, dict] = {}

    def do_mes(dia) -> dict:
        return meses.setdefault(_data(dia).replace(day=1), {"proprios": [], "juntados": []})

    for r in registros:
        do_mes(r[recurso.data])["proprios"].append(r)
    # Com filtro, o que viesse de outro recurso não respeitaria o recorte pedido.
    recortado = any(
        not (recurso.filtro_ao_somar.get(f.campo) and f.igual != recurso.filtro_ao_somar[f.campo])
        for f in bloco.filtros
    )
    juntados = [] if recortado else _juntaveis(app, usuario, bloco)
    for outro in juntados:
        for r in _no_periodo(outro, _registros(app, sessao, usuario, outro), bloco.periodo):
            do_mes(r[outro.data])["juntados"].append((outro.como_item(r), r[outro.valor]))

    grupos = []
    for mes, dados in sorted(meses.items(), reverse=True)[:12]:
        valores = [r[recurso.valor] for r in dados["proprios"]]
        itens = [_item(app, usuario, recurso, r) for r in dados["proprios"]]
        itens += [item for item, _ in dados["juntados"]]
        grupos.append(
            {
                "rotulo": f"{NOMES_DOS_MESES[mes.month - 1]} {mes.year}",
                "entradas": sum(v for v in valores if v > 0),
                "saidas": -sum(v for v in valores if v < 0),
                "rendimento": sum(v for _, v in dados["juntados"]) if juntados else None,
                "itens": itens,
            }
        )
    return grupos


def _aparencia(bloco, resumo: bool = False) -> dict:
    largura = bloco.largura
    # Lista e número grande não cabem em meia tela.
    lista = isinstance(bloco, Consulta) and bloco.mostrar == "lista"
    if lista or (resumo and bloco.tamanho == "grande"):
        largura = "inteira"
    return {
        "subtitulo": bloco.subtitulo,
        "largura": largura,
        "tamanho": bloco.tamanho,
        "cor": bloco.cor,
        "efeito": bloco.efeito,
    }


def _executar(app: App, sessao: Session, usuario: Usuario, bloco: Consulta) -> dict:
    recurso = app.recurso(bloco.fonte)
    campos = _campos(app, usuario, recurso)
    plano = _resolver(recurso, bloco)
    mostrar = plano["mostrar"]
    saida = {"titulo": bloco.titulo} | _aparencia(bloco, resumo=mostrar == "numero")

    filtros = list(bloco.filtros)
    citados = {f.campo for f in filtros} | {plano["agrupar"], plano["dividir"]}
    registros = _registros(app, sessao, usuario, recurso)
    # Sem recorte definido, somar entradas e saídas enganaria: vale o padrão do recurso.
    if plano["soma"] and plano["medida"] == recurso.valor:
        for campo, padrao in recurso.filtro_ao_somar.items():
            if campo not in citados and campo in campos:
                registros = [r for r in registros if _igual(r[campo], padrao)]
    registros = _filtrados(recurso, registros, filtros, bloco.periodo)

    if mostrar == "lista":
        saida |= {"tipo": "lista", "fonte": recurso.nome, "estilo": bloco.estilo}
        if plano["agrupar"]:
            grupos = _por_mes(app, sessao, usuario, bloco, recurso, registros)
            return saida | {"itens": [], "grupos": grupos}
        itens = [_item(app, usuario, recurso, r) for r in registros[: bloco.limite]]
        return saida | {"itens": itens}

    if mostrar == "numero":
        dinheiro = plano["soma"] and campos[plano["medida"]].tipo == "dinheiro"
        return saida | {
            "tipo": "resumo",
            "valor": _medir(recurso, registros, plano["medida"]),
            "formato": "dinheiro" if dinheiro else "numero",
        }

    if mostrar in FORMAS_NO_TEMPO:
        dividir = plano["dividir"]
        series = None
        if dividir and mostrar != "empilhadas" and campos[dividir].tons:
            series = [{"chave": chave, "tom": tom} for chave, tom in campos[dividir].tons]
        return saida | {
            "tipo": "colunas", "forma": mostrar, "agrupar": plano["por"], "tom": recurso.tom,
            "series": series, "dividir": dividir, "itens": _no_tempo(recurso, registros, plano),
        }

    totais = _por_valor(recurso, registros, plano)
    rotulo = campos[plano["agrupar"]].rotulo_do_valor
    if mostrar == "barras":
        itens = [{"categoria": rotulo.format(k), "valor": v} for k, v in totais]
        return saida | {"tipo": "por_categoria", "itens": itens}
    return saida | {
        "tipo": "composicao",
        "forma": "barra" if mostrar == "proporcao" else mostrar,
        "campo": plano["agrupar"],
        "itens": [{"chave": k, "rotulo": rotulo.format(k), "valor": v} for k, v in totais if v > 0],
    }


def montar(app: App, sessao: Session, usuario: Usuario, blocos: list) -> list[dict]:
    """Preenche os blocos com dados atuais, sempre filtrados pelas permissões."""
    saida = []
    for bloco in blocos:
        if isinstance(bloco, Abas):
            abas = [
                {"titulo": a.titulo, "blocos": montar(app, sessao, usuario, a.blocos)}
                for a in bloco.abas
            ]
            abas = [a for a in abas if a["blocos"]]
            if abas:
                saida.append({"tipo": "abas", "titulo": bloco.titulo, "abas": abas})
        elif problema(app, usuario, bloco):  # a permissão pode ter mudado desde a criação
            continue
        elif isinstance(bloco, Atalho):
            saida.append(
                {"tipo": "atalho", "titulo": bloco.titulo, "destino": bloco.destino}
                | _aparencia(bloco)
            )
        else:
            saida.append(_executar(app, sessao, usuario, bloco))
    return saida
