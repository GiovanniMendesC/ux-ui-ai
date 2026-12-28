"""Formato JSON das telas. É a única coisa que a IA pode produzir."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

CATEGORIAS = ["Renda", "Contas", "Mercado", "Saúde", "Lazer", "Alimentação", "Transferência"]


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Filtro(Modelo):
    categoria: str | None = None
    periodo: Literal["mes_atual", "ultimos_30_dias", "tudo"] = "tudo"
    sentido: Literal["entrada", "saida"] | None = None


class Bloco(Modelo):
    titulo: str = Field(min_length=1, max_length=60)


class Resumo(Bloco):
    """Um número em destaque."""

    tipo: Literal["resumo"]
    medida: Literal["saldo", "total", "quantidade"]
    filtro: Filtro = Filtro()


class Lista(Bloco):
    tipo: Literal["lista"]
    fonte: Literal["transacoes", "cartoes"]
    filtro: Filtro = Filtro()
    limite: int = Field(default=10, ge=1, le=50)


class PorCategoria(Bloco):
    """Barras com o gasto de cada categoria."""

    tipo: Literal["por_categoria"]
    filtro: Filtro = Filtro()


class Atalho(Bloco):
    tipo: Literal["atalho"]
    destino: Literal["extrato", "transferir", "boleto", "cartoes"]


class TelaSpec(Modelo):
    titulo: str = Field(min_length=1, max_length=60)
    blocos: list[
        Annotated[Resumo | Lista | PorCategoria | Atalho, Field(discriminator="tipo")]
    ] = Field(min_length=1, max_length=6)
