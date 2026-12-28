from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Contrato que qualquer IA (externa ou local) precisa cumprir."""

    name: str

    @abstractmethod
    def analisar_interface(self, descricao: str) -> str:
        """Recebe a descrição de uma tela e devolve a análise de UX/UI."""
