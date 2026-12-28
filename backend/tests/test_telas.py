import json
from types import SimpleNamespace

import pytest
from sqlalchemy.orm import Session

from app.main import app
from app.models import TelaGerada
from motor_telas.ia.base import AIProvider
from app.services.ai.factory import get_ai_provider
from app.services.ai.gemini_provider import GeminiProvider

TITULAR = {"X-Usuario-Id": "1"}
DEPENDENTE = {"X-Usuario-Id": "2"}


def criar(client, pedido, quem=TITULAR):
    return client.post("/api/telas", json={"pedido": pedido}, headers=quem)


def consulta(mostrar, fonte, titulo="y", **mais):
    return {"tipo": "consulta", "titulo": titulo, "mostrar": mostrar, "fonte": fonte} | mais


SALDO = consulta("numero", "contas", "s")


def usar_ia(devolve):
    """Troca a IA por uma que devolve exatamente `devolve` e registra o que recebeu."""
    recebido = {}

    class IAFalsa(AIProvider):
        name = "falsa"

        def gerar_tela(self, pedido, contexto):
            recebido.update(contexto)
            return devolve

        def editar_tela(self, pedido, contexto):
            recebido.update(contexto)
            return devolve

    app.dependency_overrides[get_ai_provider] = IAFalsa
    return recebido


def test_pedido_vira_tela_salva(client):
    tela = criar(client, "quanto gastei com mercado").json()
    total, lista = tela["blocos"]
    extrato = client.get("/api/transacoes", headers=TITULAR).json()["itens"]
    assert total["valor"] == -sum(t["valor"] for t in extrato if t["categoria"] == "Mercado")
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


class ClienteFalso:
    """Imita o cliente do Gemini, sem rede."""

    def __init__(self, texto=None, erro=None):
        self.texto, self.erro, self.interactions = texto, erro, self

    def create(self, **enviado):
        self.enviado = enviado
        if self.erro:
            raise self.erro
        return SimpleNamespace(output_text=self.texto)


def usar_gemini(cliente):
    ia = GeminiProvider.__new__(GeminiProvider)  # sem chave nem cliente real
    ia.cliente = cliente
    app.dependency_overrides[get_ai_provider] = lambda: ia


def test_gemini_monta_tela(client):
    cliente = ClienteFalso(json.dumps({"titulo": "Saldo", "blocos": [SALDO]}))
    usar_gemini(cliente)
    assert criar(client, "meu saldo").json()["blocos"][0]["valor"] == 284350
    assert cliente.enviado["store"] is False
    assert "284350" not in cliente.enviado["input"]
    assert "oneOf" not in str(cliente.enviado["response_format"])
    campos = list(cliente.enviado["response_format"]["schema"]["$defs"]["Consulta"]["properties"])
    assert campos.index("fonte") < campos.index("agrupar") < campos.index("largura")


def test_gemini_respostas_ruins(client):
    for texto, status in (('{"titulo": "x", "blocos": []}', 422), ("não é json", 502)):
        usar_gemini(ClienteFalso(texto))
        assert criar(client, "conte uma piada").status_code == status


def test_gemini_fora_do_ar(client):
    usar_gemini(ClienteFalso(erro=ConnectionError("sem rede")))
    resposta = criar(client, "meu saldo")
    assert resposta.status_code == 503
    assert "sem rede" not in resposta.text


def test_tela_de_investimentos(client):
    total, lista = criar(client, "meus investimentos").json()["blocos"]
    assert total["valor"] == 534210 + 318745 + 194380 + 83120
    assert len(lista["itens"]) == 4
    assert criar(client, "meus investimentos", DEPENDENTE).status_code == 422
    contexto = usar_ia({"titulo": "x", "blocos": [consulta("lista", "investimentos")]})
    assert criar(client, "investimentos", DEPENDENTE).status_code == 403
    assert "investimentos" not in contexto["recursos"]


