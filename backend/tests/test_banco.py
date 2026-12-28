import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import NivelAcesso, Usuario
from app.seed import popular
from app.services.permissoes import filtrar

TITULAR = {"X-Usuario-Id": "1"}
DEPENDENTE = {"X-Usuario-Id": "2"}


def saldo(client, quem):
    return client.get("/api/conta", headers=quem).json()["itens"][0]["saldo"]


def test_seed_nao_duplica(engine):
    with Session(engine) as sessao:
        assert popular(sessao) is False


def test_numero_da_conta_conforme_perfil(client):
    titular = client.get("/api/conta", headers=TITULAR).json()["itens"][0]
    dependente = client.get("/api/conta", headers=DEPENDENTE).json()["itens"][0]
    assert titular["numero"] == "000001-0"
    assert dependente["numero"] == "******-0"


def test_campo_fora_do_catalogo_ou_oculto_nao_sai(engine):
    with Session(engine) as sessao:
        marina = sessao.scalars(select(Usuario).where(Usuario.nome.startswith("Marina"))).one()
        marina.perfil.excecoes[0].nivel = NivelAcesso.OCULTO
        dados = {"agencia": "0001", "numero": "000001-0", "campo_novo": "x"}
        assert filtrar(marina, "contas", dados) == {"agencia": "0001"}


def test_cada_um_ve_so_a_propria_conta(client):
    extrato = client.get("/api/transacoes", headers=DEPENDENTE).json()["itens"]
    assert [t["descricao"] for t in extrato] == ["Lanchonete da Escola", "Pix de Marina"]
    assert [t["cartao"] for t in extrato] == ["5678", None]


def test_transferencia_debita_e_entra_no_extrato(client):
    pedido = {"destino": "Ana", "valor_centavos": 1000}
    assert client.post("/api/transferencias", json=pedido, headers=TITULAR).status_code == 201
    assert saldo(client, TITULAR) == 283350
    extrato = client.get("/api/transacoes", headers=TITULAR).json()["itens"]
    assert extrato[0]["descricao"] == "Pix para Ana"


@pytest.mark.parametrize(
    "quem, valor, esperado",
    [(DEPENDENTE, 10001, 409), (TITULAR, 999999, 409), (TITULAR, 0, 422), (TITULAR, -5, 422)],
)
def test_transferencias_recusadas_nao_mudam_o_saldo(client, quem, valor, esperado):
    antes = saldo(client, quem)
    pedido = {"destino": "Ana", "valor_centavos": valor}
    assert client.post("/api/transferencias", json=pedido, headers=quem).status_code == esperado
    assert saldo(client, quem) == antes


def test_dependente_nao_paga_boleto(client):
    pedido = {"codigo": "123", "valor_centavos": 100}
    assert client.post("/api/boletos", json=pedido, headers=DEPENDENTE).status_code == 403
    assert client.post("/api/boletos", json=pedido, headers=TITULAR).status_code == 201


def test_cartao_de_outra_pessoa(client):
    assert client.post("/api/cartoes/1/bloquear", headers=DEPENDENTE).status_code == 404


def test_dependente_bloqueia_mas_nao_desbloqueia(client):
    assert client.post("/api/cartoes/2/bloquear", headers=DEPENDENTE).json()["bloqueado"]
    assert client.post("/api/cartoes/2/desbloquear", headers=DEPENDENTE).status_code == 403


def test_usuario_desconhecido(client):
    assert client.get("/api/conta", headers={"X-Usuario-Id": "99"}).status_code == 401


def test_investimentos_so_para_quem_tem_permissao(client):
    itens = client.get("/api/investimentos", headers=TITULAR).json()["itens"]
    assert [i["nome"] for i in itens][0] == "CDB Banco Modelo"
    assert client.get("/api/investimentos", headers=DEPENDENTE).status_code == 403
    assert "investimentos" not in client.get("/api/permissoes", headers=DEPENDENTE).json()
