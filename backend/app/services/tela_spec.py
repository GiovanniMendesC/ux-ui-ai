"""Formato JSON das telas. É a única coisa que a IA pode produzir."""

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

CATEGORIAS = ["Renda", "Contas", "Mercado", "Saúde", "Lazer", "Alimentação", "Transferência"]


def _texto(maximo: int):
    """Texto longo demais é cortado: não vale perder a tela inteira por causa de um título."""
    return Annotated[
        str,
        BeforeValidator(lambda v: v[:maximo] if isinstance(v, str) else v),
        Field(min_length=1, max_length=maximo),
    ]


def _ate(maximo: int):
    """Itens além do máximo são descartados, pelo mesmo motivo."""
    return BeforeValidator(lambda v: v[:maximo] if isinstance(v, list) else v)


def _limite(valor):
    return min(max(valor, 1), 50) if isinstance(valor, int) else valor


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Filtro(Modelo):
    categoria: str | None = None
    periodo: Literal["mes_atual", "ultimos_30_dias", "tudo"] = "tudo"
    sentido: Literal["entrada", "saida"] | None = None
    cartao: str | None = None  # os 4 últimos dígitos, quando o pedido os citar


class Bloco(Modelo):
    titulo: _texto(60)


class Resumo(Bloco):
    """Um número em destaque."""

    tipo: Literal["resumo"]
    medida: Literal["saldo", "total", "quantidade", "investido"]
    filtro: Filtro = Filtro()


class Lista(Bloco):
    tipo: Literal["lista"]
    fonte: Literal["transacoes", "cartoes", "investimentos"]
    filtro: Filtro = Filtro()
    limite: Annotated[int, BeforeValidator(_limite)] = Field(default=10, ge=1, le=50)
    agrupar: Literal["mes"] | None = None  # só transações: separa o extrato por mês
    rendimentos: bool = False  # só com agrupar: junta o rendimento dos investimentos


class PorCategoria(Bloco):
    """Barras com o gasto de cada categoria."""

    tipo: Literal["por_categoria"]
    filtro: Filtro = Filtro()


class Colunas(Bloco):
    """Gráfico do valor por semana. O nome do tipo vem da primeira forma que existiu."""

    tipo: Literal["colunas"]
    forma: Literal["colunas", "linha", "area", "empilhadas"] = "colunas"
    agrupar: Literal["semana", "mes"] = "semana"
    dados: Literal["movimentacoes", "entradas_saidas", "rendimentos"] = "movimentacoes"
    filtro: Filtro = Filtro()


class Composicao(Bloco):
    """Gráfico de quanto cada parte pesa no total."""

    tipo: Literal["composicao"]
    forma: Literal["barra", "pizza", "rosca"] = "barra"
    fonte: Literal["gastos", "investimentos", "cartoes"]
    filtro: Filtro = Filtro()


class Atalho(Bloco):
    tipo: Literal["atalho"]
    destino: Literal["extrato", "transferir", "boleto", "cartoes", "investimentos"]


BlocoSimples = Annotated[
    Resumo | Lista | PorCategoria | Colunas | Composicao | Atalho, Field(discriminator="tipo")
]


class Aba(Modelo):
    titulo: _texto(24)
    blocos: Annotated[list[BlocoSimples], _ate(6)] = Field(min_length=1, max_length=6)


class Abas(Bloco):
    """Divide o conteúdo em abas. Não existe aba dentro de aba."""

    tipo: Literal["abas"]
    # Mínimo 1: a permissão pode retirar as outras.
    abas: Annotated[list[Aba], _ate(4)] = Field(min_length=1, max_length=4)

    @field_validator("abas", mode="before")
    @classmethod
    def sem_aba_vazia(cls, abas):
        if not isinstance(abas, list):
            return abas
        return [a for a in abas if not isinstance(a, dict) or a.get("blocos")]


class TelaSpec(Modelo):
    titulo: _texto(60)
    # O que foi pedido e não dá para mostrar. Aparece no topo da tela.
    aviso: _texto(200) | None = None
    blocos: Annotated[
        list[
            Annotated[
                Resumo | Lista | PorCategoria | Colunas | Composicao | Atalho | Abas,
                Field(discriminator="tipo"),
            ]
        ],
        _ate(10),
    ] = Field(min_length=1, max_length=10)