def test_graficos(client):
    blocos = criar(client, "gráfico dos meus gastos por mês").json()["blocos"]
    por_tipo = {b["tipo"]: b for b in blocos}
    colunas, composicao = por_tipo["colunas"], por_tipo["composicao"]
    assert composicao["campo"] == "categoria"  # o front usa para escolher as cores
    total = sum(i["valor"] for i in composicao["itens"])
    assert colunas["agrupar"] == "mes" and len(colunas["itens"]) == 6
    assert total >= sum(i["valor"] for i in composicao["itens"][:1]) > 0


def test_composicao_de_investimentos_exige_permissao(client):
    usar_ia({"titulo": "x", "blocos": [consulta("proporcao", "investimentos")]})
    assert criar(client, "gráfico", DEPENDENTE).status_code == 403
    assert len(criar(client, "gráfico").json()["blocos"][0]["itens"]) == 4


def test_formas_de_grafico(client):
    blocos = criar(client, "gráfico de área e pizza").json()["blocos"]
    por_tipo = {b["tipo"]: b for b in blocos}
    assert por_tipo["colunas"]["forma"] == "area"
    assert por_tipo["composicao"]["forma"] == "pizza"
    pilhas = criar(client, "gráfico empilhado").json()["blocos"][0]
    assert pilhas["dividir"] == "categoria"
    for semana in pilhas["itens"]:
        assert semana["valor"] == sum(p["valor"] for p in semana["partes"])


def test_gasto_por_cartao(client):
    bloco = criar(client, "quanto gastei em cada cartão").json()["blocos"][0]
    assert bloco["campo"] == "cartao"
    assert {i["rotulo"] for i in bloco["itens"]} == {"Cartão final 1234", "Cartão final 9012"}
    extrato = client.get("/api/transacoes", headers=TITULAR).json()["itens"]
    assert sum(i["valor"] for i in bloco["itens"]) == -sum(
        t["valor"] for t in extrato if t["cartao"]
    )


def test_aviso_do_que_ficou_de_fora(client):
    usar_ia({"titulo": "x", "aviso": "Ainda não mostro metas.", "blocos": [SALDO]})
    assert criar(client, "saldo e metas").json()["aviso"] == "Ainda não mostro metas."
    boleto = {"tipo": "atalho", "titulo": "b", "destino": "boleto"}
    usar_ia({"titulo": "x", "blocos": [SALDO, boleto]})
    assert "perfil" in criar(client, "pagar", DEPENDENTE).json()["aviso"]


def test_gemini_explica_quando_nao_da(client):
    usar_gemini(ClienteFalso('{"titulo": "x", "aviso": "Ainda não mostro metas.", "blocos": []}'))
    resposta = criar(client, "minhas metas")
    assert (resposta.status_code, resposta.json()["detail"]) == (422, "Ainda não mostro metas.")


def test_extrato_por_mes_com_rendimentos(client):
    pedido = "extrato separado por mês com rendimento dos investimentos"
    lista, entradas, rendimento = criar(client, pedido).json()["blocos"]
    grupos = lista["grupos"]
    assert len(grupos) >= 6
    for grupo in grupos:
        normais = [i for i in grupo["itens"] if i["categoria"] != "Investimentos"]
        assert grupo["entradas"] == sum(i["valor"] for i in normais if i["valor"] > 0)
        assert grupo["saidas"] == -sum(i["valor"] for i in normais if i["valor"] < 0)
    assert [s["chave"] for s in entradas["series"]] == ["Entradas", "Saídas"]
    assert {p["chave"] for p in entradas["itens"][-1]["partes"]} <= {"Entradas", "Saídas"}
    # a soma dos meses é o resultado acumulado que a tela de investimentos mostra
    investimentos = client.get("/api/investimentos", headers=TITULAR).json()["itens"]
    acumulado = sum(i["valor"] - i["aplicado"] for i in investimentos)
    assert sum(g["rendimento"] or 0 for g in grupos) == acumulado
    assert sum(i["valor"] for i in rendimento["itens"]) == acumulado


