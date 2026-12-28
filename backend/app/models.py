"""Tabelas do banco fictício. As de acesso e de telas vêm da biblioteca."""

from datetime import date
from enum import StrEnum

from motor_telas.modelos import (  # noqa: F401  (o app importa tudo daqui)
    Campo,
    NivelAcesso,
    Perfil,
    Permissao,
    PermissaoCampo,
    TelaGerada,
    Usuario,
)
from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TipoTransacao(StrEnum):
    DEPOSITO = "deposito"
    COMPRA = "compra"
    PIX = "pix"
    BOLETO = "boleto"


class Conta(Base):
    __tablename__ = "contas"

    id: Mapped[int] = mapped_column(primary_key=True)
    agencia: Mapped[str] = mapped_column(String(4))
    numero: Mapped[str] = mapped_column(String(10), unique=True)
    # Dinheiro sempre em centavos (inteiro), para não haver erro de arredondamento.
    saldo_centavos: Mapped[int]
    limite_transferencia_centavos: Mapped[int | None]
    titular_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), unique=True)
    titular: Mapped[Usuario] = relationship()


class Cartao(Base):
    __tablename__ = "cartoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"))
    # Só os 4 últimos dígitos: o número completo nunca é armazenado.
    final: Mapped[str] = mapped_column(String(4))
    bloqueado: Mapped[bool] = mapped_column(default=False)


class Transacao(Base):
    __tablename__ = "transacoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"), index=True)
    tipo: Mapped[TipoTransacao] = mapped_column(Enum(TipoTransacao, native_enum=False, length=20))
    descricao: Mapped[str] = mapped_column(String(100))
    categoria: Mapped[str] = mapped_column(String(30))
    valor_centavos: Mapped[int]  # negativo = saída
    data: Mapped[date]
    # Só compras no cartão preenchem; Pix, boleto e depósito não têm.
    cartao_id: Mapped[int | None] = mapped_column(ForeignKey("cartoes.id"))
    cartao: Mapped["Cartao | None"] = relationship()


class Investimento(Base):
    __tablename__ = "investimentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"), index=True)
    nome: Mapped[str] = mapped_column(String(60))
    tipo: Mapped[str] = mapped_column(String(30))
    aplicado_centavos: Mapped[int]
    valor_centavos: Mapped[int]  # quanto vale hoje
    vencimento: Mapped[date | None]  # vazio: pode resgatar a qualquer momento


class Rendimento(Base):
    """Quanto um investimento rendeu (ou perdeu) em cada mês."""

    __tablename__ = "rendimentos"
    __table_args__ = (UniqueConstraint("investimento_id", "mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    investimento_id: Mapped[int] = mapped_column(ForeignKey("investimentos.id"))
    mes: Mapped[date]  # sempre o dia 1
    valor_centavos: Mapped[int]
    investimento: Mapped[Investimento] = relationship()
