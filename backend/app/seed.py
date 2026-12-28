"""Dados fictícios do banco. Uso: python -m app.seed (depois de `alembic upgrade head`)."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    Campo,
    Cartao,
    Conta,
    NivelAcesso,
    Perfil,
    Permissao,
    PermissaoCampo,
    TipoTransacao,
    Transacao,
    Usuario,
)

PERMISSOES = {
    "titular": {
        "contas": ["ver"],
        "transacoes": ["ver", "transferir", "pagar_boleto"],
        "cartoes": ["ver", "bloquear", "desbloquear"],
    },
    "dependente": {
        "contas": ["ver"],
        "transacoes": ["ver", "transferir"],
        "cartoes": ["ver", "bloquear"],
    },
}

# (nome, rótulo, tipo, sensível)
CAMPOS = {
    "contas": [
        ("id", "Código", "numero", False),
        ("agencia", "Agência", "texto", False),
        ("numero", "Conta", "texto", True),
        ("saldo", "Saldo", "dinheiro", False),
        ("limite_transferencia", "Limite por transferência", "dinheiro", False),
    ],
    "transacoes": [
        ("id", "Código", "numero", False),
        ("data", "Data", "data", False),
        ("tipo", "Tipo", "opcao", False),
        ("descricao", "Descrição", "texto", False),
        ("categoria", "Categoria", "texto", False),
        ("valor", "Valor", "dinheiro", False),
    ],
    "cartoes": [
        ("id", "Código", "numero", False),
        ("final", "Final do cartão", "texto", False),
        ("bloqueado", "Bloqueado", "booleano", False),
    ],
}

# Só as exceções à regra padrão.
EXCECOES = {"titular": [("contas", "numero")]}

# (dias atrás, tipo, descrição, categoria, valor em centavos)
EXTRATO = [
    (26, TipoTransacao.DEPOSITO, "Salário", "Renda", 450000),
    (22, TipoTransacao.BOLETO, "Conta de luz", "Contas", -18740),
    (18, TipoTransacao.COMPRA, "Mercado Bom Preço", "Mercado", -32415),
    (12, TipoTransacao.COMPRA, "Farmácia Central", "Saúde", -6890),
    (9, TipoTransacao.COMPRA, "Mercado Bom Preço", "Mercado", -21730),
    (6, TipoTransacao.PIX, "Pix para Léo", "Transferência", -5000),
    (3, TipoTransacao.COMPRA, "Cinema Estrela", "Lazer", -7200),
    (1, TipoTransacao.COMPRA, "Padaria da Praça", "Mercado", -2350),
]
EXTRATO_DEPENDENTE = [
    (6, TipoTransacao.PIX, "Pix de Marina", "Transferência", 5000),
    (2, TipoTransacao.COMPRA, "Lanchonete da Escola", "Alimentação", -1800),
]


def popular(sessao: Session) -> bool:
    """Insere o cenário. Não faz nada se o banco já tiver dados."""
    if sessao.scalar(select(Perfil).limit(1)):
        return False

    campos = {
        (recurso, nome): Campo(
            recurso=recurso, nome=nome, rotulo=rotulo, tipo=tipo, sensivel=sensivel
        )
        for recurso, lista in CAMPOS.items()
        for nome, rotulo, tipo, sensivel in lista
    }
    sessao.add_all(campos.values())

    perfis = {
        nome: Perfil(
            nome=nome,
            permissoes=[
                Permissao(recurso=recurso, acao=acao)
                for recurso, acoes in recursos.items()
                for acao in acoes
            ],
            excecoes=[
                PermissaoCampo(campo=campos[chave], nivel=NivelAcesso.TOTAL)
                for chave in EXCECOES.get(nome, [])
            ],
        )
        for nome, recursos in PERMISSOES.items()
    }
    titular = Usuario(nome="Marina (titular)", perfil=perfis["titular"])
    dependente = Usuario(nome="Léo (dependente)", perfil=perfis["dependente"])
    contas = [
        (titular, "000001-0", 284350, None, "1234", EXTRATO),
        (dependente, "000002-0", 12500, 10000, "5678", EXTRATO_DEPENDENTE),
    ]
    for dono, numero, saldo, limite, final, extrato in contas:
        conta = Conta(
            agencia="0001", numero=numero, saldo_centavos=saldo,
            limite_transferencia_centavos=limite, titular=dono,
        )
        sessao.add(conta)
        sessao.flush()
        sessao.add(Cartao(conta_id=conta.id, final=final))
        sessao.add_all(
            Transacao(
                conta_id=conta.id, tipo=tipo, descricao=descricao, categoria=categoria,
                valor_centavos=valor, data=date.today() - timedelta(days=dias),
            )
            for dias, tipo, descricao, categoria, valor in extrato
        )
    sessao.commit()
    return True


if __name__ == "__main__":
    with SessionLocal() as sessao:
        print("Cenário criado." if popular(sessao) else "O banco já tem dados; nada foi alterado.")
