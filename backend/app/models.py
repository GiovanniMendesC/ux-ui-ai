from enum import StrEnum

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class StatusSimcard(StrEnum):
    DISPONIVEL = "disponivel"
    AGUARDANDO_LIBERACAO = "aguardando_liberacao"
    LIBERADO = "liberado"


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


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    cpf: Mapped[str] = mapped_column(String(14), unique=True)
    telefone: Mapped[str] = mapped_column(String(20))
    cadastrado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    cadastrado_por: Mapped[Usuario] = relationship()
    simcards: Mapped[list["Simcard"]] = relationship(back_populates="cliente")


class Simcard(Base):
    __tablename__ = "simcards"

    id: Mapped[int] = mapped_column(primary_key=True)
    iccid: Mapped[str] = mapped_column(String(22), unique=True)
    status: Mapped[StatusSimcard] = mapped_column(
        Enum(StatusSimcard, native_enum=False, length=30), default=StatusSimcard.DISPONIVEL
    )
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("clientes.id"))
    cliente: Mapped[Cliente | None] = relationship(back_populates="simcards")
    liberado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    liberado_por: Mapped[Usuario | None] = relationship()
