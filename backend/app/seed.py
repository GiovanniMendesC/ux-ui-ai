"""Dados fictícios. Uso: python -m app.seed (depois de `alembic upgrade head`)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    Campo,
    Cliente,
    NivelAcesso,
    Perfil,
    Permissao,
    PermissaoCampo,
    Simcard,
    StatusSimcard,
    Usuario,
)

PERMISSOES = {
    "atendente": {"clientes": ["ver", "criar"], "simcards": ["ver"]},
    "gerente": {
        "clientes": ["ver", "criar"],
        "simcards": ["ver", "liberar"],
    },
}

# (nome, rótulo, tipo, sensível)
CAMPOS = {
    "clientes": [
        ("id", "Código", "numero", False),
        ("nome", "Nome", "texto", False),
        ("cpf", "CPF", "texto", True),
        ("telefone", "Telefone", "texto", True),
        ("cadastrado_por", "Cadastrado por", "texto", False),
    ],
    "simcards": [
        ("id", "Código", "numero", False),
        ("iccid", "Número do chip", "texto", True),
        ("status", "Situação", "opcao", False),
        ("cliente", "Cliente", "texto", False),
        ("liberado_por", "Liberado por", "texto", False),
    ],
}

# Só as exceções à regra padrão.
EXCECOES = {"gerente": [("clientes", "cpf"), ("clientes", "telefone"), ("simcards", "iccid")]}

NOMES = ["Ana Souza", "Bruno Lima", "Carla Dias", "Diego Rocha", "Elisa Melo", "Fábio Nunes"]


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
    atendente = Usuario(nome="Marina (atendente)", perfil=perfis["atendente"])
    gerente = Usuario(nome="Paulo (gerente)", perfil=perfis["gerente"])
    sessao.add_all([atendente, gerente])

    status = [StatusSimcard.LIBERADO, StatusSimcard.AGUARDANDO_LIBERACAO]
    for i, nome in enumerate(NOMES, start=1):
        # CPFs e telefones propositalmente inválidos: não pertencem a ninguém.
        cliente = Cliente(
            nome=nome,
            cpf=f"000.000.000-{i:02d}",
            telefone=f"(00) 90000-{i:04d}",
            cadastrado_por=atendente,
        )
        chip = Simcard(iccid=f"8900000000000000{i:04d}", status=status[i % 2])
        if chip.status == StatusSimcard.LIBERADO:
            chip.liberado_por = gerente
        cliente.simcards.append(chip)
        sessao.add(cliente)

    sessao.add_all(Simcard(iccid=f"8900000000000000{i:04d}") for i in range(7, 11))
    sessao.commit()
    return True


if __name__ == "__main__":
    with SessionLocal() as sessao:
        print("Cenário criado." if popular(sessao) else "O banco já tem dados; nada foi alterado.")
