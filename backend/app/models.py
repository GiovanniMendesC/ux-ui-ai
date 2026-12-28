from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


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
