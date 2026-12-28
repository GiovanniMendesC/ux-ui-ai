"""Formato JSON das telas. É a única coisa que a IA pode produzir."""

import logging
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

logger = logging.getLogger(__name__)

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


class Visual(Bloco):
    """Aparência, igual em todos os blocos de conteúdo. Cor e efeito valem para o cartão do
    bloco; as cores dos gráficos e de entrada e saída têm significado e não mudam."""

    subtitulo: _texto(60) | None = None
    largura: Literal["inteira", "metade"] = "inteira"  # duas metades ficam lado a lado
    tamanho: Literal["compacto", "normal", "grande"] = "normal"
    cor: Literal["padrao", "roxo", "rosa", "verde", "neutro"] = "padrao"
    efeito: Literal["vidro", "brilho", "nenhum"] = "vidro"


class Resumo(Visual):
    """Um número em destaque."""

    tipo: Literal["resumo"]
    medida: Literal["saldo", "total", "quantidade", "investido"]
    filtro: Filtro = Filtro()


class Lista(Visual):
    tipo: Literal["lista"]
    fonte: Literal["transacoes", "cartoes", "investimentos"]
    filtro: Filtro = Filtro()
    limite: Annotated[int, BeforeValidator(_limite)] = Field(default=10, ge=1, le=50)
    agrupar: Literal["mes"] | None = None  # só transações: separa o extrato por mês
    rendimentos: bool = False  # só com agrupar: junta o rendimento dos investimentos
    estilo: Literal["detalhada", "compacta", "carrossel"] = "detalhada"


class PorCategoria(Visual):
    """Barras com o gasto de cada categoria."""

    tipo: Literal["por_categoria"]
    filtro: Filtro = Filtro()


class Colunas(Visual):
    """Gráfico do valor por semana. O nome do tipo vem da primeira forma que existiu."""

    tipo: Literal["colunas"]
    forma: Literal["colunas", "linha", "area", "empilhadas"] = "colunas"
    agrupar: Literal["semana", "mes"] = "semana"
    dados: Literal["movimentacoes", "entradas_saidas", "rendimentos"] = "movimentacoes"
    filtro: Filtro = Filtro()


class Composicao(Visual):
    """Gráfico de quanto cada parte pesa no total."""

    tipo: Literal["composicao"]
    forma: Literal["barra", "pizza", "rosca"] = "barra"
    fonte: Literal["gastos", "investimentos", "cartoes"]
    filtro: Filtro = Filtro()


class Atalho(Visual):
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


_BLOCO = TypeAdapter(
    Annotated[
        Resumo | Lista | PorCategoria | Colunas | Composicao | Atalho | Abas,
        Field(discriminator="tipo"),
    ]
)


def _consertar(bloco):
    """Erros que a IA comete e têm um sentido claro."""
    if not isinstance(bloco, dict):
        return bloco
    if bloco.get("tipo") == "composicao":
        # "empilhadas", "linha" etc. são formas do gráfico no tempo, não de composição
        if bloco.get("forma") in ("colunas", "linha", "area", "empilhadas"):
            return {k: v for k, v in bloco.items() if k != "fonte"} | {"tipo": "colunas"}
        return {"fonte": "gastos"} | bloco
    return bloco


def _aproveitar(blocos: list) -> tuple[list, bool]:
    """Conserta o que dá e separa os blocos válidos. Devolve também se algo se perdeu."""
    validos, perdeu = [], False
    for bloco in blocos:
        bloco = _consertar(bloco)
        if isinstance(bloco, dict) and bloco.get("tipo") == "abas":
            abas = []
            for aba in bloco.get("abas") or []:
                if isinstance(aba, dict) and isinstance(aba.get("blocos"), list):
                    dentro, saiu = _aproveitar(aba["blocos"])
                    perdeu = perdeu or saiu
                    aba = aba | {"blocos": dentro}
                abas.append(aba)
            bloco = bloco | {"abas": abas}
        try:
            _BLOCO.validate_python(bloco)
        except ValidationError as erro:
            logger.warning("Bloco descartado: %s", erro)
            perdeu = True
        else:
            validos.append(bloco)
    return validos, perdeu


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

    @model_validator(mode="before")
    @classmethod
    def descartar_so_o_que_tem_defeito(cls, tela):
        """Um bloco errado não derruba a tela. Se nenhum servir, a tela é recusada."""
        if not isinstance(tela, dict) or not isinstance(tela.get("blocos"), list):
            return tela
        validos, perdeu = _aproveitar(tela["blocos"])
        if not validos:
            return tela  # deixa a validação normal explicar o motivo
        aviso = "Uma parte da tela não pôde ser montada." if perdeu else tela.get("aviso")
        return tela | {"blocos": validos, "aviso": aviso}
