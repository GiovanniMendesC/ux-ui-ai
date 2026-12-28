from app.main import app
from app.services.ai.base import AIProvider
from app.services.ai.factory import get_ai_provider

TITULAR = {"X-Usuario-Id": "1"}
DEPENDENTE = {"X-Usuario-Id": "2"}


def criar(client, pedido, quem=TITULAR):
    return client.post("/api/telas", json={"pedido": pedido}, headers=quem)


def usar_ia(devolve):
    """Troca a IA por uma que devolve exatamente `devolve` e registra o que recebeu."""
    recebido = {}

    class IAFalsa(AIProvider):
        name = "falsa"

        def gerar_tela(self, pedido, contexto):
            recebido.update(contexto)
            return devolve

    app.dependency_overrides[get_ai_provider] = IAFalsa
    return recebido


def test_pedido_vira_tela_salva(client):
    tela = criar(client, "quanto gastei com mercado").json()
    total, lista = tela["blocos"]
    assert total["valor"] == 32415 + 21730 + 2350
    assert {i["categoria"] for i in lista["itens"]} == {"Mercado"}

    assert client.get("/api/telas", headers=TITULAR).json()[0]["id"] == tela["id"]
    assert client.get(f"/api/telas/{tela['id']}", headers=TITULAR).json()["blocos"] == tela["blocos"]


def test_tela_de_outra_pessoa(client):
    tela_id = criar(client, "meu saldo").json()["id"]
    assert client.get(f"/api/telas/{tela_id}", headers=DEPENDENTE).status_code == 404
    voto = client.post(f"/api/telas/{tela_id}/avaliacao", json={"gostou": True}, headers=DEPENDENTE)
    assert voto.status_code == 404


def test_avaliacao(client):
    tela_id = criar(client, "meu saldo").json()["id"]
    client.post(f"/api/telas/{tela_id}/avaliacao", json={"gostou": False}, headers=TITULAR)
    assert client.get(f"/api/telas/{tela_id}", headers=TITULAR).json()["gostou"] is False


def test_pedido_nao_entendido(client):
    assert criar(client, "conte uma piada").status_code == 422


def test_bloco_sem_permissao_e_descartado(client):
    usar_ia({
        "titulo": "x",
        "blocos": [
            {"tipo": "atalho", "titulo": "Boleto", "destino": "boleto"},
            {"tipo": "atalho", "titulo": "Extrato", "destino": "extrato"},
        ],
    })
    blocos = criar(client, "pagar", DEPENDENTE).json()["blocos"]
    assert [b["destino"] for b in blocos] == ["extrato"]


def test_tela_fora_do_formato_e_recusada(client):
    usar_ia({"titulo": "x", "blocos": [{"tipo": "html", "titulo": "y", "codigo": "<script>"}]})
    assert criar(client, "qualquer coisa").status_code == 502
    assert client.get("/api/telas", headers=TITULAR).json() == []


def test_ia_nao_recebe_valores(client):
    contexto = usar_ia({"titulo": "x", "blocos": []})
    criar(client, "meu saldo")
    texto = str(contexto)
    assert "saldo" in texto
    for valor in ("284350", "000001-0", "Mercado Bom Preço", "1234"):
        assert valor not in texto
