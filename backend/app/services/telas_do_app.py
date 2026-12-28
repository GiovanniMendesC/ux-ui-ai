"""O que cada tela feita à mão mostra, no formato das telas geradas.

Assim a IA entende "essa tela" também nas telas do banco. Ao mudar uma delas no front,
atualize aqui.
"""


def _consulta(titulo: str, mostrar: str, fonte: str, **mais) -> dict:
    base = {"tipo": "consulta", "titulo": titulo, "mostrar": mostrar, "fonte": fonte}
    return base | mais


_saldo = _consulta("Saldo disponível", "numero", "contas")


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
            _consulta("Últimos lançamentos", "lista", "transacoes", limite=5),
        ],
    ),
    "/extrato": ("Extrato", [_consulta("Lançamentos", "lista", "transacoes", limite=50)]),
    "/transferir": ("Transferir (Pix)", [_atalho("transferir", "Fazer um Pix")]),
    "/boleto": ("Pagar boleto", [_atalho("boleto", "Pagar boleto")]),
    "/cartoes": ("Cartões", [_consulta("Cartões", "lista", "cartoes")]),
    "/investimentos": (
        "Investimentos",
        [
            _consulta("Total investido", "numero", "investimentos"),
            _consulta("Como está dividido", "proporcao", "investimentos"),
            _consulta("Investimentos", "lista", "investimentos"),
        ],
    ),
}
