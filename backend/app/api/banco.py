"""Rotas do banco fictício. Toda saída de dados passa pelas permissões."""

from datetime import date

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import (
    Campo,
    Cartao,
    Conta,
    Investimento,
    TipoTransacao,
    Transacao,
    Usuario,
)
from app.services.permissoes import campos_visiveis, filtrar, pode

router = APIRouter(prefix="/api")


def usuario_atual(
    x_usuario_id: int = Header(), sessao: Session = Depends(get_session)
) -> Usuario:
    """Login SIMULADO: confia no cabeçalho. Usar apenas em ambiente local."""
    usuario = sessao.get(Usuario, x_usuario_id)
    if usuario is None:
        raise HTTPException(401, "Usuário desconhecido")
    return usuario


def exigir(recurso: str, acao: str):
    def verificar(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if not pode(usuario, recurso, acao):
            raise HTTPException(403, f"Sem permissão para {acao} {recurso}")
        return usuario

    return verificar


def conta_do_usuario(sessao: Session, usuario: Usuario) -> Conta:
    """Cada pessoa só enxerga a própria conta."""
    conta = sessao.scalar(select(Conta).where(Conta.titular_id == usuario.id))
    if conta is None:
        raise HTTPException(404, "Usuário sem conta")
    return conta


def dados_conta(c: Conta) -> dict:
    return {
        "id": c.id,
        "agencia": c.agencia,
        "numero": c.numero,
        "saldo": c.saldo_centavos,
        "limite_transferencia": c.limite_transferencia_centavos,
    }


def dados_transacao(t: Transacao) -> dict:
    return {
        "id": t.id,
        "data": t.data.isoformat(),
        "tipo": t.tipo.value,
        "descricao": t.descricao,
        "categoria": t.categoria,
        "valor": t.valor_centavos,
        "cartao": t.cartao.final if t.cartao else None,
    }


def dados_cartao(c: Cartao) -> dict:
    return {"id": c.id, "final": c.final, "bloqueado": c.bloqueado}


def dados_investimento(i: Investimento) -> dict:
    return {
        "id": i.id,
        "nome": i.nome,
        "tipo": i.tipo,
        "aplicado": i.aplicado_centavos,
        "valor": i.valor_centavos,
        "vencimento": i.vencimento.isoformat() if i.vencimento else None,
    }


def listagem(sessao: Session, usuario: Usuario, recurso: str, registros: list[dict]) -> dict:
    visiveis = campos_visiveis(usuario, recurso)
    catalogo = sessao.scalars(select(Campo).where(Campo.recurso == recurso).order_by(Campo.id))
    return {
        "campos": [
            {"nome": c.nome, "rotulo": c.rotulo, "tipo": c.tipo}
            for c in catalogo
            if c.nome in visiveis
        ],
        "acoes": sorted(p.acao for p in usuario.perfil.permissoes if p.recurso == recurso),
        "itens": [filtrar(usuario, recurso, r) for r in registros],
    }


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/usuarios")
def listar_usuarios(sessao: Session = Depends(get_session)) -> list[dict]:
    """Só para a escolha de perfil do login simulado."""
    return [
        {"id": u.id, "nome": u.nome}
        for u in sessao.scalars(select(Usuario).order_by(Usuario.id))
    ]


@router.get("/permissoes")
def ver_permissoes(usuario: Usuario = Depends(usuario_atual)) -> dict[str, list[str]]:
    """O que o perfil pode fazer: o front usa para montar a navegação."""
    permissoes: dict[str, list[str]] = {}
    for p in usuario.perfil.permissoes:
        permissoes.setdefault(p.recurso, []).append(p.acao)
    return permissoes


@router.get("/investimentos")
def listar_investimentos(
    usuario: Usuario = Depends(exigir("investimentos", "ver")),
    sessao: Session = Depends(get_session),
) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    investimentos = sessao.scalars(
        select(Investimento)
        .where(Investimento.conta_id == conta.id)
        .order_by(Investimento.valor_centavos.desc())
    )
    return listagem(
        sessao, usuario, "investimentos", [dados_investimento(i) for i in investimentos]
    )


@router.get("/conta")
def ver_conta(
    usuario: Usuario = Depends(exigir("contas", "ver")),
    sessao: Session = Depends(get_session),
) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    return listagem(sessao, usuario, "contas", [dados_conta(conta)])


@router.get("/transacoes")
def extrato(
    usuario: Usuario = Depends(exigir("transacoes", "ver")),
    sessao: Session = Depends(get_session),
) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    transacoes = sessao.scalars(
        select(Transacao)
        .where(Transacao.conta_id == conta.id)
        .order_by(Transacao.data.desc(), Transacao.id.desc())
    )
    return listagem(sessao, usuario, "transacoes", [dados_transacao(t) for t in transacoes])


@router.get("/cartoes")
def listar_cartoes(
    usuario: Usuario = Depends(exigir("cartoes", "ver")),
    sessao: Session = Depends(get_session),
) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    cartoes = sessao.scalars(select(Cartao).where(Cartao.conta_id == conta.id).order_by(Cartao.id))
    return listagem(sessao, usuario, "cartoes", [dados_cartao(c) for c in cartoes])


class Pagamento(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    valor_centavos: int = Field(gt=0, le=100_000_000, strict=True)


class Transferencia(Pagamento):
    destino: str = Field(min_length=1, max_length=100)


class Boleto(Pagamento):
    codigo: str = Field(min_length=1, max_length=60)


def debitar(
    sessao: Session, usuario: Usuario, conta: Conta, tipo: TipoTransacao,
    descricao: str, categoria: str, valor: int,
) -> dict:
    # O saldo é conferido no próprio UPDATE: dois pedidos simultâneos não o deixam negativo.
    resultado = sessao.execute(
        update(Conta)
        .where(Conta.id == conta.id, Conta.saldo_centavos >= valor)
        .values(saldo_centavos=Conta.saldo_centavos - valor)
    )
    if resultado.rowcount != 1:
        raise HTTPException(409, "Saldo insuficiente")
    transacao = Transacao(
        conta_id=conta.id, tipo=tipo, descricao=descricao,
        categoria=categoria, valor_centavos=-valor, data=date.today(),
    )
    sessao.add(transacao)
    sessao.commit()
    return filtrar(usuario, "transacoes", dados_transacao(transacao))


@router.post("/transferencias", status_code=201)
def transferir(
    pedido: Transferencia,
    usuario: Usuario = Depends(exigir("transacoes", "transferir")),
    sessao: Session = Depends(get_session),
) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    limite = conta.limite_transferencia_centavos
    if limite is not None and pedido.valor_centavos > limite:
        raise HTTPException(409, "Valor acima do seu limite por transferência")
    return debitar(
        sessao, usuario, conta, TipoTransacao.PIX,
        f"Pix para {pedido.destino}", "Transferência", pedido.valor_centavos,
    )


@router.post("/boletos", status_code=201)
def pagar_boleto(
    pedido: Boleto,
    usuario: Usuario = Depends(exigir("transacoes", "pagar_boleto")),
    sessao: Session = Depends(get_session),
) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    return debitar(
        sessao, usuario, conta, TipoTransacao.BOLETO,
        f"Boleto {pedido.codigo}", "Contas", pedido.valor_centavos,
    )


def mudar_cartao(sessao: Session, usuario: Usuario, cartao_id: int, bloqueado: bool) -> dict:
    conta = conta_do_usuario(sessao, usuario)
    cartao = sessao.get(Cartao, cartao_id)
    if cartao is None or cartao.conta_id != conta.id:
        raise HTTPException(404, "Cartão não encontrado")
    cartao.bloqueado = bloqueado
    sessao.commit()
    return filtrar(usuario, "cartoes", dados_cartao(cartao))


@router.post("/cartoes/{cartao_id}/bloquear")
def bloquear_cartao(
    cartao_id: int,
    usuario: Usuario = Depends(exigir("cartoes", "bloquear")),
    sessao: Session = Depends(get_session),
) -> dict:
    return mudar_cartao(sessao, usuario, cartao_id, True)


@router.post("/cartoes/{cartao_id}/desbloquear")
def desbloquear_cartao(
    cartao_id: int,
    usuario: Usuario = Depends(exigir("cartoes", "desbloquear")),
    sessao: Session = Depends(get_session),
) -> dict:
    return mudar_cartao(sessao, usuario, cartao_id, False)
