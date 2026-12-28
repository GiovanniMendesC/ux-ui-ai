"""Tabelas que todo app tem: quem acessa o quê e as telas salvas."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from motor_telas.base import Base


class NivelAcesso(StrEnum):
    TOTAL = "total"
    MASCARADO = "mascarado"
    OCULTO = "oculto"


class Perfil(Base):
    __tablename__ = "perfis"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(30), unique=True)
    permissoes: Mapped[list["Permissao"]] = relationship(cascade="all, delete-orphan")
    excecoes: Mapped[list["PermissaoCampo"]] = relationship(cascade="all, delete-orphan")


class Permissao(Base):
    __tablename__ = "permissoes"
    __table_args__ = (UniqueConstraint("perfil_id", "recurso", "acao"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    perfil_id: Mapped[int] = mapped_column(ForeignKey("perfis.id"))
    recurso: Mapped[str] = mapped_column(String(30))
    acao: Mapped[str] = mapped_column(String(30))


class Campo(Base):
    """Catálogo de campos. Campo fora do catálogo nunca é exibido."""

    __tablename__ = "campos"
    __table_args__ = (UniqueConstraint("recurso", "nome"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    recurso: Mapped[str] = mapped_column(String(30))
    nome: Mapped[str] = mapped_column(String(30))
    rotulo: Mapped[str] = mapped_column(String(60))
    tipo: Mapped[str] = mapped_column(String(20))
    # Sem valor padrão de propósito: quem cadastra o campo precisa classificá-lo.
    sensivel: Mapped[bool]


class PermissaoCampo(Base):
    """Exceção à regra padrão (comum: total; sensível: mascarado)."""

    __tablename__ = "permissoes_campos"
    __table_args__ = (UniqueConstraint("perfil_id", "campo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    perfil_id: Mapped[int] = mapped_column(ForeignKey("perfis.id"))
    campo_id: Mapped[int] = mapped_column(ForeignKey("campos.id"))
    campo: Mapped[Campo] = relationship()
    nivel: Mapped[NivelAcesso] = mapped_column(Enum(NivelAcesso, native_enum=False, length=20))


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    perfil_id: Mapped[int] = mapped_column(ForeignKey("perfis.id"))
    perfil: Mapped[Perfil] = relationship()


class TelaGerada(Base):
    """Guarda a definição da tela, não os dados: eles são buscados a cada abertura."""

    __tablename__ = "telas"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    pedido: Mapped[str] = mapped_column(String(300))
    spec: Mapped[dict] = mapped_column(JSON)
    provider: Mapped[str] = mapped_column(String(30))
    gostou: Mapped[bool | None]
    criada_em: Mapped[datetime] = mapped_column(server_default=func.now())
    # Excluir e editar não apagam: o pedido e o voto continuam valendo para a avaliação.
    excluida: Mapped[bool] = mapped_column(default=False, server_default=false())
    origem_id: Mapped[int | None] = mapped_column(ForeignKey("telas.id"))  # versão anterior
