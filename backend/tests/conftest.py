import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.main import app
from app.seed import popular
from app.services.ai.factory import get_ai_provider
from app.services.ai.mock_provider import MockProvider


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as sessao:
        popular(sessao)
    return engine


@pytest.fixture
def client(engine):
    def sessao_de_teste():
        with Session(engine) as sessao:
            yield sessao

    app.dependency_overrides[get_session] = sessao_de_teste
    app.dependency_overrides[get_ai_provider] = MockProvider  # testes nunca chamam a API
    yield TestClient(app)
    app.dependency_overrides.clear()
