"""Regras de acesso. Quem decide é o back-end, nunca a IA."""

from sqlalchemy import select
from sqlalchemy.orm import object_session

from motor_telas.modelos import Campo, NivelAcesso, Usuario


def pode(usuario: Usuario, recurso: str, acao: str) -> bool:
    return any(p.recurso == recurso and p.acao == acao for p in usuario.perfil.permissoes)


def campos_visiveis(usuario: Usuario, recurso: str) -> dict[str, NivelAcesso]:
    """Campos que o usuário pode ter na tela. É o que a IA vai receber."""
    if not pode(usuario, recurso, "ver"):
        raise PermissionError(f"Sem permissão para ver {recurso}")
    excecoes = {e.campo_id: e.nivel for e in usuario.perfil.excecoes}
    catalogo = object_session(usuario).scalars(select(Campo).where(Campo.recurso == recurso))
    niveis = {
        c.nome: excecoes.get(c.id, NivelAcesso.MASCARADO if c.sensivel else NivelAcesso.TOTAL)
        for c in catalogo
    }
    return {nome: nivel for nome, nivel in niveis.items() if nivel != NivelAcesso.OCULTO}


def mascarar(valor: str) -> str:
    """Mantém apenas os 2 últimos caracteres."""
    return "*" * max(len(valor) - 2, 0) + valor[-2:] if len(valor) > 2 else "**"


def filtrar(usuario: Usuario, recurso: str, dados: dict) -> dict:
    """Aplica as permissões do usuário a um registro antes de ele sair da API."""
    niveis = campos_visiveis(usuario, recurso)
    return {
        campo: mascarar(str(valor))
        if niveis[campo] == NivelAcesso.MASCARADO and valor is not None
        else valor
        for campo, valor in dados.items()
        if campo in niveis
    }
