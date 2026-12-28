import unicodedata

from motor_telas.ia.base import AIProvider, PedidoNaoEntendido

from app.models import CATEGORIAS


def _sem_acento(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


class MockProvider(AIProvider):
    """IA SIMULADA por palavras-chave: serve para testar o fluxo, não é inteligência."""

    name = "mock"

    def editar_tela(self, pedido: str, contexto: dict) -> dict:
        """Tira, pinta ou acrescenta, conforme as palavras do pedido."""
        texto = _sem_acento(pedido)
        blocos = contexto["tela_aberta"]["blocos"]
        if any(p in texto for p in ("tira", "remov", "apaga")):
            citados = [b for b in blocos if any(
                palavra in texto for palavra in _sem_acento(b["titulo"]).split() if len(palavra) > 3
            )]
            operacoes = [{"acao": "remover", "bloco": b["id"]} for b in citados]
        elif cor := next((c for c in ("roxo", "rosa", "verde", "neutro") if c in texto), None):
            operacoes = [
                {"acao": "alterar", "bloco": b["id"], "mudancas": {"cor": cor}} for b in blocos
            ]
        else:
            sem_tela = {k: v for k, v in contexto.items() if k not in ("tela_aberta", "modo")}
            novos = self.gerar_tela(pedido, sem_tela)["blocos"]
            operacoes = [{"acao": "inserir", "novo": b} for b in novos]
        if not operacoes:
            raise PedidoNaoEntendido
        return {"operacoes": operacoes}

    def gerar_tela(self, pedido: str, contexto: dict) -> dict:
        texto = _sem_acento(pedido)
        recursos, atalhos = contexto["recursos"], contexto["atalhos"]
        categoria = next((c for c in CATEGORIAS if _sem_acento(c) in texto), None)
        por_mes = any(p in texto for p in ("por mes", "mes a mes", "mensal"))
        periodo = "mes_atual" if " mes" in texto and not por_mes else "tudo"
        investe = "investimentos" in recursos
        blocos: list[dict] = []

        def tem(*palavras: str) -> bool:
            return any(p in texto for p in palavras)

        def consulta(titulo: str, mostrar: str, fonte: str, **mais) -> None:
            blocos.append(
                {"tipo": "consulta", "titulo": titulo, "mostrar": mostrar, "fonte": fonte} | mais
            )

        def atalho(titulo: str, destino: str) -> None:
            blocos.append({"tipo": "atalho", "titulo": titulo, "destino": destino})

        mensal = {"agrupar": "data", "por": "mes"}
        if tem("saldo", "quanto tenho"):
            consulta("Saldo disponível", "numero", "contas")
        if por_mes and tem("extrato"):
            rende = investe and tem("invest", "rend")
            juntar = {"juntar": ["rendimentos"]} if rende else {}
            consulta("Extrato por mês", "lista", "transacoes", **mensal, **juntar)
            consulta("Entradas e saídas", "colunas", "transacoes", **mensal, dividir="sentido")
            if rende:
                consulta("Rendimento por mês", "colunas", "rendimentos")
        elif categoria or tem("gast", "despesa", "extrato"):
            filtros = [{"campo": "sentido", "igual": "Saídas"}]
            if categoria:
                filtros.append({"campo": "categoria", "igual": categoria})
            recorte = {"filtros": filtros, "periodo": periodo}
            nome = f" com {categoria.lower()}" if categoria else ""
            quando = " no mês" if periodo == "mes_atual" else ""
            consulta(f"Total gasto{nome}{quando}", "numero", "transacoes", **recorte)
            if not categoria:
                consulta("Gastos por categoria", "barras", "transacoes", **recorte)
            consulta("Lançamentos", "lista", "transacoes", **recorte)

        desenha = tem("grafico", "evolu", "semana", "pizza", "rosca")
        montou = any(b["mostrar"] in ("colunas", "linha", "area", "empilhadas") for b in blocos)
        if desenha and not montou:
            forma = next((f for f in ("linha", "area", "empilhad") if f in texto), "colunas")
            forma = "empilhadas" if forma == "empilhad" else forma
            fatias = next((f for f in ("pizza", "rosca") if f in texto), "proporcao")
            por = "mes" if por_mes else "semana"
            consulta(f"Gastos por {por.replace('mes', 'mês')}", forma, "transacoes", por=por)
            consulta("Para onde foi", fatias, "transacoes")
        if tem("cartao", "cartoes") and tem("gast", "despesa"):
            consulta("Gasto por cartão", "proporcao", "transacoes", agrupar="cartao")
            blocos.insert(0, blocos.pop())
        if tem("cartao", "cartoes"):
            consulta("Seus cartões", "lista", "cartoes")
            atalho("Gerenciar cartões", "cartoes")
        if tem("invest", "aplica", "rend") and investe and not (por_mes and tem("extrato")):
            consulta("Total investido", "numero", "investimentos")
            consulta("Seus investimentos", "lista", "investimentos")
        if tem("transfer", "pix") and "transferir" in atalhos:
            atalho("Fazer um Pix", "transferir")
        if tem("boleto", "pagar") and "boleto" in atalhos:
            atalho("Pagar boleto", "boleto")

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
            blocos = [
                b | {"estilo": "carrossel"} if b.get("mostrar") == "lista" else b for b in blocos
            ]

        if tem("abas") and len(blocos) > 1:
            abas = [{"titulo": b["titulo"][:24], "blocos": [b]} for b in blocos[:4]]
            blocos = [{"tipo": "abas", "titulo": "Seções", "abas": abas}]

        if not blocos:
            raise PedidoNaoEntendido
        return {"titulo": pedido.strip().capitalize()[:60], "blocos": blocos[:10]}
