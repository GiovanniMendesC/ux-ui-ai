"""Caso 1: o pedido vira uma tela, que fica salva e pode ser avaliada."""

import logging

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
from app.services.telas import contexto_para_ia, limpar, montar
from app.services.telas_do_app import TELAS_DO_APP

router = APIRouter(prefix="/api/telas")
logger = logging.getLogger(__name__)


class TelaAberta(BaseModel):
    """De onde o pedido foi feito: uma tela gerada ou uma tela do banco."""

    tela_id: int | None = None
    rota: str | None = Field(default=None, max_length=40)


class Pedido(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    pedido: str = Field(min_length=3, max_length=300)
    tela_aberta: TelaAberta | None = None
    editar: bool = False  # substitui a tela gerada que está aberta


class Avaliacao(BaseModel):
    gostou: bool


def buscar(sessao: Session, usuario: Usuario, tela_id: int) -> TelaGerada:
    tela = sessao.get(TelaGerada, tela_id)
    if tela is None or tela.usuario_id != usuario.id or tela.excluida:
        raise HTTPException(404, "Tela não encontrada")
    return tela


def resposta(sessao: Session, usuario: Usuario, tela: TelaGerada) -> dict:
    definicao = TelaSpec.model_validate(tela.spec)
    conta = conta_do_usuario(sessao, usuario)
    return {
        "id": tela.id,
        "titulo": definicao.titulo,
        "aviso": definicao.aviso,
        "pedido": tela.pedido,
        "provider": tela.provider,
        "gostou": tela.gostou,
        "blocos": montar(sessao, usuario, conta, definicao.blocos),
    }


def descrever(usuario: Usuario, aberta: TelaGerada | None, rota: str | None) -> dict | None:
    """Estrutura da tela aberta, só com o que o perfil pode ver. Nenhum valor."""
    if aberta:
        definicao = TelaSpec.model_validate(aberta.spec)
    elif rota in TELAS_DO_APP:
        nome, blocos = TELAS_DO_APP[rota]
        definicao = TelaSpec.model_validate({"titulo": nome, "blocos": blocos})
    else:
        return None
    blocos, _ = limpar(usuario, definicao.blocos)
    return {"titulo": definicao.titulo, "blocos": [b.model_dump(exclude_defaults=True) | {"tipo": b.tipo} for b in blocos]}


@router.post("", status_code=201)
def criar_tela(
    entrada: Pedido,
    usuario: Usuario = Depends(usuario_atual),
    sessao: Session = Depends(get_session),
    ai: AIProvider = Depends(get_ai_provider),
) -> dict:
    aberta = None
    if entrada.tela_aberta and entrada.tela_aberta.tela_id:
        aberta = buscar(sessao, usuario, entrada.tela_aberta.tela_id)
    if entrada.editar and not aberta:
        raise HTTPException(422, "Só dá para editar uma tela criada com IA")

    contexto = contexto_para_ia(sessao, usuario)
    rota = entrada.tela_aberta.rota if entrada.tela_aberta else None
    if descricao := descrever(usuario, aberta, rota):
        contexto["tela_aberta"] = descricao
        if entrada.editar:
            contexto["modo"] = "editar"

    try:
        bruto = ai.gerar_tela(entrada.pedido, contexto)
        definicao = TelaSpec.model_validate(bruto)
    except PedidoNaoEntendido as erro:
        padrao = "Não entendi o pedido. Tente citar o que você quer ver."
        raise HTTPException(422, str(erro) or padrao) from None
    except ValidationError as erro:
        logger.warning("Tela recusada (%s): %s", ai.name, erro)  # para descobrir o motivo
        raise HTTPException(502, "A IA devolveu uma tela inválida") from None

    # Nada do que a IA devolve é confiável: blocos sem permissão são descartados.
    definicao.blocos, retirou = limpar(usuario, definicao.blocos)
    if not definicao.blocos:
        raise HTTPException(403, "Seu perfil não permite montar essa tela")
    if retirou:
        # O texto da IA pode citar o que foi retirado, então é substituído.
        definicao.aviso = "Parte do pedido ficou de fora porque seu perfil não tem acesso."

    tela = TelaGerada(
        usuario_id=usuario.id,
        pedido=entrada.pedido,
        spec=definicao.model_dump(),
        provider=ai.name,
    )
    if entrada.editar:
        aberta.excluida = True
        tela.origem_id = aberta.id
    sessao.add(tela)
    sessao.commit()
    return resposta(sessao, usuario, tela)


@router.get("")
def listar_telas(
    usuario: Usuario = Depends(usuario_atual), sessao: Session = Depends(get_session)
) -> list[dict]:
    telas = sessao.scalars(
        select(TelaGerada)
        .where(TelaGerada.usuario_id == usuario.id, TelaGerada.excluida.is_(False))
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


@router.delete("/{tela_id}", status_code=204)
def excluir_tela(
    tela_id: int,
    usuario: Usuario = Depends(usuario_atual),
    sessao: Session = Depends(get_session),
) -> None:
    buscar(sessao, usuario, tela_id).excluida = True
    sessao.commit()
