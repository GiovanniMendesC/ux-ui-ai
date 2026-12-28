"""IA externa: API do Gemini (Google).

Só saem daqui o pedido digitado e o contexto que o app montar, que não deve levar valores.
"""

import json
import logging
import time

from google import genai
from google.genai import types
from pydantic import BaseModel, SecretStr

from motor_telas.edicao import Edicao
from motor_telas.ia.base import AIProvider, IAIndisponivel, PedidoNaoEntendido
from motor_telas.ia.instrucoes import EDICAO

logger = logging.getLogger(__name__)
TENTATIVAS = 4
ESPERA = 2  # segundos, crescendo a cada tentativa


def esquema(no, por_ultimo: tuple = ()):
    """Ajusta o esquema do formato ao que a API do Gemini entende.

    A IA preenche os campos na ordem do esquema e costuma ignorar um opcional que venha antes
    de ela decidir o principal. Por isso: obrigatórios, depois opcionais e, no fim,
    `por_ultimo`.
    """
    if isinstance(no, list):
        return [esquema(item, por_ultimo) for item in no]
    if not isinstance(no, dict):
        return no
    if "properties" in no:
        obrigatorios = no.get("required", [])
        ordem = sorted(
            no["properties"].items(),
            key=lambda par: (par[0] in por_ultimo, par[0] not in obrigatorios),
        )
        no = no | {"properties": dict(ordem)}
    return {
        ("anyOf" if chave == "oneOf" else chave): esquema(valor, por_ultimo)
        for chave, valor in no.items()
        # minItems sai para a IA poder devolver lista vazia quando não entender. Os outros
        # limites saem porque a API recusa o esquema como complexo demais; quem os confere
        # é o formato, no servidor.
        if chave
        not in ("discriminator", "minItems", "maxItems", "minLength", "maxLength",
                "minimum", "maximum")
    }


class GeminiProvider(AIProvider):
    """O app herda e informa `instrucoes`, `formato` e, se quiser, `por_ultimo`."""

    name = "gemini"
    instrucoes: str
    formato: type[BaseModel]
    por_ultimo: tuple = ()
    modelo = ""

    def __init__(self, chave: SecretStr | None, modelo: str) -> None:
        if not chave:
            raise IAIndisponivel("Falta a GEMINI_API_KEY em backend/.env")
        self.modelo = modelo
        self.cliente = genai.Client(
            api_key=chave.get_secret_value(),
            # a biblioteca não repete sozinha: quem decide quando repetir é _consultar
            http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
        )

    def _consultar(self, entrada: str, instrucoes: str, formato: type[BaseModel]):
        for tentativa in range(1, TENTATIVAS + 1):
            try:
                return self.cliente.interactions.create(
                    model=self.modelo,
                    system_instruction=instrucoes,
                    input=entrada,
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": esquema(formato.model_json_schema(), self.por_ultimo),
                    },
                    store=False,
                    timeout=30,
                )
            except Exception as erro:  # rede, cota, chave: o usuário só precisa saber que falhou
                logger.warning("Falha na API do Gemini: %s", erro)
                situacao = getattr(erro, "status_code", None)
                # 503 é o Google sobrecarregado: responde na hora e costuma passar em segundos
                if situacao == 503 and tentativa < TENTATIVAS:
                    time.sleep(ESPERA * tentativa)
                    continue
                if situacao == 429:
                    raise IAIndisponivel(
                        "Limite de uso da IA atingido. Tente em instantes."
                    ) from erro
                raise IAIndisponivel("A IA não respondeu. Tente de novo.") from erro

    def _pedir(self, pedido: str, contexto: dict, instrucoes: str, formato, lista: str) -> dict:
        entrada = json.dumps({"contexto": contexto, "pedido": pedido}, ensure_ascii=False)
        resposta = self._consultar(entrada, instrucoes, formato)

        try:
            dados = json.loads(resposta.output_text)
        except (TypeError, ValueError):
            return {}  # não passa na validação do formato
        if isinstance(dados, dict) and dados.get(lista) == []:
            raise PedidoNaoEntendido(str(dados.get("aviso") or "")[:200])
        return dados

    def gerar_tela(self, pedido: str, contexto: dict) -> dict:
        return self._pedir(pedido, contexto, self.instrucoes, self.formato, "blocos")

    def editar_tela(self, pedido: str, contexto: dict) -> dict:
        return self._pedir(pedido, contexto, f"{self.instrucoes}\n{EDICAO}", Edicao, "operacoes")
