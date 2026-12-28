# Declaração do app (desenho aprovado)

Cada app descreve **o que existe nele**. A biblioteca usa essa descrição para saber o que a IA
pode montar, o que cada perfil vê e como buscar os dados.

**Andamento.** Implementados os passos 2a (declaração), 2b (consultas) e 2c (edição por partes, em
`motor_telas/edicao.py`, com as operações alterar, inserir, remover, mover e criar_abas). A biblioteca tem a
declaração (`motor_telas/declaracao.py`), o formato das telas (`tela.py`), o motor de consultas com
as permissões (`consulta.py`) e as instruções gerais da IA (`ia/instrucoes.py`). O banco está em
`backend/app/declaracao.py`.

Os exemplos abaixo são o desenho original. O que ficou diferente:
- O que o desenho chamava de `papel` virou opções do recurso: `essenciais`, `data`, `valor`,
  `agrupar_padrao`, `magnitude`, `filtro_ao_somar`.
- A consulta é plana (`agrupar`, `por`, `dividir`, `operacao`, `campo`), sem objetos aninhados, e
  `periodo` continua com três opções fixas.
- Ações são só o nome; os botões são `atalhos` do app.
- O motor devolve ao front os mesmos tipos de bloco de antes (resumo, lista, colunas...). A lista
  ainda usa componentes do banco para cada recurso.

Regra: o app importa a biblioteca; a biblioteca não conhece nenhum app.

## O banco declarado

```python
banco = App(
    nome="Banco Modelo",
    descricao="Aplicativo de banco, usado pelo próprio cliente.",  # vai para a IA
    recursos=[
        # nome, rótulo e campos saem do próprio modelo de dados (ver abaixo)
        Recurso(
            Transacao,
            buscar=lancamentos_do_usuario,  # só os registros de quem está logado
            calculados=[
                Calculado("sentido", "Entrada ou saída", "opcao", opcoes=["entrada", "saida"],
                          calcular=lambda t: "entrada" if t["valor"] > 0 else "saida", de="valor"),
            ],
            acoes=[
                Acao("transferir", "Transferir (Pix)", tela="/transferir"),
                Acao("pagar_boleto", "Pagar boleto", tela="/boleto"),
            ],
        ),
        Recurso(
            Cartao,
            buscar=cartoes_do_usuario,
            apresentacoes=["cartao_banco"],  # componente próprio do banco, no front
            acoes=[Acao("bloquear", "Bloquear"), Acao("desbloquear", "Desbloquear")],
        ),
        # Conta, Investimento e Rendimento seguem o mesmo formato
    ],
    perfis={
        "titular": Perfil(
            pode={"contas": ["ver"], "transacoes": ["ver", "transferir", "pagar_boleto"],
                  "cartoes": ["ver", "bloquear", "desbloquear"], "investimentos": ["ver"],
                  "rendimentos": ["ver"]},
            excecoes={"contas.numero": "total"},
        ),
        "dependente": Perfil(
            pode={"contas": ["ver"], "transacoes": ["ver", "transferir"],
                  "cartoes": ["ver", "bloquear"]},
        ),
    },
    telas_fixas={"/": tela_inicio, "/extrato": tela_extrato},  # para a IA entender "essa tela"
)
```

## Campos: anotados no modelo, sem repetição

A biblioteca lê nome e tipo do modelo de dados. O app só anota o que não dá para adivinhar:

```python
class Transacao(Base):
    data: Mapped[date] = campo("Data", sensivel=False)
    descricao: Mapped[str] = campo("Descrição", sensivel=False, papel="titulo")
    categoria: Mapped[str] = campo("Categoria", sensivel=False, opcoes=CATEGORIAS, papel="icone")
    valor_centavos: Mapped[int] = campo(
        "Valor", sensivel=False, nome="valor", tipo="dinheiro", papel="valor"
    )
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"))  # sem anotação: invisível
```

- **Campo sem anotação não existe para a biblioteca.** Esquecer esconde, não vaza.
- **Um teste falha** quando há coluna sem anotação e fora da lista de ignoradas, para a decisão
  não passar despercebida. Chaves estrangeiras são ignoradas sozinhas. Dizer se o campo é sensível é
  obrigatório.
- **App que lê de uma API** em vez do banco: a mesma ideia, a partir da descrição da API.
- **Campos criados em funcionamento** (pelo cliente, por exemplo): a declaração é montada a cada
  pedido. Tela salva que use um campo removido perde o bloco e mostra um aviso.

