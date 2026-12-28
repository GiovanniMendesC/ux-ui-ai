"""Editar só o que foi pedido: a IA devolve operações e o servidor as aplica na tela salva.

O que nenhuma operação cita continua exatamente como estava. Operação impossível ou sem
permissão é ignorada, e o bloco original fica.
"""

import logging
from typing import Literal

from pydantic import TypeAdapter, ValidationError

from motor_telas.consulta import INVALIDO, problema
from motor_telas.declaracao import App
from motor_telas.modelos import Usuario
from motor_telas.tela import (
    Aba,
    Abas,
    Atalho,
    BlocoSimples,
    Consulta,
    Filtro,
    Modelo,
    TelaSpec,
)

logger = logging.getLogger(__name__)
_SIMPLES = TypeAdapter(BlocoSimples)
MAXIMO_NA_TELA, MAXIMO_NA_ABA = 10, 6


class Mudancas(Modelo):
    """Só os campos que mudam. Os ausentes ficam como estão."""

    titulo: str | None = None
    mostrar: str | None = None
    fonte: str | None = None
    filtros: list[Filtro] | None = None
    periodo: str | None = None
    agrupar: str | None = None
    por: str | None = None
    dividir: str | None = None
    operacao: str | None = None
    campo: str | None = None
    juntar: list[str] | None = None
    limite: int | None = None
    estilo: str | None = None
    destino: str | None = None
    subtitulo: str | None = None
    largura: str | None = None
    tamanho: str | None = None
    cor: str | None = None
    efeito: str | None = None


class AbaNova(Modelo):
    titulo: str
    blocos: list[str]  # ids de blocos que já existem


class Operacao(Modelo):
    acao: Literal["alterar", "inserir", "remover", "mover", "criar_abas"]
    bloco: str | None = None  # id: alterar, remover e mover
    depois_de: str | None = None  # id, ou "inicio": inserir e mover
    mudancas: Mudancas | None = None  # alterar
    novo: BlocoSimples | None = None  # inserir
    abas: list[AbaNova] | None = None  # criar_abas


class Edicao(Modelo):
    titulo: str | None = None  # só se o título da tela mudar
    aviso: str | None = None
    operacoes: list[Operacao]


def _todos(blocos: list):
    """Cada bloco da tela, inclusive os de dentro das abas."""
    for bloco in blocos:
        yield bloco
        if isinstance(bloco, Abas):
            for aba in bloco.abas:
                yield from aba.blocos


def _maior_id(blocos: list) -> int:
    return max((int(b.id[1:]) for b in _todos(blocos) if b.id), default=0)


def numerar(blocos: list, depois_de: int = 0) -> None:
    """Dá um id fixo a quem não tem, sempre acima do maior que já existiu."""
    proximo = max(_maior_id(blocos), depois_de)
    for bloco in _todos(blocos):
        if not bloco.id:
            proximo += 1
            bloco.id = f"b{proximo}"


def _listas(blocos: list):
    """A tela e cada aba: as listas onde um bloco pode estar, com o máximo de cada uma."""
    yield blocos, MAXIMO_NA_TELA
    for bloco in blocos:
        if isinstance(bloco, Abas):
            for aba in bloco.abas:
                yield aba.blocos, MAXIMO_NA_ABA


def _achar(blocos: list, ident: str | None):
    for lista, maximo in _listas(blocos):
        for posicao, bloco in enumerate(lista):
            if bloco.id == ident:
                return lista, posicao, maximo
    return None


def _destino(blocos: list, depois_de: str | None):
    """Onde pôr: no começo, depois de um bloco (na lista dele) ou, sem indicação, no fim."""
    if depois_de == "inicio":
        return blocos, 0, MAXIMO_NA_TELA
    if achado := _achar(blocos, depois_de):
        lista, posicao, maximo = achado
        return lista, posicao + 1, maximo
    return blocos, len(blocos), MAXIMO_NA_TELA


