from abc import ABC, abstractmethod


class PedidoNaoEntendido(Exception):
    """A IA não conseguiu transformar o pedido em tela."""


class IAIndisponivel(Exception):
    """A IA não pôde ser consultada. A mensagem é mostrada ao usuário."""


class AIProvider(ABC):
    """Contrato que qualquer IA (externa ou local) precisa cumprir."""

    name: str

    @abstractmethod
    def gerar_tela(self, pedido: str, contexto: dict) -> dict:
        """Devolve o JSON de uma tela (ver app/services/tela_spec.py).

        `contexto` traz só a estrutura permitida ao usuário, nunca os valores.
        """
