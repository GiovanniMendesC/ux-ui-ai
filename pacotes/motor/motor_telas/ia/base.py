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
        """Devolve o JSON de uma tela (no formato que o app definir).

        `contexto` traz só a estrutura permitida ao usuário, nunca os valores.
        """

    @abstractmethod
    def editar_tela(self, pedido: str, contexto: dict) -> dict:
        """Devolve só as mudanças (formato `motor_telas.edicao.Edicao`) sobre a tela aberta."""