## O que a IA passa a montar

Em vez de um bloco para cada necessidade, ela escreve uma **consulta** e escolhe como **mostrar**:

```json
{
  "titulo": "Gastos por cartão",
  "fonte": "transacoes",
  "filtros": [{"campo": "sentido", "igual": "saida"}],
  "periodo": {"campo": "data", "ultimos_meses": 1},
  "agrupar": {"campo": "cartao"},
  "medida": {"operacao": "soma", "campo": "valor"},
  "mostrar": "rosca",
  "largura": "metade"
}
```

- `mostrar`: numero, lista, barras, colunas, linha, area, pizza, rosca, ou uma apresentação do app.
- O tipo do campo define o que dá para fazer: `dinheiro` e `numero` somam; `data` agrupa por mês
  e filtra período; `opcao` agrupa e filtra.
- O `papel` diz à lista o que é título, ícone e valor, sem a biblioteca saber o que é um extrato.
- Abas, meia largura, cor, tamanho e efeito continuam como estão.

## Os blocos de hoje cabem nisso?

| Hoje | Com a consulta |
|---|---|
| Saldo | fonte contas, medida "valor de saldo", mostrar numero |
| Total gasto no mês | transacoes, sentido = saida, soma de valor, numero |
| Gastos por categoria | transacoes, agrupar categoria, barras |
| Gasto por cartão | transacoes, agrupar cartao, pizza |
| Entradas e saídas por mês | transacoes, agrupar data (mês) e sentido, colunas |
| Extrato por mês | transacoes, lista, agrupar data (mês) |
| Extrato por mês **com rendimentos** | junta duas fontes: `"juntar": ["rendimentos"]` em listas |
| Atalho | ação declarada |

## Regras de segurança da biblioteca

1. A IA recebe nomes, rótulos, tipos, opções fixas e ações permitidas. Nunca os registros.
2. Campo oculto **ou mascarado** não pode ser usado para filtrar, agrupar ou somar. Senão, o
   resultado revelaria o valor escondido.
3. Campo calculado só existe para quem vê o campo de origem.
4. `buscar` é do app e já devolve só os registros do usuário; a biblioteca filtra os campos.

## Onde pode dar errado

- **Formato grande demais para o Gemini.** Os nomes dos campos vão como texto livre e são
  conferidos pelo servidor, sem listas fechadas no esquema.
- **A IA errar mais.** Montar consulta é mais difícil que escolher bloco. Comparar com os dez
  pedidos atuais antes de trocar.
- **Telas salvas.** O formato muda. As telas de teste não serão convertidas.

## Editar só o que foi pedido

Na edição, a IA devolve **operações** sobre a tela, e o servidor aplica. O resto não é tocado.

```json
{"operacoes": [
  {"acao": "alterar", "bloco": "b2", "campos": {"cor": "verde"}},
  {"acao": "inserir", "depois_de": "b2", "novo": {"fonte": "cartoes", "mostrar": "lista"}},
  {"acao": "remover", "bloco": "b4"}
]}
```

Cada bloco precisa de um identificador fixo. A versão anterior continua guardada, como hoje.
Entra junto com o novo formato (passo 2).

## Apps grandes (a testar)

| Problema | Saída proposta |
|---|---|
| Muitos campos: caro, lento e confuso para a IA | Duas etapas: escolher os recursos do pedido, depois enviar só os campos deles |
| Página com muito conteúdo: passa dos 10 blocos e pesa no contexto | Descrever só a parte aberta (aba ou seção) e editar por partes, devolvendo só o que mudou |
| Tela fixa muda e a descrição não | Desenhar a tela fixa a partir da própria descrição (testar no Início) |

Nada disso está comprovado. Medir no comparativo: linhas escritas para declarar cada app,
tamanho do contexto enviado, tempo e acerto conforme o número de campos cresce.

## Decisões tomadas (28/12/2026)

1. **Declaração em Python**: aceita funções como `buscar` e o editor acusa erro.
2. **Manter a combinação com rendimentos**, pela opção `juntar` em listas.
3. **Descartar as telas de teste** quando o formato mudar, guardando antes uma cópia do banco.

O app de consultas **não** foi esboçado aqui de propósito: desenhar a biblioteca olhando para ele
tiraria o valor do teste de generalidade.
