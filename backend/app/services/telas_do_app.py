"""O que cada tela feita à mão mostra, no formato das telas geradas.

Assim a IA entende "essa tela" também nas telas do banco. Ao mudar uma delas no front,
atualize aqui.
"""

_saldo = {"tipo": "resumo", "titulo": "Saldo disponível", "medida": "saldo"}
_lancamentos = {"tipo": "lista", "titulo": "Lançamentos", "fonte": "transacoes"}


def _atalho(destino: str, titulo: str) -> dict:
    return {
        "tipo": "atalho", "titulo": titulo, "destino": destino,
        "largura": "metade", "tamanho": "compacto",
    }


# rota do app -> (nome, blocos equivalentes)
TELAS_DO_APP = {
    "/": (
        "Início",
        [
            _saldo,
            _atalho("transferir", "Transferir"),
            _atalho("boleto", "Pagar"),
            _atalho("extrato", "Extrato"),
            _atalho("cartoes", "Cartões"),
            _lancamentos | {"titulo": "Últimos lançamentos", "limite": 5},
        ],
    ),
    "/extrato": ("Extrato", [_lancamentos | {"limite": 50}]),
    "/transferir": ("Transferir (Pix)", [_atalho("transferir", "Fazer um Pix")]),
    "/boleto": ("Pagar boleto", [_atalho("boleto", "Pagar boleto")]),
    "/cartoes": ("Cartões", [{"tipo": "lista", "titulo": "Cartões", "fonte": "cartoes"}]),
    "/investimentos": (
        "Investimentos",
        [
            {"tipo": "resumo", "titulo": "Total investido", "medida": "investido"},
            {"tipo": "composicao", "titulo": "Como está dividido", "fonte": "investimentos"},
            {"tipo": "lista", "titulo": "Investimentos", "fonte": "investimentos"},
        ],
    ),
}
