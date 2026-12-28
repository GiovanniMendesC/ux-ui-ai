"""Roda sempre os mesmos pedidos na IA configurada, para comparar versões da biblioteca.

Uso (na pasta backend): python -m scripts.avaliar_pedidos resultado.json
Chama a IA de verdade (gasta cota). Não grava nada no banco.
"""

import json
import sys
import time

from pydantic import ValidationError

from app.api.telas import descrever
from app.database import SessionLocal
from app.declaracao import BANCO
from app.models import Usuario
from motor_telas.consulta import contexto_para_ia, limpar, montar
from motor_telas.ia.base import IAIndisponivel, PedidoNaoEntendido
from motor_telas.tela import TelaSpec
from app.services.ai.factory import get_ai_provider

# (pedido, rota da tela aberta)
PEDIDOS = [
    ("Quanto gastei com mercado este mês?", None),
    ("Meu saldo e o total investido lado a lado, em destaque", None),
    ("Faz uma versão melhor dessa tela", "/"),
    ("Coloca os meus cartões na tela inicial com meus investimentos também", "/"),
    ("Meus cartões pequenos, um do lado do outro", None),
    ("Extrato por mês com gastos, ganhos de investimento e gráficos", None),
    ("Uma tela compacta só com o essencial", "/"),
    ("Organiza em abas: resumo, gastos e investimentos", None),
    ("Deixa o saldo grande e verde, com atalho para Pix", None),
    ("Gráfico de pizza dos meus gastos ao lado do gráfico dos investimentos", None),
]


def rodar(destino: str) -> None:
    with SessionLocal() as sessao:
        usuario = sessao.get(Usuario, 1)  # a titular
        base = contexto_para_ia(BANCO, usuario)
        abertas = {rota: descrever(usuario, None, rota) for _, rota in PEDIDOS if rota}

    ia = get_ai_provider()
    resultados = []
    for pedido, rota in PEDIDOS:
        contexto = base | ({"tela_aberta": abertas[rota]} if rota else {})
        item = {"pedido": pedido}
        for tentativa in range(4):
            inicio = time.time()
            try:
                tela = TelaSpec.model_validate(ia.gerar_tela(pedido, contexto))
                item |= {"ok": True, "tela": tela.model_dump(exclude_defaults=True)}
                # Confere também se as consultas fazem sentido e o que sai delas.
                with SessionLocal() as sessao:
                    usuario = sessao.get(Usuario, 1)
                    blocos, motivos = limpar(BANCO, usuario, tela.blocos)
                    item |= {
                        "ok": bool(blocos),
                        "descartados": sorted(motivos),
                        "resultado": montar(BANCO, sessao, usuario, blocos),
                    }
            except (ValidationError, PedidoNaoEntendido) as erro:
                item |= {"ok": False, "erro": str(erro)[:300]}
            except IAIndisponivel as erro:
                item |= {"ok": False, "erro": str(erro)}
                time.sleep(10 * (tentativa + 1))  # a IA estava ocupada: tenta de novo
                continue
            item["segundos"] = round(time.time() - inicio, 1)
            break
        resultados.append(item)
        situacao = "ok " if item["ok"] else "ERRO"
        print(f"{situacao} {item.get('segundos', '-'):>5}  {pedido}")

    with open(destino, "w", encoding="utf-8") as arquivo:
        json.dump(resultados, arquivo, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rodar(sys.argv[1])
