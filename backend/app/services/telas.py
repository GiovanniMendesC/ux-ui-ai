"""Valida a tela contra as permissões e busca os dados. A IA não participa daqui."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.banco import dados_investimento
from app.models import (
    Campo,
    Cartao,
    Conta,
    Investimento,
    Rendimento,
    Transacao,
    Usuario,
)
from app.services import tela_spec as spec
from app.services.permissoes import campos_visiveis, filtrar, pode

# destino do atalho -> (recurso, ação) exigidos
DESTINOS = {
    "extrato": ("transacoes", "ver"),
    "transferir": ("transacoes", "transferir"),
    "boleto": ("transacoes", "pagar_boleto"),
    "cartoes": ("cartoes", "ver"),
    "investimentos": ("investimentos", "ver"),
}


def _exigencias(bloco) -> tuple[str, str, set[str]]:
    """Recurso, ação e campos que o bloco precisa para existir."""
    if isinstance(bloco, spec.Atalho):
        return *DESTINOS[bloco.destino], set()
    if isinstance(bloco, spec.Resumo) and bloco.medida == "saldo":
        return "contas", "ver", {"saldo"}
    if isinstance(bloco, spec.Lista) and bloco.fonte == "cartoes":
        return "cartoes", "ver", {"final", "bloqueado"}
    if isinstance(bloco, spec.Resumo) and bloco.medida == "investido":
        return "investimentos", "ver", {"valor"}
    if isinstance(bloco, spec.Lista) and bloco.fonte == "investimentos":
        return "investimentos", "ver", {"nome", "valor"}
    if isinstance(bloco, spec.Composicao) and bloco.fonte == "investimentos":
        return "investimentos", "ver", {"nome", "valor"}
    if isinstance(bloco, spec.Colunas) and bloco.dados == "rendimentos":
        return "investimentos", "ver", {"nome", "valor"}
    return "transacoes", "ver", {"data", "descricao", "categoria", "valor"}


def ve_rendimentos(usuario: Usuario) -> bool:
    return pode(usuario, "investimentos", "ver") and {"nome", "valor"} <= (
        campos_visiveis(usuario, "investimentos").keys()
    )


def permitido(usuario: Usuario, bloco) -> bool:
    recurso, acao, campos = _exigencias(bloco)
    filtro = getattr(bloco, "filtro", None)
    usa_cartao = getattr(bloco, "fonte", None) == "cartoes" or bool(filtro and filtro.cartao)
    if usa_cartao and not (
        pode(usuario, "cartoes", "ver") and "final" in campos_visiveis(usuario, "cartoes")
    ):
        return False
    if not pode(usuario, recurso, acao):
        return False
    return not campos or campos <= campos_visiveis(usuario, recurso).keys()


def limpar(usuario: Usuario, blocos: list) -> tuple[list, bool]:
    """Tira o que o perfil não pode ver. Devolve os blocos e se algo foi retirado."""
    ficam, retirou = [], False
    for bloco in blocos:
        if isinstance(bloco, spec.Abas):
            abas = []
            for aba in bloco.abas:
                dentro, saiu = limpar(usuario, aba.blocos)
                retirou = retirou or saiu
                if dentro:
                    abas.append(aba.model_copy(update={"blocos": dentro}))
            if abas:
                ficam.append(bloco.model_copy(update={"abas": abas}))
        elif not permitido(usuario, bloco):
            retirou = True
        elif isinstance(bloco, spec.Lista) and bloco.rendimentos and not ve_rendimentos(usuario):
            ficam.append(bloco.model_copy(update={"rendimentos": False}))
            retirou = True
        else:
            ficam.append(bloco)
    return ficam, retirou


def contexto_para_ia(sessao: Session, usuario: Usuario) -> dict:
    """Só a estrutura do que o usuário pode ver e fazer. Nenhum valor."""
    recursos = {}
    for recurso in ("contas", "transacoes", "cartoes", "investimentos"):
        if not pode(usuario, recurso, "ver"):
            continue
        visiveis = campos_visiveis(usuario, recurso)
        catalogo = sessao.scalars(select(Campo).where(Campo.recurso == recurso))
        recursos[recurso] = {
            "campos": [
                {"nome": c.nome, "rotulo": c.rotulo, "tipo": c.tipo}
                for c in catalogo
                if c.nome in visiveis
            ],
            "acoes": sorted(p.acao for p in usuario.perfil.permissoes if p.recurso == recurso),
        }
    return {"recursos": recursos, "categorias": spec.CATEGORIAS}


def _transacoes(sessao: Session, conta: Conta, filtro: spec.Filtro) -> list[Transacao]:
    consulta = select(Transacao).where(Transacao.conta_id == conta.id)
    hoje = date.today()
    if filtro.periodo == "mes_atual":
        consulta = consulta.where(Transacao.data >= hoje.replace(day=1))
    elif filtro.periodo == "ultimos_30_dias":
        consulta = consulta.where(Transacao.data >= hoje - timedelta(days=30))
    if filtro.categoria:
        consulta = consulta.where(Transacao.categoria == filtro.categoria)
    if filtro.cartao:
        consulta = consulta.where(Transacao.cartao.has(Cartao.final == filtro.cartao))
    if filtro.sentido == "saida":
        consulta = consulta.where(Transacao.valor_centavos < 0)
    elif filtro.sentido == "entrada":
        consulta = consulta.where(Transacao.valor_centavos > 0)
    return list(sessao.scalars(consulta.order_by(Transacao.data.desc(), Transacao.id.desc())))


def _investimentos(sessao: Session, conta: Conta) -> list[Investimento]:
    consulta = select(Investimento).where(Investimento.conta_id == conta.id)
    return list(sessao.scalars(consulta.order_by(Investimento.valor_centavos.desc())))


def _por_categoria(transacoes: list[Transacao]) -> list[tuple[str, int]]:
    """Quanto saiu em cada categoria, da maior para a menor."""
    totais: dict[str, int] = {}
    for t in transacoes:
        if t.valor_centavos < 0:
            totais[t.categoria] = totais.get(t.categoria, 0) - t.valor_centavos
    return sorted(totais.items(), key=lambda par: -par[1])


def _por_cartao(transacoes: list[Transacao]) -> list[dict]:
    """Quanto saiu em cada cartão. Pix e boleto não têm cartão e ficam de fora."""
    totais: dict[Cartao, int] = {}
    for t in transacoes:
        if t.cartao and t.valor_centavos < 0:
            totais[t.cartao] = totais.get(t.cartao, 0) - t.valor_centavos
    return [
        {"chave": c.id, "rotulo": f"Cartão final {c.final}", "valor": v}
        for c, v in sorted(totais.items(), key=lambda par: -par[1])
    ]


def _periodo(data: date, agrupar: str) -> date:
    """Primeiro dia da semana (segunda) ou do mês."""
    return data.replace(day=1) if agrupar == "mes" else data - timedelta(days=data.weekday())


def _seguinte(inicio: date, agrupar: str) -> date:
    if agrupar == "mes":
        return (inicio + timedelta(days=32)).replace(day=1)
    return inicio + timedelta(weeks=1)


MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def _por_periodo(
    transacoes: list[Transacao], agrupar: str, parte=lambda t: t.categoria
) -> list[dict]:
    """Soma por semana ou mês, incluindo os vazios, no máximo os 8 últimos.

    `partes` separa cada um, por padrão por categoria, para o gráfico empilhado.
    """
    periodos: dict[date, dict[str, int]] = {}
    for t in transacoes:
        partes = periodos.setdefault(_periodo(t.data, agrupar), {})
        chave = parte(t)
        partes[chave] = partes.get(chave, 0) + abs(t.valor_centavos)
    if not periodos:
        return []
    inicio, ultimo = min(periodos), max(periodos)
    itens = []
    while inicio <= ultimo:
        partes = periodos.get(inicio, {})
        itens.append(
            {
                "rotulo": MESES[inicio.month - 1] if agrupar == "mes" else f"{inicio:%d/%m}",
                "valor": sum(partes.values()),
                "partes": [{"chave": c, "valor": v} for c, v in partes.items()],
            }
        )
        inicio = _seguinte(inicio, agrupar)
    return itens[-8:]


def _rendimentos(sessao: Session, conta: Conta, periodo: str) -> list[Rendimento]:
    consulta = (
        select(Rendimento)
        .join(Rendimento.investimento)
        .where(Investimento.conta_id == conta.id)
        .order_by(Rendimento.mes, Rendimento.valor_centavos.desc())
    )
    hoje = date.today()
    if periodo == "mes_atual":
        consulta = consulta.where(Rendimento.mes >= hoje.replace(day=1))
    elif periodo == "ultimos_30_dias":
        consulta = consulta.where(Rendimento.mes >= (hoje - timedelta(days=30)).replace(day=1))
    return list(sessao.scalars(consulta))


def _rendimento_por_mes(rendimentos: list[Rendimento]) -> list[dict]:
    totais: dict[date, int] = {}
    for r in rendimentos:
        totais[r.mes] = totais.get(r.mes, 0) + r.valor_centavos
    return [
        {"rotulo": MESES[mes.month - 1], "valor": v, "partes": []}
        for mes, v in sorted(totais.items())
    ][-8:]


def _dados_lancamento(t: Transacao) -> dict:
    return {
        "id": t.id,
        "data": t.data.isoformat(),
        "descricao": t.descricao,
        "categoria": t.categoria,
        "valor": t.valor_centavos,
        "cartao": t.cartao.final if t.cartao else None,
    }


NOMES_DOS_MESES = (
    "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro"
).split()


def _extrato_por_mes(
    sessao: Session, usuario: Usuario, conta: Conta, bloco: spec.Lista
) -> list[dict]:
    """Um grupo por mês, do mais recente ao mais antigo, com os totais de cada um.

    O limite do bloco não vale aqui: cortaria meses ao meio e os totais não bateriam.
    """
    filtro = bloco.filtro
    meses: dict[date, tuple[list[Transacao], list[Rendimento]]] = {}
    for t in _transacoes(sessao, conta, filtro):
        meses.setdefault(t.data.replace(day=1), ([], []))[0].append(t)
    # Rendimento não é gasto, nem tem categoria ou cartão: com esses filtros fica de fora.
    juntar = (
        bloco.rendimentos
        and ve_rendimentos(usuario)
        and not (filtro.categoria or filtro.cartao or filtro.sentido == "saida")
    )
    if juntar:
        for r in _rendimentos(sessao, conta, filtro.periodo):
            meses.setdefault(r.mes, ([], []))[1].append(r)

    grupos = []
    for mes, (lancamentos, rendimentos) in sorted(meses.items(), reverse=True)[:12]:
        itens = [filtrar(usuario, "transacoes", _dados_lancamento(t)) for t in lancamentos]
        # Rendimento é do mês inteiro, por isso vai sem data.
        itens += [
            {
                "id": f"rendimento-{r.id}",
                "descricao": f"Rendimento {r.investimento.nome}",
                "categoria": "Investimentos",
                "valor": r.valor_centavos,
            }
            for r in rendimentos
        ]
        grupos.append(
            {
                "rotulo": f"{NOMES_DOS_MESES[mes.month - 1]} {mes.year}",
                "entradas": sum(t.valor_centavos for t in lancamentos if t.valor_centavos > 0),
                "saidas": -sum(t.valor_centavos for t in lancamentos if t.valor_centavos < 0),
                "rendimento": sum(r.valor_centavos for r in rendimentos) if juntar else None,
                "itens": itens,
            }
        )
    return grupos


def _aparencia(bloco: spec.Visual) -> dict:
    largura = bloco.largura
    # Lista e número grande não cabem em meia tela.
    if isinstance(bloco, spec.Lista) or (isinstance(bloco, spec.Resumo) and bloco.tamanho == "grande"):
        largura = "inteira"
    return {
        "subtitulo": bloco.subtitulo,
        "largura": largura,
        "tamanho": bloco.tamanho,
        "cor": bloco.cor,
        "efeito": bloco.efeito,
    }


def montar(sessao: Session, usuario: Usuario, conta: Conta, pedidos: list) -> list[dict]:
    """Preenche os blocos com dados atuais, sempre filtrados pelas permissões."""
    blocos = []
    for bloco in pedidos:
        if isinstance(bloco, spec.Abas):
            abas = [
                {"titulo": a.titulo, "blocos": montar(sessao, usuario, conta, a.blocos)}
                for a in bloco.abas
            ]
            abas = [a for a in abas if a["blocos"]]
            if abas:
                blocos.append({"tipo": "abas", "titulo": bloco.titulo, "abas": abas})
            continue
        if not permitido(usuario, bloco):  # a permissão pode ter mudado desde a criação
            continue
        saida = {"tipo": bloco.tipo, "titulo": bloco.titulo} | _aparencia(bloco)
        if isinstance(bloco, spec.Lista):
            saida["estilo"] = bloco.estilo
        if isinstance(bloco, spec.Atalho):
            saida["destino"] = bloco.destino
        elif isinstance(bloco, spec.Resumo):
            if bloco.medida == "saldo":
                saida |= {"valor": conta.saldo_centavos, "formato": "dinheiro"}
            elif bloco.medida == "investido":
                total = sum(i.valor_centavos for i in _investimentos(sessao, conta))
                saida |= {"valor": total, "formato": "dinheiro"}
            else:
                itens = _transacoes(sessao, conta, bloco.filtro)
                if bloco.medida == "quantidade":
                    saida |= {"valor": len(itens), "formato": "numero"}
                else:
                    total = abs(sum(t.valor_centavos for t in itens))
                    saida |= {"valor": total, "formato": "dinheiro"}
        elif isinstance(bloco, spec.PorCategoria):
            saida["itens"] = [
                {"categoria": c, "valor": v}
                for c, v in _por_categoria(_transacoes(sessao, conta, bloco.filtro))
            ]
        elif isinstance(bloco, spec.Colunas):
            saida |= {"forma": bloco.forma, "agrupar": bloco.agrupar, "dados": bloco.dados}
            if bloco.dados == "rendimentos":
                saida["agrupar"] = "mes"
                saida["itens"] = _rendimento_por_mes(
                    _rendimentos(sessao, conta, bloco.filtro.periodo)
                )
            elif bloco.dados == "entradas_saidas":
                filtro = bloco.filtro.model_copy(update={"sentido": None})
                saida["itens"] = _por_periodo(
                    _transacoes(sessao, conta, filtro),
                    bloco.agrupar,
                    parte=lambda t: "Entradas" if t.valor_centavos > 0 else "Saídas",
                )
            else:
                # Sem sentido definido, o gráfico é de gastos: somar entradas e saídas enganaria.
                sentido = bloco.filtro.sentido or "saida"
                filtro = bloco.filtro.model_copy(update={"sentido": sentido})
                saida["itens"] = _por_periodo(_transacoes(sessao, conta, filtro), bloco.agrupar)
        elif isinstance(bloco, spec.Composicao):
            saida["fonte"] = bloco.fonte
            saida["forma"] = bloco.forma
            if bloco.fonte == "gastos":
                saida["itens"] = [
                    {"chave": c, "rotulo": c, "valor": v}
                    for c, v in _por_categoria(_transacoes(sessao, conta, bloco.filtro))
                ]
            elif bloco.fonte == "cartoes":
                saida["itens"] = _por_cartao(_transacoes(sessao, conta, bloco.filtro))
            else:
                saida["itens"] = [
                    {"chave": i.id, "rotulo": i.nome, "valor": i.valor_centavos}
                    for i in _investimentos(sessao, conta)
                ]
        elif bloco.fonte == "cartoes":
            cartoes = sessao.scalars(select(Cartao).where(Cartao.conta_id == conta.id))
            saida["fonte"] = "cartoes"
            saida["itens"] = [
                filtrar(usuario, "cartoes", {"id": c.id, "final": c.final, "bloqueado": c.bloqueado})
                for c in cartoes
            ]
        elif bloco.fonte == "investimentos":
            saida["fonte"] = "investimentos"
            saida["itens"] = [
                filtrar(usuario, "investimentos", dados_investimento(i))
                for i in _investimentos(sessao, conta)[: bloco.limite]
            ]
        else:
            saida["fonte"] = "transacoes"
            if bloco.agrupar or bloco.rendimentos:
                saida["itens"] = []
                saida["grupos"] = _extrato_por_mes(sessao, usuario, conta, bloco)
            else:
                saida["itens"] = [
                    filtrar(usuario, "transacoes", _dados_lancamento(t))
                    for t in _transacoes(sessao, conta, bloco.filtro)[: bloco.limite]
                ]
        blocos.append(saida)
    return blocos
