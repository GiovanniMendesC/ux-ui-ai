"""O que existe no Banco Modelo e quem pode o quê."""

from motor_telas.declaracao import App, Calculado, PerfilDeclarado, Recurso
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.banco import (
    conta_do_usuario,
    dados_cartao,
    dados_conta,
    dados_investimento,
    dados_transacao,
)
from app.models import Cartao, Conta, Investimento, Rendimento, Transacao, Usuario

# ---- como buscar: sempre só os registros da conta de quem está logado ----


def contas(sessao: Session, usuario: Usuario) -> list[dict]:
    return [dados_conta(conta_do_usuario(sessao, usuario))]


def lancamentos(sessao: Session, usuario: Usuario) -> list[dict]:
    conta = conta_do_usuario(sessao, usuario)
    consulta = (
        select(Transacao)
        .where(Transacao.conta_id == conta.id)
        .order_by(Transacao.data.desc(), Transacao.id.desc())
    )
    return [dados_transacao(t) for t in sessao.scalars(consulta)]


def cartoes(sessao: Session, usuario: Usuario) -> list[dict]:
    conta = conta_do_usuario(sessao, usuario)
    consulta = select(Cartao).where(Cartao.conta_id == conta.id).order_by(Cartao.id)
    return [dados_cartao(c) for c in sessao.scalars(consulta)]


def investimentos(sessao: Session, usuario: Usuario) -> list[dict]:
    conta = conta_do_usuario(sessao, usuario)
    consulta = (
        select(Investimento)
        .where(Investimento.conta_id == conta.id)
        .order_by(Investimento.valor_centavos.desc())
    )
    return [dados_investimento(i) for i in sessao.scalars(consulta)]


def rendimentos(sessao: Session, usuario: Usuario) -> list[dict]:
    conta = conta_do_usuario(sessao, usuario)
    consulta = (
        select(Rendimento)
        .join(Rendimento.investimento)
        .where(Investimento.conta_id == conta.id)
        .order_by(Rendimento.mes.desc(), Rendimento.valor_centavos.desc())
    )
    return [
        {
            "id": r.id,
            "mes": r.mes.isoformat(),
            "valor": r.valor_centavos,
            "investimento": r.investimento.nome,
        }
        for r in sessao.scalars(consulta)
    ]


def rendimento_no_extrato(r: dict) -> dict:
    """Rendimento é do mês inteiro, por isso vai sem data."""
    return {
        "id": f"rendimento-{r['id']}",
        "descricao": f"Rendimento {r['investimento']}",
        "categoria": "Investimentos",
        "valor": r["valor"],
    }


BANCO = App(
    nome="Banco Modelo",
    descricao="Aplicativo de banco, usado pelo próprio cliente.",
    recursos=[
        Recurso(
            Conta,
            buscar=contas,
            descricao="A conta do cliente. O saldo disponível é a soma de 'saldo'.",
            essenciais=["saldo"],
            valor="saldo",
        ),
        Recurso(
            Transacao,
            buscar=lancamentos,
            descricao=(
                "Lançamentos do extrato nos últimos seis meses, do mais novo ao mais antigo. "
                "Valor negativo é saída. 'cartao' são os 4 últimos dígitos do cartão da compra."
            ),
            essenciais=["data", "descricao", "categoria", "valor"],
            data="data",
            valor="valor",
            agrupar_padrao="categoria",
            dividir_padrao="categoria",
            magnitude=True,
            filtro_ao_somar={"sentido": "Saídas"},
            calculados=[
                Calculado(
                    "cartao", "Cartão", "texto",
                    exige=("cartoes.final",), rotulo_do_valor="Cartão final {}",
                ),
                Calculado(
                    "sentido", "Entrada ou saída", "opcao",
                    de="valor",
                    calcular=lambda t: "Entradas" if t["valor"] > 0 else "Saídas",
                    opcoes=("Entradas", "Saídas"),
                    tons=(("Entradas", "positivo"), ("Saídas", "negativo")),
                ),
            ],
            acoes=["transferir", "pagar_boleto"],
        ),
        Recurso(
            Cartao,
            buscar=cartoes,
            descricao="Os cartões do cliente, desenhados como cartões quando listados.",
            essenciais=["final", "bloqueado"],
            acoes=["bloquear", "desbloquear"],
        ),
        Recurso(
            Investimento,
            buscar=investimentos,
            descricao="Onde o dinheiro está aplicado. 'valor' é quanto vale hoje.",
            essenciais=["nome", "valor"],
            valor="valor",
            agrupar_padrao="nome",
        ),
        Recurso(
            Rendimento,
            buscar=rendimentos,
            descricao="Quanto cada investimento rendeu (ou perdeu) em cada mês.",
            essenciais=["mes", "valor"],
            data="mes",
            mensal=True,
            valor="valor",
            agrupar_padrao="investimento",
            tom="positivo",
            como_item=rendimento_no_extrato,
            calculados=[
                Calculado(
                    "investimento", "Investimento", "texto",
                    exige=("investimentos.nome", "investimentos.valor"),
                )
            ],
        ),
    ],
    atalhos={
        "extrato": ("transacoes", "ver"),
        "transferir": ("transacoes", "transferir"),
        "boleto": ("transacoes", "pagar_boleto"),
        "cartoes": ("cartoes", "ver"),
        "investimentos": ("investimentos", "ver"),
    },
    perfis={
        "titular": PerfilDeclarado(
            pode={
                "contas": ["ver"],
                "transacoes": ["ver", "transferir", "pagar_boleto"],
                "cartoes": ["ver", "bloquear", "desbloquear"],
                "investimentos": ["ver"],
                "rendimentos": ["ver"],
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