def test_rendimentos_exigem_permissao(client):
    usar_ia(
        {
            "titulo": "x",
            "blocos": [
                consulta("lista", "transacoes", agrupar="data", por="mes", juntar=["rendimentos"]),
                consulta("colunas", "rendimentos", "z"),
            ],
        }
    )
    tela = criar(client, "extrato", DEPENDENTE).json()
    (lista,) = tela["blocos"]
    assert tela["aviso"]
    assert all(g["rendimento"] is None for g in lista["grupos"])
    assert not any(i["categoria"] == "Investimentos" for g in lista["grupos"] for i in g["itens"])


def test_excluir_tela(client):
    tela = criar(client, "meu saldo").json()["id"]
    assert client.delete(f"/api/telas/{tela}", headers=DEPENDENTE).status_code == 404
    assert client.delete(f"/api/telas/{tela}", headers=TITULAR).status_code == 204
    assert client.get(f"/api/telas/{tela}", headers=TITULAR).status_code == 404
    assert client.get("/api/telas", headers=TITULAR).json() == []


def test_editar_cria_nova_versao(client, engine):
    antiga = criar(client, "meu saldo").json()["id"]
    nova = client.post(
        "/api/telas",
        json={"pedido": "inclua meus cartões", "editar": True, "tela_aberta": {"tela_id": antiga}},
        headers=TITULAR,
    ).json()
    assert [b["tipo"] for b in nova["blocos"]][:2] == ["resumo", "lista"]
    assert [t["id"] for t in client.get("/api/telas", headers=TITULAR).json()] == [nova["id"]]
    with Session(engine) as sessao:  # a antiga continua guardada para a avaliação
        assert sessao.get(TelaGerada, nova["id"]).origem_id == antiga
        assert sessao.get(TelaGerada, antiga).excluida


def test_ia_sabe_qual_tela_esta_aberta(client):
    contexto = usar_ia({"titulo": "x", "blocos": []})
    pedido = {"pedido": "melhore essa tela", "tela_aberta": {"rota": "/"}}
    client.post("/api/telas", json=pedido, headers=DEPENDENTE)
    aberta = contexto["tela_aberta"]
    assert aberta["titulo"] == "Início"
    # o dependente não paga boleto: o atalho não vai para a IA
    assert "boleto" not in str(aberta)
    assert "12500" not in str(contexto)


def test_abas(client):
    (abas,) = criar(client, "saldo e cartões em abas").json()["blocos"]
    assert abas["tipo"] == "abas" and len(abas["abas"]) >= 2
    assert abas["abas"][0]["blocos"][0]["valor"] == 284350


def test_abas_respeitam_permissoes(client):
    investido = consulta("numero", "investimentos", "i")
    abas = [{"titulo": "a", "blocos": [SALDO]}, {"titulo": "b", "blocos": [investido]}]
    usar_ia({"titulo": "x", "blocos": [{"tipo": "abas", "titulo": "y", "abas": abas}]})
    tela = criar(client, "resumo", DEPENDENTE).json()
    assert [a["titulo"] for a in tela["blocos"][0]["abas"]] == ["a"]
    assert tela["aviso"]


def test_excessos_da_ia_sao_ajustados(client):
    lista = consulta("lista", "transacoes", "t" * 90, limite=100)
    abas = [{"titulo": "a", "blocos": [lista] * 8}, {"titulo": "vazia", "blocos": []}]
    usar_ia({"titulo": "x", "blocos": [{"tipo": "abas", "titulo": "y", "abas": abas}] + [lista] * 12})
    resposta = criar(client, "tudo")
    assert resposta.status_code == 201
    blocos = resposta.json()["blocos"]
    assert len(blocos) == 10
    (aba,) = blocos[0]["abas"]
    assert len(aba["blocos"]) == 6
    assert len(blocos[1]["titulo"]) == 60


def test_aparencia_dos_blocos(client):
    saldo = criar(client, "saldo verde lado a lado").json()["blocos"][0]
    assert (saldo["cor"], saldo["largura"], saldo["efeito"]) == ("verde", "metade", "vidro")


def test_lista_e_numero_grande_ocupam_a_largura_toda(client):
    largo = {"largura": "metade", "tamanho": "grande"}
    cartoes = consulta("lista", "cartoes", "l", largura="metade", estilo="carrossel")
    usar_ia({"titulo": "x", "blocos": [SALDO | largo, cartoes]})
    resumo, lista = criar(client, "tela").json()["blocos"]
    assert resumo["largura"] == lista["largura"] == "inteira"
    assert lista["estilo"] == "carrossel"


