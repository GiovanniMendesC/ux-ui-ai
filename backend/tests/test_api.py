from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_analise_simulada():
    resposta = client.post("/api/analises", json={"descricao": "tela de login"})
    assert resposta.status_code == 200
    assert resposta.json()["provider"] == "mock"
    assert "tela de login" in resposta.json()["resultado"]


def test_descricao_vazia():
    assert client.post("/api/analises", json={"descricao": ""}).status_code == 422
