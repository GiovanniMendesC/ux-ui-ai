from app.config import settings
from app.services.ai.base import AIProvider
from app.services.ai.mock_provider import MockProvider

PROVIDERS: dict[str, type[AIProvider]] = {MockProvider.name: MockProvider}


def get_ai_provider() -> AIProvider:
    try:
        return PROVIDERS[settings.ai_provider]()
    except KeyError:
        raise ValueError(f"AI_PROVIDER desconhecido: {settings.ai_provider}") from None
