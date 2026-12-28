"""Rotas da loja. Toda saída de dados passa pelas permissões."""

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Campo, Cliente, Simcard, StatusSimcard, Usuario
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


def dados_cliente(c: Cliente) -> dict:
    return {
        "id": c.id,
        "nome": c.nome,
        "cpf": c.cpf,
        "telefone": c.telefone,
        "cadastrado_por": c.cadastrado_por.nome,
    }


def dados_simcard(s: Simcard) -> dict:
    return {
        "id": s.id,
        "iccid": s.iccid,
        "status": s.status.value,
        "cliente": s.cliente.nome if s.cliente else None,
        "liberado_por": s.liberado_por.nome if s.liberado_por else None,
    }


def listagem(sessao: Session, usuario: Usuario, recurso: str, registros: list[dict]) -> dict:
    visiveis = campos_visiveis(usuario, recurso)
    catalogo = sessao.scalars(select(Campo).where(Campo.recurso == recurso).order_by(Campo.id))
    return {
        "campos": [{"nome": c.nome, "rotulo": c.rotulo} for c in catalogo if c.nome in visiveis],
        "acoes": sorted(p.acao for p in usuario.perfil.permissoes if p.recurso == recurso),
        "itens": [filtrar(usuario, recurso, r) for r in registros],
    }


@router.get("/usuarios")
def listar_usuarios(sessao: Session = Depends(get_session)) -> list[dict]:
    """Só para a escolha de perfil do login simulado."""
    return [
        {"id": u.id, "nome": u.nome}
        for u in sessao.scalars(select(Usuario).order_by(Usuario.id))
    ]


@router.get("/clientes")
def listar_clientes(
    usuario: Usuario = Depends(exigir("clientes", "ver")),
    sessao: Session = Depends(get_session),
) -> dict:
    clientes = sessao.scalars(select(Cliente).order_by(Cliente.id))
    return listagem(sessao, usuario, "clientes", [dados_cliente(c) for c in clientes])


@router.get("/simcards")
def listar_simcards(
    usuario: Usuario = Depends(exigir("simcards", "ver")),
    sessao: Session = Depends(get_session),
) -> dict:
    chips = sessao.scalars(select(Simcard).order_by(Simcard.id))
    return listagem(sessao, usuario, "simcards", [dados_simcard(s) for s in chips])


class NovoCliente(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str = Field(min_length=1, max_length=100)
    cpf: str = Field(min_length=1, max_length=14)
    telefone: str = Field(min_length=1, max_length=20)
    simcard_id: int | None = None


@router.post("/clientes", status_code=201)
def criar_cliente(
    novo: NovoCliente,
    usuario: Usuario = Depends(exigir("clientes", "criar")),
    sessao: Session = Depends(get_session),
) -> dict:
    cliente = Cliente(
        nome=novo.nome, cpf=novo.cpf, telefone=novo.telefone, cadastrado_por=usuario
    )
    if novo.simcard_id is not None:
        chip = sessao.get(Simcard, novo.simcard_id)
        if chip is None or chip.status != StatusSimcard.DISPONIVEL:
            raise HTTPException(409, "Chip indisponível")
        chip.status = StatusSimcard.AGUARDANDO_LIBERACAO
        cliente.simcards.append(chip)
    sessao.add(cliente)
    try:
        sessao.commit()
    except IntegrityError:
        sessao.rollback()
        raise HTTPException(409, "Já existe um cliente com esse CPF") from None
    return filtrar(usuario, "clientes", dados_cliente(cliente))


@router.post("/simcards/{simcard_id}/liberar")
def liberar_simcard(
    simcard_id: int,
    usuario: Usuario = Depends(exigir("simcards", "liberar")),
    sessao: Session = Depends(get_session),
) -> dict:
    chip = sessao.get(Simcard, simcard_id)
    if chip is None:
        raise HTTPException(404, "Chip não encontrado")
    if chip.status != StatusSimcard.AGUARDANDO_LIBERACAO:
        raise HTTPException(409, "O chip não está aguardando liberação")
    chip.status = StatusSimcard.LIBERADO
    chip.liberado_por = usuario
    sessao.commit()
    return filtrar(usuario, "simcards", dados_simcard(chip))
