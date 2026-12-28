from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.services.ai.base import AIProvider
from app.services.ai.factory import get_ai_provider

router = APIRouter(prefix="/api")


class AnalysisRequest(BaseModel):
    descricao: str = Field(min_length=1, max_length=5000)


class AnalysisResponse(BaseModel):
    provider: str
    resultado: str


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/analises")
def criar_analise(
    pedido: AnalysisRequest, ai: AIProvider = Depends(get_ai_provider)
) -> AnalysisResponse:
    return AnalysisResponse(provider=ai.name, resultado=ai.analisar_interface(pedido.descricao))
