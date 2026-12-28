import unicodedata

from app.services.ai.base import AIProvider, PedidoNaoEntendido


def _sem_acento(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


class MockProvider(AIProvider):
    """IA SIMULADA por palavras-chave: serve para testar o fluxo, não é inteligência."""

    name = "mock"

    def gerar_tela(self, pedido: str, contexto: dict) -> dict:
        texto = _sem_acento(pedido)
        acoes = contexto["recursos"].get("transacoes", {}).get("acoes", [])
        categoria = next((c for c in contexto["categorias"] if _sem_acento(c) in texto), None)
        por_mes = any(p in texto for p in ("por mes", "mes a mes", "mensal"))
        periodo = "mes_atual" if " mes" in texto and not por_mes else "tudo"
        investe = "investimentos" in contexto["recursos"]
        blocos: list[dict] = []

        def tem(*palavras: str) -> bool:
            return any(p in texto for p in palavras)

        if tem("saldo", "quanto tenho"):
            blocos.append({"tipo": "resumo", "titulo": "Saldo disponível", "medida": "saldo"})
        if por_mes and tem("extrato") and "transacoes" in contexto["recursos"]:
            blocos.append(
                {"tipo": "lista", "titulo": "Extrato por mês", "fonte": "transacoes",
                 "agrupar": "mes", "rendimentos": investe and tem("invest", "rend")}
            )
            blocos.append(
                {"tipo": "colunas", "titulo": "Entradas e saídas", "agrupar": "mes",
                 "dados": "entradas_saidas"}
            )
            if investe and tem("invest", "rend"):
                blocos.append(
                    {"tipo": "colunas", "titulo": "Rendimento por mês", "dados": "rendimentos"}
                )
        elif categoria or tem("gast", "despesa", "extrato"):
            filtro = {"categoria": categoria, "periodo": periodo, "sentido": "saida"}
            nome = f" com {categoria.lower()}" if categoria else ""
            quando = " no mês" if periodo == "mes_atual" else ""
            blocos.append(
                {"tipo": "resumo", "titulo": f"Total gasto{nome}{quando}",
                 "medida": "total", "filtro": filtro}
            )
            if not categoria:
                blocos.append(
                    {"tipo": "por_categoria", "titulo": "Gastos por categoria", "filtro": filtro}
                )
            blocos.append(
                {"tipo": "lista", "titulo": "Lançamentos", "fonte": "transacoes", "filtro": filtro}
            )
        desenha = tem("grafico", "evolu", "semana", "pizza", "rosca")
        montou = any(b["tipo"] == "colunas" for b in blocos)
        if desenha and not montou and "transacoes" in contexto["recursos"]:
            forma = next((f for f in ("linha", "area", "empilhad") if f in texto), "colunas")
            forma = "empilhadas" if forma == "empilhad" else forma
            fatias = next((f for f in ("pizza", "rosca") if f in texto), "barra")
            agrupar = "mes" if tem("por mes", "mensal", "mes a mes") else "semana"
            blocos.append(
                {"tipo": "colunas", "titulo": f"Gastos por {agrupar.replace('mes', 'mês')}",
                 "forma": forma, "agrupar": agrupar}
            )
            blocos.append(
                {"tipo": "composicao", "titulo": "Para onde foi", "fonte": "gastos",
                 "forma": fatias}
            )
        if tem("cartao", "cartoes") and tem("gast", "despesa"):
            blocos.insert(
                0, {"tipo": "composicao", "titulo": "Gasto por cartão", "fonte": "cartoes"}
            )
        if tem("cartao", "cartoes"):
            blocos.append({"tipo": "lista", "titulo": "Seus cartões", "fonte": "cartoes"})
            blocos.append({"tipo": "atalho", "titulo": "Gerenciar cartões", "destino": "cartoes"})
        if tem("invest", "aplica", "rend") and investe and not (por_mes and tem("extrato")):
            blocos.append({"tipo": "resumo", "titulo": "Total investido", "medida": "investido"})
            blocos.append(
                {"tipo": "lista", "titulo": "Seus investimentos", "fonte": "investimentos"}
            )
        if tem("transfer", "pix") and "transferir" in acoes:
            blocos.append({"tipo": "atalho", "titulo": "Fazer um Pix", "destino": "transferir"})
        if tem("boleto", "pagar") and "pagar_boleto" in acoes:
            blocos.append({"tipo": "atalho", "titulo": "Pagar boleto", "destino": "boleto"})

        aberta = contexto.get("tela_aberta")
        if aberta and (contexto.get("modo") == "editar" or tem("essa tela", "esta tela")):
            blocos = aberta["blocos"] + blocos
        aparencia = {}
        if tem("compact", "pequen"):
            aparencia["tamanho"] = "compacto"
        if tem("grande"):
            aparencia["tamanho"] = "grande"
        if tem("lado a lado", "do lado"):
            aparencia["largura"] = "metade"
        cor = next((c for c in ("roxo", "rosa", "verde", "neutro") if c in texto), None)
        if cor:
            aparencia["cor"] = cor
        blocos = [b | aparencia for b in blocos]
        if tem("carrossel"):
            blocos = [b | {"estilo": "carrossel"} if b["tipo"] == "lista" else b for b in blocos]

        if tem("abas") and len(blocos) > 1:
            abas = [{"titulo": b["titulo"][:24], "blocos": [b]} for b in blocos[:4]]
            blocos = [{"tipo": "abas", "titulo": "Seções", "abas": abas}]

        if not blocos:
            raise PedidoNaoEntendido
        return {"titulo": pedido.strip().capitalize()[:60], "blocos": blocos[:10]}