def test_cor_fora_do_tema_e_recusada(client):
    usar_ia({"titulo": "x", "blocos": [SALDO | {"cor": "#ff0000"}]})
    assert criar(client, "tela").status_code == 502


def test_bloco_com_defeito_nao_derruba_a_tela(client):
    ruim = {"tipo": "html", "titulo": "y", "codigo": "<script>"}
    inventado = consulta("numero", "cofres")
    abas = {"tipo": "abas", "titulo": "a", "abas": [{"titulo": "1", "blocos": [ruim, SALDO]}]}
    usar_ia({"titulo": "x", "blocos": [SALDO, inventado, ruim, abas]})
    tela = criar(client, "detalhes").json()
    assert [b["tipo"] for b in tela["blocos"]] == ["resumo", "abas"]
    assert [b["tipo"] for b in tela["blocos"][1]["abas"][0]["blocos"]] == ["resumo"]
    assert "perfil" not in tela["aviso"]
    assert "script" not in str(tela)


@pytest.mark.parametrize(
    "bloco",
    [
        # o dependente vê o número da conta mascarado: não pode usá-lo para recortar
        consulta("numero", "contas", filtros=[{"campo": "numero", "igual": "000002-0"}]),
        consulta("barras", "contas", agrupar="numero", campo="saldo"),
        consulta("barras", "contas", agrupar="saldo", campo="numero"),
        # e não vê investimentos nem rendimentos
        consulta("colunas", "rendimentos"),
    ],
)
def test_campo_escondido_nao_filtra_agrupa_nem_soma(client, bloco):
    usar_ia({"titulo": "x", "blocos": [bloco]})
    assert criar(client, "tela", DEPENDENTE).status_code == 403


@pytest.mark.parametrize(
    "bloco",
    [
        consulta("numero", "transacoes", campo="descricao"),  # texto não se soma
        consulta("numero", "transacoes", filtros=[{"campo": "categoria", "igual": "Viagem"}]),
        consulta("lista", "cartoes", agrupar="data"),  # cartão não tem data
        consulta("numero", "transacoes", filtros=[{"campo": "senha", "igual": "1"}]),
    ],
)
def test_consulta_que_nao_faz_sentido_e_recusada(client, bloco):
    usar_ia({"titulo": "x", "blocos": [bloco]})
    assert criar(client, "tela").status_code == 502


def test_mascarado_aparece_mascarado_na_lista(client):
    usar_ia({"titulo": "x", "blocos": [consulta("lista", "contas")]})
    (lista,) = criar(client, "minha conta", DEPENDENTE).json()["blocos"]
    assert lista["itens"][0]["numero"] == "******-0"


def test_contagem_e_filtro_por_cartao(client):
    filtro = [{"campo": "cartao", "igual": "9012"}]
    usar_ia({"titulo": "x", "blocos": [
        consulta("numero", "transacoes", operacao="contagem", filtros=filtro),
        consulta("lista", "transacoes", filtros=filtro, limite=50),
    ]})
    total, lista = criar(client, "cartão 9012").json()["blocos"]
    assert total["formato"] == "numero" and total["valor"] == len(lista["itens"]) > 0
    assert {i["cartao"] for i in lista["itens"]} == {"9012"}


def test_gemini_tenta_de_novo_quando_sobrecarregado(client, monkeypatch):
    monkeypatch.setattr("motor_telas.ia.gemini.ESPERA", 0)

    class Sobrecarregado(ClienteFalso):
        chamadas = 0

        def create(self, **enviado):
            self.chamadas += 1
            if self.chamadas < 3:
                erro = RuntimeError("high demand")
                erro.status_code = 503
                raise erro
            return super().create(**enviado)

    cliente = Sobrecarregado(json.dumps({"titulo": "x", "blocos": [SALDO]}))
    usar_gemini(cliente)
    assert criar(client, "meu saldo").status_code == 201
    assert cliente.chamadas == 3

