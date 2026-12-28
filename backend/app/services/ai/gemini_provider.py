"""O Gemini configurado para o banco."""

from motor_telas.ia.gemini import GeminiProvider as GeminiGenerico
from motor_telas.ia.instrucoes import instrucoes
from motor_telas.tela import APARENCIA, TelaSpec

from app.config import settings
from app.declaracao import BANCO

# Só o que é próprio do banco; o resto das instruções vem da biblioteca.
DO_BANCO = """\
Neste app:
- Saldo é numero sobre "contas". Total investido é numero sobre "investimentos".
- Gastos por categoria ou por cartão: agrupe "transacoes" por "categoria" ou "cartao". Somando
  lançamentos sem filtrar "sentido", o sistema considera só as saídas.
- Ganhos e gastos lado a lado: colunas sobre "transacoes" com "dividir": "sentido".
- "Ganhos de investimento" e "rendimento" são o recurso "rendimentos". Num extrato por mês que
  os peça, use "juntar" na lista, sem aviso. Exemplo completo para "extrato por mês com gastos,
  ganhos de investimento e gráficos":
{"titulo": "Extrato por mês", "blocos": [
 {"tipo": "consulta", "titulo": "Extrato", "mostrar": "lista", "fonte": "transacoes",
  "agrupar": "data", "por": "mes", "juntar": ["rendimentos"]},
 {"tipo": "consulta", "titulo": "Entradas e saídas", "mostrar": "colunas",
  "fonte": "transacoes", "agrupar": "data", "por": "mes", "dividir": "sentido"},
 {"tipo": "consulta", "titulo": "Rendimento dos investimentos", "mostrar": "colunas",
  "fonte": "rendimentos", "agrupar": "mes", "por": "mes"}]}
"""


class GeminiProvider(GeminiGenerico):
    instrucoes = instrucoes(BANCO, DO_BANCO)
    formato = TelaSpec
    por_ultimo = APARENCIA

    def __init__(self) -> None:
        super().__init__(settings.gemini_api_key, settings.gemini_model)
