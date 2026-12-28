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
        periodo = "mes_atual" if " mes" in texto else "tudo"
        blocos: list[dict] = []

        def tem(*palavras: str) -> bool:
            return any(p in texto for p in palavras)

        if tem("saldo", "quanto tenho"):
            blocos.append({"tipo": "resumo", "titulo": "Saldo disponível", "medida": "saldo"})
        if categoria or tem("gast", "despesa", "extrato"):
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
        if tem("cartao", "cartoes"):
            blocos.append({"tipo": "lista", "titulo": "Seus cartões", "fonte": "cartoes"})
            blocos.append({"tipo": "atalho", "titulo": "Gerenciar cartões", "destino": "cartoes"})
        if tem("transfer", "pix") and "transferir" in acoes:
            blocos.append({"tipo": "atalho", "titulo": "Fazer um Pix", "destino": "transferir"})
        if tem("boleto", "pagar") and "pagar_boleto" in acoes:
            blocos.append({"tipo": "atalho", "titulo": "Pagar boleto", "destino": "boleto"})

        if not blocos:
            raise PedidoNaoEntendido
        return {"titulo": pedido.strip().capitalize()[:60], "blocos": blocos[:6]}
