"""O que existe no Banco Modelo e quem pode o quê."""

from motor_telas.declaracao import App, Calculado, PerfilDeclarado, Recurso

from app.models import Cartao, Conta, Investimento, Transacao

BANCO = App(
    nome="Banco Modelo",
    recursos=[
        Recurso(Conta),
        Recurso(
            Transacao,
            calculados=[Calculado("cartao", "Cartão", "texto", sensivel=False)],
            acoes=["transferir", "pagar_boleto"],
        ),
        Recurso(Cartao, acoes=["bloquear", "desbloquear"]),
        Recurso(Investimento),
    ],
    perfis={
        "titular": PerfilDeclarado(
            pode={
                "contas": ["ver"],
                "transacoes": ["ver", "transferir", "pagar_boleto"],
                "cartoes": ["ver", "bloquear", "desbloquear"],
                "investimentos": ["ver"],
            },
            excecoes={"contas.numero": "total"},
        ),
        "dependente": PerfilDeclarado(
            pode={
                "contas": ["ver"],
                "transacoes": ["ver", "transferir"],
                "cartoes": ["ver", "bloquear"],
            },
        ),
    },
)
