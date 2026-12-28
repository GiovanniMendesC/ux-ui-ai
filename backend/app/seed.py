"""Dados fictícios do banco. Uso: python -m app.seed (depois de `alembic upgrade head`)."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    Campo,
    Cartao,
    Conta,
    Investimento,
    NivelAcesso,
    Perfil,
    Permissao,
    PermissaoCampo,
    Rendimento,
    TipoTransacao,
    Transacao,
    Usuario,
)

PERMISSOES = {
    "titular": {
        "contas": ["ver"],
        "transacoes": ["ver", "transferir", "pagar_boleto"],
        "cartoes": ["ver", "bloquear", "desbloquear"],
        "investimentos": ["ver"],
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
    "investimentos": [
        ("id", "Código", "numero", False),
        ("nome", "Investimento", "texto", False),
        ("tipo", "Tipo", "texto", False),
        ("aplicado", "Valor aplicado", "dinheiro", False),
        ("valor", "Valor atual", "dinheiro", False),
        ("vencimento", "Vencimento", "data", False),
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


# (nome, tipo, aplicado, valor atual, dias até o vencimento), da conta da titular
INVESTIMENTOS = [
    ("CDB Banco Modelo", "Renda fixa", 500000, 534210, 540),
    ("Tesouro Selic", "Tesouro Direto", 300000, 318745, 900),
    ("Fundo Multimercado", "Fundo", 200000, 194380, None),
    ("Poupança", "Poupança", 80000, 83120, None),
]


def _criar_investimentos(sessao: Session) -> bool:
    """Separado para completar um banco criado antes de existirem investimentos."""
    if sessao.scalar(select(Campo).where(Campo.recurso == "investimentos").limit(1)):
        return False
    sessao.add_all(
        Campo(recurso="investimentos", nome=nome, rotulo=rotulo, tipo=tipo, sensivel=sensivel)
        for nome, rotulo, tipo, sensivel in CAMPOS["investimentos"]
    )
    titular = sessao.scalars(select(Perfil).where(Perfil.nome == "titular")).one()
    if not any(p.recurso == "investimentos" for p in titular.permissoes):
        titular.permissoes.append(Permissao(recurso="investimentos", acao="ver"))
    conta = sessao.scalars(select(Conta).where(Conta.numero == "000001-0")).one()
    sessao.add_all(
        Investimento(
            conta_id=conta.id, nome=nome, tipo=tipo, aplicado_centavos=aplicado,
            valor_centavos=valor,
            vencimento=date.today() + timedelta(days=dias) if dias else None,
        )
        for nome, tipo, aplicado, valor, dias in INVESTIMENTOS
    )
    sessao.commit()
    return True


# O fundo oscila; os valores (de 5 meses atrás até o atual) somam o resultado dele.
OSCILACAO = {"Fundo Multimercado": [2100, -1800, 900, -4200, 1650, -4270]}
PESOS = [15, 16, 17, 18, 17]  # % de cada mês; o atual fica com o que sobra


def _criar_rendimentos(sessao: Session) -> bool:
    """Divide nos últimos seis meses o que cada investimento já rendeu."""
    if sessao.scalar(select(Rendimento).limit(1)):
        return False
    for investimento in sessao.scalars(select(Investimento)).all():
        total = investimento.valor_centavos - investimento.aplicado_centavos
        valores = OSCILACAO.get(investimento.nome)
        if not valores:
            valores = [total * peso // 100 for peso in PESOS]
            valores.append(total - sum(valores))
        sessao.add_all(
            Rendimento(investimento=investimento, mes=_dia_do_mes(5 - i, 1), valor_centavos=valor)
            for i, valor in enumerate(valores)
        )
    sessao.commit()
    return True


# Gastos dos meses anteriores: (dia, tipo, descrição, categoria, valor). Cada mês tem um
# perfil diferente, para haver o que comparar. O índice é "quantos meses atrás".
def _mes(mercado, luz, saude, lazer, restaurante, pix):
    compra, boleto = TipoTransacao.COMPRA, TipoTransacao.BOLETO
    return [
        (5, TipoTransacao.DEPOSITO, "Salário", "Renda", 450000),
        (7, boleto, "Conta de luz", "Contas", -luz),
        (8, boleto, "Internet", "Contas", -11990),
        (9, compra, "Mercado Bom Preço", "Mercado", -mercado),
        (12, compra, "Farmácia Central", "Saúde", -saude),
        (15, compra, "Cinema Estrela", "Lazer", -lazer),
        (19, compra, "Restaurante Sabor", "Alimentação", -restaurante),
        (22, compra, "Mercado Bom Preço", "Mercado", -(mercado * 2 // 3)),
        (26, TipoTransacao.PIX, "Pix para Léo", "Transferência", -pix),
    ]


HISTORICO = {
    5: _mes(29840, 16210, 4550, 6400, 8900, 5000),
    4: _mes(31270, 17980, 5230, 38900, 16740, 8000),  # férias: muito lazer
    3: _mes(27410, 19320, 24800, 5600, 7350, 5000),  # gasto alto com saúde
    2: _mes(22930, 15870, 3990, 4800, 5120, 3000),  # mês econômico
    1: _mes(46850, 17340, 7120, 12990, 11480, 10000),  # compras de fim de ano
}
# Categorias que a titular paga no segundo cartão; o resto vai no primeiro.
NO_SEGUNDO_CARTAO = {"Lazer", "Alimentação"}


def _dia_do_mes(meses_atras: int, dia: int) -> date:
    hoje = date.today()
    ano, mes = divmod(hoje.year * 12 + hoje.month - 1 - meses_atras, 12)
    return date(ano, mes + 1, dia)


def _completar_historico(sessao: Session) -> bool:
    """Liga as compras a cartões e cria os meses anteriores, sem apagar nada."""
    filtro = (Campo.recurso == "transacoes") & (Campo.nome == "cartao")
    if sessao.scalar(select(Campo).where(filtro)):
        return False
    sessao.add(
        Campo(recurso="transacoes", nome="cartao", rotulo="Cartão", tipo="texto", sensivel=False)
    )

    for conta in sessao.scalars(select(Conta).order_by(Conta.id)).all():
        cartoes = list(
            sessao.scalars(select(Cartao).where(Cartao.conta_id == conta.id).order_by(Cartao.id))
        )
        titular = conta.numero == "000001-0"
        if titular and len(cartoes) == 1:
            cartoes.append(Cartao(conta_id=conta.id, final="9012"))
            sessao.add(cartoes[-1])

        def cartao_de(categoria: str, cartoes=cartoes):
            return cartoes[1 if len(cartoes) > 1 and categoria in NO_SEGUNDO_CARTAO else 0]

        atuais = list(sessao.scalars(select(Transacao).where(Transacao.conta_id == conta.id)))
        for t in atuais:
            if t.tipo == TipoTransacao.COMPRA:
                # A padaria da titular vai no segundo cartão para os dois terem uso recente.
                segundo = titular and "Padaria" in t.descricao
                t.cartao = cartoes[1] if segundo else cartao_de(t.categoria)

        if not titular:
            continue
        primeira = min((t.data for t in atuais), default=date.today())
        for meses_atras, lancamentos in HISTORICO.items():
            for dia, tipo, descricao, categoria, valor in lancamentos:
                data = _dia_do_mes(meses_atras, dia)
                if data >= primeira:
                    continue
                sessao.add(
                    Transacao(
                        conta_id=conta.id, tipo=tipo, descricao=descricao, categoria=categoria,
                        valor_centavos=valor, data=data,
                        cartao=cartao_de(categoria) if tipo == TipoTransacao.COMPRA else None,
                    )
                )
    sessao.commit()
    return True


def popular(sessao: Session) -> bool:
    """Insere o que faltar do cenário, sem alterar o que já existe."""
    if sessao.scalar(select(Perfil).limit(1)):
        # lista, e não `or`: os três precisam rodar
        return any(
            [
                _criar_investimentos(sessao),
                _completar_historico(sessao),
                _criar_rendimentos(sessao),
            ]
        )

    campos = {
        (recurso, nome): Campo(
            recurso=recurso, nome=nome, rotulo=rotulo, tipo=tipo, sensivel=sensivel
        )
        for recurso, lista in CAMPOS.items()
        if recurso != "investimentos"
        for nome, rotulo, tipo, sensivel in lista
    }
    sessao.add_all(campos.values())

    perfis = {
        nome: Perfil(
            nome=nome,
            permissoes=[
                Permissao(recurso=recurso, acao=acao)
                for recurso, acoes in recursos.items()
                if recurso != "investimentos"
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
    _criar_investimentos(sessao)
    _completar_historico(sessao)
    _criar_rendimentos(sessao)
    return True


if __name__ == "__main__":
    with SessionLocal() as sessao:
        print("Cenário atualizado." if popular(sessao) else "O banco já está completo; nada foi alterado.")
