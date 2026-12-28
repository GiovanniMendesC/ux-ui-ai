"""Tabelas do banco fictício. As de acesso e de telas vêm da biblioteca.

Colunas com `campo(...)` existem para as telas e permissões; as outras são invisíveis.
"""

from datetime import date
from enum import StrEnum

from motor_telas.declaracao import campo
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


CATEGORIAS = ["Renda", "Contas", "Mercado", "Saúde", "Lazer", "Alimentação", "Transferência"]


class Conta(Base):
    __tablename__ = "contas"

    id: Mapped[int] = campo("Código", sensivel=False, primary_key=True)
    agencia: Mapped[str] = campo("Agência", String(4), sensivel=False)
    numero: Mapped[str] = campo("Conta", String(10), sensivel=True, unique=True)
    # Dinheiro sempre em centavos (inteiro), para não haver erro de arredondamento.
    saldo_centavos: Mapped[int] = campo("Saldo", sensivel=False, nome="saldo", tipo="dinheiro")
    limite_transferencia_centavos: Mapped[int | None] = campo(
        "Limite por transferência", sensivel=False, nome="limite_transferencia", tipo="dinheiro"
    )
    titular_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), unique=True)
    titular: Mapped[Usuario] = relationship()


class Cartao(Base):
    __tablename__ = "cartoes"

    id: Mapped[int] = campo("Código", sensivel=False, primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"))
    # Só os 4 últimos dígitos: o número completo nunca é armazenado.
    final: Mapped[str] = campo("Final do cartão", String(4), sensivel=False)
    bloqueado: Mapped[bool] = campo("Bloqueado", sensivel=False, default=False)


class Transacao(Base):
    __tablename__ = "transacoes"

    id: Mapped[int] = campo("Código", sensivel=False, primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"), index=True)
    data: Mapped[date] = campo("Data", sensivel=False)
    tipo: Mapped[TipoTransacao] = campo(
        "Tipo", Enum(TipoTransacao, native_enum=False, length=20), sensivel=False
    )
    descricao: Mapped[str] = campo("Descrição", String(100), sensivel=False)
    categoria: Mapped[str] = campo("Categoria", String(30), sensivel=False, opcoes=CATEGORIAS)
    # negativo = saída
    valor_centavos: Mapped[int] = campo("Valor", sensivel=False, nome="valor", tipo="dinheiro")
    # Só compras no cartão preenchem; Pix, boleto e depósito não têm.
    cartao_id: Mapped[int | None] = mapped_column(ForeignKey("cartoes.id"))
    cartao: Mapped["Cartao | None"] = relationship()


class Investimento(Base):
    __tablename__ = "investimentos"

    id: Mapped[int] = campo("Código", sensivel=False, primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"), index=True)
    nome: Mapped[str] = campo("Investimento", String(60), sensivel=False)
    tipo: Mapped[str] = campo("Tipo", String(30), sensivel=False)
    aplicado_centavos: Mapped[int] = campo(
        "Valor aplicado", sensivel=False, nome="aplicado", tipo="dinheiro"
    )
    # quanto vale hoje
    valor_centavos: Mapped[int] = campo("Valor atual", sensivel=False, nome="valor", tipo="dinheiro")
    # vazio: pode resgatar a qualquer momento
    vencimento: Mapped[date | None] = campo("Vencimento", sensivel=False)


class Rendimento(Base):
    """Quanto um investimento rendeu (ou perdeu) em cada mês."""

    __tablename__ = "rendimentos"
    __table_args__ = (UniqueConstraint("investimento_id", "mes"),)

    id: Mapped[int] = campo("Código", sensivel=False, primary_key=True)
    investimento_id: Mapped[int] = mapped_column(ForeignKey("investimentos.id"))
    mes: Mapped[date] = campo("Mês", sensivel=False)  # sempre o dia 1
    valor_centavos: Mapped[int] = campo("Rendimento", sensivel=False, nome="valor", tipo="dinheiro")
    investimento: Mapped[Investimento] = relationship()
