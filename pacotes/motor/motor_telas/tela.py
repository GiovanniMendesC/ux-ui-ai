"""Formato JSON das telas. É a única coisa que a IA pode produzir.

Nomes de recursos e campos são texto livre aqui (listas fechadas deixariam o esquema grande
demais para a API); quem os confere é `consulta`, contra a declaração do app e as permissões.
"""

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
from pydantic.json_schema import SkipJsonSchema

logger = logging.getLogger(__name__)

# Aparência: vai para o fim do esquema (ver `ia.gemini.esquema`).
APARENCIA = ("subtitulo", "largura", "tamanho", "cor", "efeito")
FORMAS_NO_TEMPO = ("colunas", "linha", "area", "empilhadas")
FORMAS_DE_PARTES = ("pizza", "rosca", "proporcao")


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
    campo: _texto(30)
    igual: _texto(60)


class Bloco(Modelo):
    # Identificador fixo, dado pelo servidor para a edição. Não aparece no esquema da IA.
    id: SkipJsonSchema[str | None] = None
    titulo: _texto(60)


class Visual(Bloco):
    """Aparência, igual em todos os blocos de conteúdo. Cor e efeito valem para o cartão do
    bloco; as cores dos gráficos têm significado e não mudam."""

    subtitulo: _texto(60) | None = None
    largura: Literal["inteira", "metade"] = "inteira"  # duas metades ficam lado a lado
    tamanho: Literal["compacto", "normal", "grande"] = "normal"
    cor: Literal["padrao", "roxo", "rosa", "verde", "neutro"] = "padrao"
    efeito: Literal["vidro", "brilho", "nenhum"] = "vidro"


class Consulta(Visual):
    """O que buscar e como mostrar."""

    tipo: Literal["consulta"]
    mostrar: Literal[
        "numero", "lista", "barras", "colunas", "linha", "area", "empilhadas",
        "pizza", "rosca", "proporcao",
    ]
    fonte: _texto(30)
    filtros: Annotated[list[Filtro], _ate(4)] = []
    periodo: Literal["tudo", "mes_atual", "ultimos_30_dias"] = "tudo"
    agrupar: _texto(30) | None = None
    por: Literal["semana", "mes"] = "semana"  # quando agrupa por um campo de data
    dividir: _texto(30) | None = None  # segundo agrupamento: empilhadas ou colunas lado a lado
    operacao: Literal["soma", "contagem"] = "soma"
    campo: _texto(30) | None = None  # o que somar
    juntar: Annotated[list[_texto(30)], _ate(2)] = []  # só em listas separadas por mês
    limite: Annotated[int, BeforeValidator(_limite)] = Field(default=10, ge=1, le=50)
    estilo: Literal["detalhada", "compacta", "carrossel"] = "detalhada"


class Atalho(Visual):
    tipo: Literal["atalho"]
    destino: _texto(30)


BlocoSimples = Annotated[Consulta | Atalho, Field(discriminator="tipo")]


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


QualquerBloco = Annotated[Consulta | Atalho | Abas, Field(discriminator="tipo")]
_BLOCO = TypeAdapter(QualquerBloco)


def _aproveitar(blocos: list) -> tuple[list, bool]:
    """Separa os blocos válidos. Devolve também se algo se perdeu."""
    validos, perdeu = [], False
    for bloco in blocos:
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
    blocos: Annotated[list[QualquerBloco], _ate(10)] = Field(min_length=1, max_length=10)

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
