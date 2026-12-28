from app.services.ai.base import AIProvider


class MockProvider(AIProvider):
    """Resposta simulada: não usa chave, rede nem custo."""

    name = "mock"

    def analisar_interface(self, descricao: str) -> str:
        return f"[resposta simulada] Análise da tela: {descricao}"
