import { StyleSheet, View } from 'react-native'
import Svg, { Circle, Path } from 'react-native-svg'
import { formatar } from './dinheiro'
import type { FormaPartes, Parte } from './tipos'
import { corNaPosicao } from './cores-grafico'
import { cores, espaco } from './tema'
import { Texto } from './texto'

/** Caminho de uma fatia; com `interno` maior que zero vira um pedaço de rosca. */
function fatia(inicio: number, fim: number, interno: number, RAIO: number) {
  const ponto = (fracao: number, raio: number) => {
    const angulo = fracao * 2 * Math.PI - Math.PI / 2 // começa no topo
    return `${RAIO + raio * Math.cos(angulo)} ${RAIO + raio * Math.sin(angulo)}`
  }
  const grande = fim - inicio > 0.5 ? 1 : 0
  const fora = `M${ponto(inicio, RAIO)} A${RAIO} ${RAIO} 0 ${grande} 1 ${ponto(fim, RAIO)}`
  return interno
    ? `${fora} L${ponto(fim, interno)} A${interno} ${interno} 0 ${grande} 0 ${ponto(inicio, interno)} Z`
    : `${fora} L${RAIO} ${RAIO} Z`
}

type Props = {
  /** Ordem fixa das chaves, para cada uma ter sempre a mesma cor. Sem ela, vale a ordem das próprias chaves. */
  ordem?: string[]
  forma?: FormaPartes
  itens: Parte[]
  raio?: number
  estreito?: boolean // meia largura: a legenda deixa só o nome e o percentual
}

/** Barra, pizza ou rosca, sempre com legenda que diz o nome, o valor e a fatia. */
export function GraficoComposicao({
  ordem,
  forma = 'barra',
  itens,
  raio: RAIO = 80,
  estreito,
}: Props) {
  const total = itens.reduce((soma, i) => soma + i.valor, 0) || 1
  const chaves =
    ordem ?? itens.map((i) => String(i.chave)).sort((a, b) => a.localeCompare(b, 'pt', { numeric: true }))
  const cor = (item: Parte) => corNaPosicao(chaves.indexOf(String(item.chave)))

  const interno = forma === 'rosca' ? RAIO * 0.6 : 0
  const fatias = itens.map((item, i) => {
    const antes = itens.slice(0, i).reduce((soma, p) => soma + p.valor, 0)
    return { item, inicio: antes / total, fim: (antes + item.valor) / total }
  })

  return (
    <View style={estilos.grafico}>
      {forma === 'barra' ? (
        <View style={estilos.barra} aria-hidden>
          {itens.map((item) => (
            <View key={item.chave} style={{ flex: item.valor, backgroundColor: cor(item) }} />
          ))}
        </View>
      ) : (
        <View style={estilos.disco} aria-hidden>
          <Svg width={RAIO * 2} height={RAIO * 2}>
            {itens.length === 1 ? (
              // Uma fatia só: o arco de 360° não desenha, então vai um círculo.
              <Circle
                cx={RAIO}
                cy={RAIO}
                r={(RAIO + interno) / 2}
                fill="none"
                stroke={cor(itens[0])}
                strokeWidth={RAIO - interno}
              />
            ) : (
              fatias.map(({ item, inicio, fim }) => (
                <Path
                  key={item.chave}
                  d={fatia(inicio, fim, interno, RAIO)}
                  fill={cor(item)}
                  stroke={cores.solida}
                  strokeWidth={2}
                />
              ))
            )}
          </Svg>
        </View>
      )}
      {itens.map((item) => (
        <View key={item.chave} style={estilos.linha}>
          <View style={[estilos.marca, { backgroundColor: cor(item) }]} />
          <Texto style={estilos.nome}>{item.rotulo}</Texto>
          <Texto variante="suave">{Math.round((item.valor / total) * 100)}%</Texto>
          {estreito ? null : <Texto>{formatar(item.valor)}</Texto>}
        </View>
      ))}
    </View>
  )
}

const estilos = StyleSheet.create({
  grafico: { gap: espaco.p },
  barra: { flexDirection: 'row', gap: 2, height: 16, borderRadius: 4, overflow: 'hidden' },
  disco: { alignItems: 'center', paddingVertical: espaco.p },
  linha: { flexDirection: 'row', alignItems: 'center', gap: espaco.p },
  marca: { width: 12, height: 12, borderRadius: 3 },
  nome: { flex: 1 },
})
