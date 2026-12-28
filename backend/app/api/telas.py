"""Caso 1: o pedido vira uma tela, que fica salva e pode ser avaliada."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.banco import conta_do_usuario, usuario_atual
from app.database import get_session
from app.models import TelaGerada, Usuario
from app.services.ai.base import AIProvider, PedidoNaoEntendido
from app.services.ai.factory import get_ai_provider
from app.services.tela_spec import TelaSpec
from app.services.telas import contexto_para_ia, montar, permitido

router = APIRouter(prefix="/api/telas")


class Pedido(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    pedido: str = Field(min_length=3, max_length=300)


class Avaliacao(BaseModel):
    gostou: bool


def buscar(sessao: Session, usuario: Usuario, tela_id: int) -> TelaGerada:
    tela = sessao.get(TelaGerada, tela_id)
    if tela is None or tela.usuario_id != usuario.id:
        raise HTTPException(404, "Tela não encontrada")
    return tela


def resposta(sessao: Session, usuario: Usuario, tela: TelaGerada) -> dict:
    definicao = TelaSpec.model_validate(tela.spec)
    conta = conta_do_usuario(sessao, usuario)
    return {
        "id": tela.id,
        "titulo": definicao.titulo,
        "pedido": tela.pedido,
        "provider": tela.provider,
        "gostou": tela.gostou,
        "blocos": montar(sessao, usuario, conta, definicao),
    }


@router.post("", status_code=201)
def criar_tela(
    entrada: Pedido,
    usuario: Usuario = Depends(usuario_atual),
    sessao: Session = Depends(get_session),
    ai: AIProvider = Depends(get_ai_provider),
) -> dict:
    try:
        bruto = ai.gerar_tela(entrada.pedido, contexto_para_ia(sessao, usuario))
        definicao = TelaSpec.model_validate(bruto)
    except PedidoNaoEntendido:
        raise HTTPException(422, "Não entendi o pedido. Tente citar o que você quer ver.") from None
    except ValidationError:
        raise HTTPException(502, "A IA devolveu uma tela inválida") from None

    # Nada do que a IA devolve é confiável: blocos sem permissão são descartados.
    definicao.blocos = [b for b in definicao.blocos if permitido(usuario, b)]
    if not definicao.blocos:
        raise HTTPException(403, "Seu perfil não permite montar essa tela")

    tela = TelaGerada(
        usuario_id=usuario.id,
        pedido=entrada.pedido,
        spec=definicao.model_dump(),
        provider=ai.name,
    )
    sessao.add(tela)
    sessao.commit()
    return resposta(sessao, usuario, tela)


@router.get("")
def listar_telas(
    usuario: Usuario = Depends(usuario_atual), sessao: Session = Depends(get_session)
) -> list[dict]:
    telas = sessao.scalars(
        select(TelaGerada)
        .where(TelaGerada.usuario_id == usuario.id)
        .order_by(TelaGerada.id.desc())
    )
    return [{"id": t.id, "titulo": t.spec["titulo"], "gostou": t.gostou} for t in telas]


@router.get("/{tela_id}")
def abrir_tela(
    tela_id: int,
    usuario: Usuario = Depends(usuario_atual),
    sessao: Session = Depends(get_session),
) -> dict:
    return resposta(sessao, usuario, buscar(sessao, usuario, tela_id))


@router.post("/{tela_id}/avaliacao", status_code=204)
def avaliar_tela(
    tela_id: int,
    avaliacao: Avaliacao,
    usuario: Usuario = Depends(usuario_atual),
    sessao: Session = Depends(get_session),
) -> None:
    buscar(sessao, usuario, tela_id).gostou = avaliacao.gostou
    sessao.commit()
