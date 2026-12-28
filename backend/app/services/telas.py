"""Valida a tela contra as permissões e busca os dados. A IA não participa daqui."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Campo, Cartao, Conta, Transacao, Usuario
from app.services import tela_spec as spec
from app.services.permissoes import campos_visiveis, filtrar, pode

# destino do atalho -> (recurso, ação) exigidos
DESTINOS = {
    "extrato": ("transacoes", "ver"),
    "transferir": ("transacoes", "transferir"),
    "boleto": ("transacoes", "pagar_boleto"),
    "cartoes": ("cartoes", "ver"),
}


def _exigencias(bloco) -> tuple[str, str, set[str]]:
    """Recurso, ação e campos que o bloco precisa para existir."""
    if isinstance(bloco, spec.Atalho):
        return *DESTINOS[bloco.destino], set()
    if isinstance(bloco, spec.Resumo) and bloco.medida == "saldo":
        return "contas", "ver", {"saldo"}
    if isinstance(bloco, spec.Lista) and bloco.fonte == "cartoes":
        return "cartoes", "ver", {"final", "bloqueado"}
    return "transacoes", "ver", {"data", "descricao", "categoria", "valor"}


def permitido(usuario: Usuario, bloco) -> bool:
    recurso, acao, campos = _exigencias(bloco)
    if not pode(usuario, recurso, acao):
        return False
    return not campos or campos <= campos_visiveis(usuario, recurso).keys()


def contexto_para_ia(sessao: Session, usuario: Usuario) -> dict:
    """Só a estrutura do que o usuário pode ver e fazer. Nenhum valor."""
    recursos = {}
    for recurso in ("contas", "transacoes", "cartoes"):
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
    if filtro.sentido == "saida":
        consulta = consulta.where(Transacao.valor_centavos < 0)
    elif filtro.sentido == "entrada":
        consulta = consulta.where(Transacao.valor_centavos > 0)
    return list(sessao.scalars(consulta.order_by(Transacao.data.desc(), Transacao.id.desc())))


def montar(sessao: Session, usuario: Usuario, conta: Conta, tela: spec.TelaSpec) -> list[dict]:
    """Preenche os blocos com dados atuais, sempre filtrados pelas permissões."""
    blocos = []
    for bloco in tela.blocos:
        if not permitido(usuario, bloco):  # a permissão pode ter mudado desde a criação
            continue
        saida = {"tipo": bloco.tipo, "titulo": bloco.titulo}
        if isinstance(bloco, spec.Atalho):
            saida["destino"] = bloco.destino
        elif isinstance(bloco, spec.Resumo):
            if bloco.medida == "saldo":
                saida |= {"valor": conta.saldo_centavos, "formato": "dinheiro"}
            else:
                itens = _transacoes(sessao, conta, bloco.filtro)
                if bloco.medida == "quantidade":
                    saida |= {"valor": len(itens), "formato": "numero"}
                else:
                    total = abs(sum(t.valor_centavos for t in itens))
                    saida |= {"valor": total, "formato": "dinheiro"}
        elif isinstance(bloco, spec.PorCategoria):
            totais: dict[str, int] = {}
            for t in _transacoes(sessao, conta, bloco.filtro):
                if t.valor_centavos < 0:
                    totais[t.categoria] = totais.get(t.categoria, 0) - t.valor_centavos
            saida["itens"] = [
                {"categoria": c, "valor": v}
                for c, v in sorted(totais.items(), key=lambda par: -par[1])
            ]
        elif bloco.fonte == "cartoes":
            cartoes = sessao.scalars(select(Cartao).where(Cartao.conta_id == conta.id))
            saida["fonte"] = "cartoes"
            saida["itens"] = [
                filtrar(usuario, "cartoes", {"id": c.id, "final": c.final, "bloqueado": c.bloqueado})
                for c in cartoes
            ]
        else:
            saida["fonte"] = "transacoes"
            saida["itens"] = [
                filtrar(
                    usuario,
                    "transacoes",
                    {
                        "id": t.id,
                        "data": t.data.isoformat(),
                        "descricao": t.descricao,
                        "categoria": t.categoria,
                        "valor": t.valor_centavos,
                    },
                )
                for t in _transacoes(sessao, conta, bloco.filtro)[: bloco.limite]
            ]
        blocos.append(saida)
    return blocos
