from sqlalchemy.orm import Session

from app.models import TelaGerada
from tests.test_telas import DEPENDENTE, SALDO, TITULAR, consulta, criar, usar_ia


def montar_tela(client, *blocos, quem=TITULAR):
    usar_ia({"titulo": "Minha", "blocos": list(blocos)})
    return criar(client, "tela", quem).json()["id"]


def editar(client, tela_id, *operacoes, quem=TITULAR, **mais):
    recebido = usar_ia({"operacoes": list(operacoes)} | mais)
    pedido = {"pedido": "mude isso", "editar": True, "tela_aberta": {"tela_id": tela_id}}
    return client.post("/api/telas", json=pedido, headers=quem), recebido


def guardada(engine, tela_id):
    with Session(engine) as sessao:
        return sessao.get(TelaGerada, tela_id).spec["blocos"]


def alterar(bloco, **mudancas):
    return {"acao": "alterar", "bloco": bloco, "mudancas": mudancas}


LISTA = consulta("lista", "transacoes", "Lançamentos", limite=3)


def test_so_muda_o_que_foi_pedido(client, engine):
    original = montar_tela(client, SALDO | {"efeito": "brilho"}, LISTA)
    antes = guardada(engine, original)
    resposta, contexto = editar(client, original, alterar("b1", cor="verde"))
    depois = guardada(engine, resposta.json()["id"])

    assert [b["id"] for b in contexto["tela_aberta"]["blocos"]] == ["b1", "b2"]
    assert depois[0] == antes[0] | {"cor": "verde"}
    assert depois[1] == antes[1]
    assert guardada(engine, original) == antes  # a versão anterior continua como era


def test_inserir_mover_e_remover(client, engine):
    original = montar_tela(client, SALDO, LISTA)
    resposta, _ = editar(
        client, original,
        {"acao": "inserir", "depois_de": "b1", "novo": consulta("lista", "cartoes", "Cartões")},
        {"acao": "mover", "bloco": "b2", "depois_de": "inicio"},
        {"acao": "remover", "bloco": "b1"},
        titulo="Nova",
    )
    tela = resposta.json()
    assert tela["titulo"] == "Nova" and tela["aviso"] is None
    assert [b["titulo"] for b in tela["blocos"]] == ["Lançamentos", "Cartões"]
    assert [b["id"] for b in guardada(engine, tela["id"])] == ["b2", "b3"]


def test_organizar_em_abas_sem_reescrever_os_blocos(client, engine):
    original = montar_tela(client, SALDO, LISTA, consulta("lista", "cartoes", "Cartões"))
    antes = {b["id"]: b for b in guardada(engine, original)}
    abas = [{"titulo": "Conta", "blocos": ["b1", "b2"]}, {"titulo": "?", "blocos": ["b9"]}]
    resposta, _ = editar(client, original, {"acao": "criar_abas", "abas": abas})
    grupo, fora = guardada(engine, resposta.json()["id"])
    assert [a["titulo"] for a in grupo["abas"]] == ["Conta"]
    assert grupo["abas"][0]["blocos"] == [antes["b1"], antes["b2"]]
    assert fora == antes["b3"]


def test_mudanca_impossivel_ou_proibida_mantem_o_bloco(client, engine):
    original = montar_tela(client, SALDO, quem=DEPENDENTE)
    antes = guardada(engine, original)
    for operacao, palavra in [
        (alterar("b1", fonte="investimentos"), "perfil"),
        (alterar("b1", cor="#f00"), "não pôde"),
        (alterar("b7", cor="verde"), "não pôde"),
        ({"acao": "inserir", "novo": consulta("colunas", "rendimentos")}, "perfil"),
    ]:
        resposta, _ = editar(client, original, operacao, quem=DEPENDENTE)
        assert palavra in resposta.json()["aviso"]
        original = resposta.json()["id"]
        assert guardada(engine, original) == antes


def test_tirar_tudo_nao_gera_tela_vazia(client):
    original = montar_tela(client, SALDO)
    resposta, _ = editar(client, original, {"acao": "remover", "bloco": "b1"})
    assert resposta.status_code == 502
    assert client.get(f"/api/telas/{original}", headers=TITULAR).status_code == 200


def test_edicao_que_nao_muda_nada_nao_cria_versao(client):
    original = montar_tela(client, SALDO)
    resposta, _ = editar(client, original, alterar("b1"), aviso="Ainda não mostro metas.")
    assert (resposta.status_code, resposta.json()["detail"]) == (422, "Ainda não mostro metas.")
    assert [t["id"] for t in client.get("/api/telas", headers=TITULAR).json()] == [original]
