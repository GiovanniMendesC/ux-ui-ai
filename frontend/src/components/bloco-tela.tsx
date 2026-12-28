import { router } from 'expo-router'
import { useState } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import type { Usuario } from '@/lib/api'
import { formatar } from '@/lib/dinheiro'
import type { Bloco } from '@/lib/telas'
import { BarrasCategoria } from './barras-categoria'
import { Botao } from './botao'
import { Cartao } from './cartao'
import { CartaoBanco } from './cartao-banco'
import { ExtratoPorMes } from './extrato-por-mes'
import { GraficoComposicao } from './grafico-composicao'
import { GraficoTempo } from './grafico-tempo'
import { ItemExtrato } from './item-extrato'
import { ItemInvestimento } from './item-investimento'
import { cores, espaco, raio } from './tema'
import { Texto } from './texto'

/** Catálogo do que uma tela gerada pode conter: a IA escolhe, o app desenha. */
export function BlocoTela({ bloco, usuario }: { bloco: Bloco; usuario?: Usuario }) {
  switch (bloco.tipo) {
    case 'abas':
      return <Abas abas={bloco.abas} usuario={usuario} />
    case 'resumo':
      return (
        <Cartao>
          <Texto variante="suave">{bloco.titulo}</Texto>
          <Texto variante="destaque">
            {bloco.formato === 'dinheiro' ? formatar(bloco.valor) : bloco.valor}
          </Texto>
        </Cartao>
      )
    case 'por_categoria':
      return (
        <Cartao>
          <Texto variante="titulo">{bloco.titulo}</Texto>
          {bloco.itens.length ? (
            <BarrasCategoria itens={bloco.itens} />
          ) : (
            <Texto variante="suave">Nenhum gasto no período.</Texto>
          )}
        </Cartao>
      )
    case 'colunas':
    case 'composicao':
      return (
        <Cartao>
          <Texto variante="titulo">{bloco.titulo}</Texto>
          {!bloco.itens.length ? (
            <Texto variante="suave">Nada para mostrar no período.</Texto>
          ) : bloco.tipo === 'colunas' ? (
            <GraficoTempo
              forma={bloco.forma}
              agrupar={bloco.agrupar}
              dados={bloco.dados}
              itens={bloco.itens}
            />
          ) : (
            <GraficoComposicao fonte={bloco.fonte} forma={bloco.forma} itens={bloco.itens} />
          )}
        </Cartao>
      )
    case 'lista':
      if (bloco.fonte === 'cartoes') {
        return (
          <View style={{ gap: espaco.m }}>
            <Texto variante="titulo">{bloco.titulo}</Texto>
            {bloco.itens.map((cartao) => (
              <CartaoBanco
                key={String(cartao.id)}
                final={String(cartao.final)}
                titular={usuario?.nome.split(' ')[0] ?? ''}
                bloqueado={Boolean(cartao.bloqueado)}
              />
            ))}
          </View>
        )
      }
      if (bloco.fonte === 'investimentos') {
        return (
          <Cartao>
            <Texto variante="titulo">{bloco.titulo}</Texto>
            {bloco.itens.map((item) => (
              <ItemInvestimento key={String(item.id)} item={item} />
            ))}
          </Cartao>
        )
      }
      if (bloco.grupos) {
        return <ExtratoPorMes titulo={bloco.titulo} grupos={bloco.grupos} />
      }
      return (
        <Cartao>
          <Texto variante="titulo">{bloco.titulo}</Texto>
          {bloco.itens.length ? (
            bloco.itens.map((item) => <ItemExtrato key={String(item.id)} item={item} />)
          ) : (
            <Texto variante="suave">Nenhum lançamento no período.</Texto>
          )}
        </Cartao>
      )
    case 'atalho':
      return <Botao titulo={bloco.titulo} onPress={() => router.push(`/${bloco.destino}`)} />
  }
}

type PropsAbas = { abas: Extract<Bloco, { tipo: 'abas' }>['abas']; usuario?: Usuario }

// Fica neste arquivo porque cada aba desenha outros blocos.
function Abas({ abas, usuario }: PropsAbas) {
  const [escolhida, setEscolhida] = useState(0)
  const atual = abas[escolhida] ?? abas[0]

  return (
    <View style={estilos.abas}>
      <View role="tablist" style={estilos.fila}>
        {abas.map((aba, i) => (
          <Pressable
            key={i}
            role="tab"
            aria-selected={aba === atual}
            onPress={() => setEscolhida(i)}
            style={[estilos.aba, aba === atual && estilos.abaAtiva]}
          >
            <Texto variante={aba === atual ? undefined : 'suave'} style={estilos.nome}>
              {aba.titulo}
            </Texto>
          </Pressable>
        ))}
      </View>
      {atual.blocos.map((bloco, i) => (
        <BlocoTela key={`${escolhida}-${i}`} bloco={bloco} usuario={usuario} />
      ))}
    </View>
  )
}

const estilos = StyleSheet.create({
  abas: { gap: espaco.m },
  fila: {
    flexDirection: 'row',
    gap: 4,
    padding: 4,
    borderRadius: raio,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.vidro,
  },
  aba: {
    flex: 1,
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 4,
    borderRadius: raio - 4,
  },
  abaAtiva: { backgroundColor: cores.primaria },
  nome: { textAlign: 'center', fontSize: 14 },
})
