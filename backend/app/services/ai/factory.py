from app.config import settings
from motor_telas.ia.base import AIProvider
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.mock_provider import MockProvider

PROVIDERS: dict[str, type[AIProvider]] = {
    MockProvider.name: MockProvider,
    GeminiProvider.name: GeminiProvider,
}


def get_ai_provider() -> AIProvider:
    try:
        return PROVIDERS[settings.ai_provider]()
    except KeyError:
        raise ValueError(f"AI_PROVIDER desconhecido: {settings.ai_provider}") from None
