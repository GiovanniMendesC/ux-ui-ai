import pytest
from motor_telas.declaracao import App, PerfilDeclarado, sincronizar
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.declaracao import BANCO
from app.models import Campo, Perfil


def test_toda_coluna_foi_classificada():
    """Falhou: anote a coluna com `campo(...)` ou ponha em `ignorados` no recurso."""
    assert {r.nome: r.sem_classificacao() for r in BANCO.recursos} == {
        r.nome: [] for r in BANCO.recursos
    }


def test_sincronizar_de_novo_nao_muda_nada(engine):
    with Session(engine) as sessao:
        assert sincronizar(sessao, BANCO) is False


def test_o_que_sai_da_declaracao_sai_do_banco(engine):
    sem_cartoes = App(
        nome="teste",
        recursos=[r for r in BANCO.recursos if r.nome != "cartoes"],
        perfis={"titular": PerfilDeclarado(pode={"contas": ["ver"]})},
    )
    with Session(engine) as sessao:
        assert sincronizar(sessao, sem_cartoes) is True
        assert not list(sessao.scalars(select(Campo).where(Campo.recurso == "cartoes")))
        perfis = {p.nome: p for p in sessao.scalars(select(Perfil))}
        assert [(p.recurso, p.acao) for p in perfis["titular"].permissoes] == [("contas", "ver")]
        assert perfis["titular"].excecoes == []
        assert perfis["dependente"].permissoes == []  # continua existindo, sem acesso


@pytest.mark.parametrize(
    "perfil",
    [
        PerfilDeclarado(pode={"cofres": ["ver"]}),
        PerfilDeclarado(pode={"contas": ["apagar"]}),
        PerfilDeclarado(pode={}, excecoes={"contas.senha": "total"}),
    ],
)
def test_erro_de_digitacao_na_declaracao_e_recusado(perfil):
    with pytest.raises(ValueError):
        App(nome="teste", recursos=BANCO.recursos, perfis={"titular": perfil})
