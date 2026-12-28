import re
from pathlib import Path

PACOTES = Path(__file__).resolve().parents[2] / "pacotes"


def test_biblioteca_nao_conhece_o_app():
    arquivos = list(PACOTES.glob("motor/motor_telas/**/*.py"))
    assert arquivos
    for arquivo in arquivos:
        texto = arquivo.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(from|import) app\b", texto, re.MULTILINE), arquivo.name
