import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Cliente, NivelAcesso, Simcard, StatusSimcard, Usuario
from app.seed import popular
from app.services.permissoes import filtrar, pode


@pytest.fixture
def sessao():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        popular(s)
        yield s


def usuario(sessao, nome):
    return sessao.scalars(select(Usuario).where(Usuario.nome.startswith(nome))).one()


def test_seed_nao_duplica(sessao):
    assert popular(sessao) is False
    assert sessao.scalar(select(func.count(Cliente.id))) == 6
    assert sessao.scalar(select(func.count(Simcard.id))) == 10


def test_apenas_gerente_libera_chip(sessao):
    assert pode(usuario(sessao, "Paulo"), "simcards", "liberar")
    assert not pode(usuario(sessao, "Marina"), "simcards", "liberar")


def test_mascara_campos_conforme_perfil(sessao):
    dados = {"nome": "Ana", "cpf": "000.000.000-01"}
    assert filtrar(usuario(sessao, "Marina"), "clientes", dados) == {
        "nome": "Ana",
        "cpf": "************01",
    }
    assert filtrar(usuario(sessao, "Paulo"), "clientes", dados) == dados


def test_campo_fora_do_catalogo_ou_oculto_nao_sai(sessao):
    paulo = usuario(sessao, "Paulo")
    excecao = next(e for e in paulo.perfil.excecoes if e.campo.nome == "cpf")
    excecao.nivel = NivelAcesso.OCULTO
    dados = {"nome": "Ana", "cpf": "000.000.000-01", "campo_novo": "x"}
    assert filtrar(paulo, "clientes", dados) == {"nome": "Ana"}


def test_recurso_sem_permissao(sessao):
    with pytest.raises(PermissionError):
        filtrar(usuario(sessao, "Paulo"), "usuarios", {})


def test_liberado_por_so_em_chip_liberado(sessao):
    for chip in sessao.scalars(select(Simcard)):
        assert (chip.liberado_por is not None) == (chip.status == StatusSimcard.LIBERADO)
