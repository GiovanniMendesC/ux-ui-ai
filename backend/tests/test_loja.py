import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.main import app
from app.seed import popular

ATENDENTE = {"X-Usuario-Id": "1"}
GERENTE = {"X-Usuario-Id": "2"}
NOVO = {"nome": "Gil Alves", "cpf": "000.000.000-99", "telefone": "(00) 90000-0099"}


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as sessao:
        popular(sessao)

    def sessao_de_teste():
        with Session(engine) as sessao:
            yield sessao

    app.dependency_overrides[get_session] = sessao_de_teste
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_listagem_respeita_permissoes(client):
    marina = client.get("/api/clientes", headers=ATENDENTE).json()
    paulo = client.get("/api/clientes", headers=GERENTE).json()
    assert marina["itens"][0]["cpf"] == "************01"
    assert paulo["itens"][0]["cpf"] == "000.000.000-01"


def test_usuario_desconhecido(client):
    assert client.get("/api/clientes", headers={"X-Usuario-Id": "99"}).status_code == 401


def test_cadastro_com_chip_e_liberacao(client):
    criado = client.post("/api/clientes", json={**NOVO, "simcard_id": 7}, headers=ATENDENTE)
    assert criado.status_code == 201

    assert client.post("/api/simcards/7/liberar", headers=ATENDENTE).status_code == 403
    liberado = client.post("/api/simcards/7/liberar", headers=GERENTE).json()
    assert (liberado["status"], liberado["cliente"]) == ("liberado", "Gil Alves")
    assert liberado["liberado_por"].startswith("Paulo")
    assert client.post("/api/simcards/7/liberar", headers=GERENTE).status_code == 409


def test_cpf_repetido_nao_ocupa_o_chip(client):
    repetido = {**NOVO, "cpf": "000.000.000-01", "simcard_id": 7}
    assert client.post("/api/clientes", json=repetido, headers=ATENDENTE).status_code == 409
    chips = client.get("/api/simcards", headers=ATENDENTE).json()["itens"]
    assert chips[6]["status"] == "disponivel"


def test_chip_ocupado(client):
    pedido = {**NOVO, "simcard_id": 1}
    assert client.post("/api/clientes", json=pedido, headers=ATENDENTE).status_code == 409