def _alterado(bloco, mudancas: Mudancas):
    """O bloco com as mudanças, ou None se o resultado não for um bloco válido."""
    if isinstance(bloco, Abas):
        # De um grupo de abas só o título muda; o conteúdo é alterado bloco a bloco.
        return bloco.model_copy(update={"titulo": mudancas.titulo or bloco.titulo})
    novo = bloco.model_dump() | mudancas.model_dump(exclude_unset=True)
    modelo = Atalho if isinstance(bloco, Atalho) else Consulta
    try:
        return modelo.model_validate(
            {k: v for k, v in novo.items() if k in modelo.model_fields and v is not None}
        )
    except ValidationError as erro:
        logger.warning("Mudança ignorada: %s", erro)
        return None


def _criar_abas(blocos: list, pedidas: list[AbaNova]) -> list | None:
    """Reorganiza blocos existentes em abas, sem reescrever nenhum deles."""
    disponiveis = {b.id: b for b in _todos(blocos) if not isinstance(b, Abas)}
    abas, usados = [], set()
    for pedida in pedidas[:4]:
        dentro = []
        for ident in pedida.blocos:
            if ident in disponiveis and ident not in usados and len(dentro) < MAXIMO_NA_ABA:
                dentro.append(disponiveis[ident])
                usados.add(ident)
        if dentro:
            abas.append(Aba(titulo=pedida.titulo, blocos=dentro))
    if not abas:
        return None
    # Quem não foi citado continua na tela, fora das abas (inclusive o que estava em abas antigas).
    fora = [b for b in disponiveis.values() if b.id not in usados]
    return [Abas(tipo="abas", titulo="Seções", abas=abas), *fora][:MAXIMO_NA_TELA]


def aplicar(app: App, usuario: Usuario, tela: TelaSpec, edicao: Edicao) -> tuple[TelaSpec, set[str]]:
    """Devolve a tela nova e os motivos do que não pôde ser feito. A original não é tocada."""
    nova = tela.model_copy(deep=True)
    numerar(nova.blocos)
    blocos, motivos = nova.blocos, set()
    maior = _maior_id(blocos)  # antes de qualquer remoção, para não reaproveitar um id

    for op in edicao.operacoes:
        achado = _achar(blocos, op.bloco)
        if op.acao == "criar_abas":
            if (reorganizados := _criar_abas(blocos, op.abas or [])) is None:
                motivos.add(INVALIDO)
            else:
                blocos = reorganizados
        elif op.acao == "inserir":
            lista, posicao, maximo = _destino(blocos, op.depois_de)
            motivo = problema(app, usuario, op.novo) if op.novo else INVALIDO
            if motivo or len(lista) >= maximo:
                motivos.add(motivo or INVALIDO)
            else:
                lista.insert(posicao, op.novo.model_copy(update={"id": None}))
        elif achado is None:
            motivos.add(INVALIDO)
        elif op.acao == "remover":
            lista, posicao, _ = achado
            del lista[posicao]
        elif op.acao == "alterar":
            lista, posicao, _ = achado
            bloco = _alterado(lista[posicao], op.mudancas) if op.mudancas else None
            motivo = INVALIDO if bloco is None else (
                None if isinstance(bloco, Abas) else problema(app, usuario, bloco)
            )
            if motivo:
                motivos.add(motivo)
            else:
                lista[posicao] = bloco.model_copy(update={"id": lista[posicao].id})
        elif op.depois_de != op.bloco:  # mover
            lista, posicao, _ = achado
            bloco = lista.pop(posicao)
            destino, onde, maximo = _destino(blocos, op.depois_de)
            # Grupo de abas não entra em aba, e aba cheia não recebe mais.
            if len(destino) >= maximo or (isinstance(bloco, Abas) and destino is not blocos):
                lista.insert(posicao, bloco)
                motivos.add(INVALIDO)
            else:
                destino.insert(onde, bloco)

    # Aba ou grupo que ficou vazio some.
    for bloco in [b for b in blocos if isinstance(b, Abas)]:
        bloco.abas = [a for a in bloco.abas if a.blocos]
        if not bloco.abas:
            blocos.remove(bloco)

    numerar(blocos, depois_de=maior)
    nova.blocos = blocos
    nova.titulo = (edicao.titulo or nova.titulo)[:60]
    nova.aviso = edicao.aviso[:200] if edicao.aviso else None
    return nova, motivos
