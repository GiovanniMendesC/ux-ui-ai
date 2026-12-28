import { useState } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import Svg, { Circle, Path } from 'react-native-svg'
import { formatar } from './dinheiro'
import type { FormaTempo, Periodo, Serie } from './tipos'
import { corNaPosicao } from './cores-grafico'
import { cores, espaco } from './tema'
import { Texto } from './texto'

const FOLGA = 6 // espaço para o ponto da maior semana não ser cortado

type Props = {
  forma: FormaTempo
  agrupar: 'semana' | 'mes'
  /** Com séries, cada período vira colunas lado a lado, na mesma escala. */
  series?: Serie[]
  cor?: string
  /** Ordem fixa das partes nas colunas empilhadas. Sem ela, a alfabética. */
  ordem?: string[]
  itens: Periodo[]
  altura?: number
}

const valorDe = (item: Periodo, chave: string) =>
  item.partes.find((p) => p.chave === chave)?.valor ?? 0

/** Valor por semana ou mês: colunas, linha, área ou colunas empilhadas por categoria.
 *  Com `series`, são sempre colunas lado a lado, seja qual for a forma pedida. */
export function GraficoTempo({
  forma: pedida,
  agrupar,
  series,
  cor = cores.saida,
  ordem,
  itens,
  altura: ALTURA = 120,
}: Props) {
  const lados = Boolean(series)
  const forma = series ? undefined : pedida
  const maior = Math.max(
    ...itens.flatMap((i) => (lados ? i.partes.map((p) => p.valor) : [i.valor])),
    1,
  )
  // Um mês de prejuízo fica sem coluna; o valor negativo aparece no texto.
  const alturaDe = (valor: number) => (Math.max(valor, 0) / maior) * ALTURA
  const [escolhida, setEscolhida] = useState<number>()
  const [largura, setLargura] = useState(0)
  // Sem escolha, destaca a maior; tocar em outra semana mostra o valor dela.
  // Nas séries lado a lado o destaque é o período mais recente.
  const indice =
    escolhida ?? (lados ? itens.length - 1 : Math.max(0, itens.findIndex((i) => i.valor === maior)))
  const atual = itens[indice] ?? itens[0]
  const nome = (rotulo: string) => (agrupar === 'mes' ? `Mês de ${rotulo}` : `Semana de ${rotulo}`)
  const descricao = (item: Periodo) =>
    lados
      ? series!.map((l) => `${l.chave.toLowerCase()} ${formatar(valorDe(item, l.chave))}`).join(', ')
      : formatar(item.valor)

  const emLinha = forma === 'linha' || forma === 'area'
  const x = (i: number) => (largura / itens.length) * (i + 0.5)
  const y = (valor: number) => FOLGA + (1 - Math.max(valor, 0) / maior) * (ALTURA - FOLGA)
  const traco = itens.map((item, i) => `${i ? 'L' : 'M'}${x(i)} ${y(item.valor)}`).join(' ')

  // Sempre na mesma ordem, para a mesma categoria ficar no mesmo lugar em toda coluna.
  const categorias = [...new Set(itens.flatMap((i) => i.partes.map((p) => p.chave)))].sort(
    (a, b) => (ordem ? ordem.indexOf(a) - ordem.indexOf(b) : a.localeCompare(b, 'pt')),
  )
  const corDaParte = (chave: string) => corNaPosicao((ordem ?? categorias).indexOf(chave))

  return (
    <View style={estilos.grafico}>
      <Texto variante="suave" aria-live="polite">
        {nome(atual.rotulo)}
        {lados ? null : (
          <>
            : <Texto>{formatar(atual.valor)}</Texto>
          </>
        )}
      </Texto>

      <View onLayout={(e) => setLargura(e.nativeEvent.layout.width)}>
        {emLinha && largura > 0 ? (
          <Svg width={largura} height={ALTURA} style={estilos.desenho}>
            {forma === 'area' && (
              <Path
                d={`${traco} L${x(itens.length - 1)} ${ALTURA} L${x(0)} ${ALTURA} Z`}
                fill={cor}
                fillOpacity={0.25}
              />
            )}
            <Path d={traco} fill="none" stroke={cor} strokeWidth={2} />
            {itens.map((item, i) => (
              <Circle
                key={item.rotulo}
                cx={x(i)}
                cy={y(item.valor)}
                r={i === indice ? 5 : 4}
                fill={i === indice ? cores.texto : cor}
                stroke={cores.solida}
                strokeWidth={2}
              />
            ))}
          </Svg>
        ) : null}

        {/* As áreas de toque ficam por cima do desenho e levam o rótulo da semana. */}
        <View style={estilos.colunas}>
          {itens.map((item, i) => (
            <Pressable
              key={item.rotulo}
              role="button"
              aria-label={`${nome(item.rotulo)}: ${descricao(item)}`}
              onPress={() => setEscolhida(i)}
              onHoverIn={() => setEscolhida(i)}
              style={estilos.alvo}
            >
              <View style={[estilos.trilho, { height: ALTURA }, lados && estilos.lados]}>
                {series?.map((lado) => (
                    <View
                      key={lado.chave}
                      style={[
                        estilos.coluna,
                        estilos.meia,
                        {
                          height: alturaDe(valorDe(item, lado.chave)),
                          backgroundColor: lado.cor,
                          opacity: i === indice ? 1 : 0.55,
                        },
                      ]}
                    />
                  ))}
                {forma === 'colunas' && (
                  <View
                    style={[
                      estilos.coluna,
                      {
                        height: alturaDe(item.valor),
                        backgroundColor: cor,
                        opacity: i === indice ? 1 : 0.55,
                      },
                    ]}
                  />
                )}
                {forma === 'empilhadas' && (
                  <View
                    style={[
                      estilos.coluna,
                      estilos.pilha,
                      { height: alturaDe(item.valor), opacity: i === indice ? 1 : 0.7 },
                    ]}
                  >
                    {categorias.map((categoria) => {
                      const parte = item.partes.find((p) => p.chave === categoria)
                      return parte ? (
                        <View
                          key={categoria}
                          style={{ flex: parte.valor, backgroundColor: corDaParte(categoria) }}
                        />
                      ) : null
                    })}
                  </View>
                )}
              </View>
              <Texto variante="suave" style={estilos.rotulo}>
                {item.rotulo}
              </Texto>
            </Pressable>
          ))}
        </View>
      </View>

      {series?.map((lado) => (
          <View key={lado.chave} style={estilos.linha}>
            <View style={[estilos.marca, { backgroundColor: lado.cor }]} />
            <Texto style={estilos.nome}>{lado.chave}</Texto>
            <Texto>{formatar(valorDe(atual, lado.chave))}</Texto>
          </View>
        ))}

      {forma === 'empilhadas' &&
        categorias.map((categoria) => (
          <View key={categoria} style={estilos.linha}>
            <View style={[estilos.marca, { backgroundColor: corDaParte(categoria) }]} />
            <Texto style={estilos.nome}>{categoria}</Texto>
            {/* Valor da categoria na semana escolhida. */}
            <Texto>{formatar(atual.partes.find((p) => p.chave === categoria)?.valor ?? 0)}</Texto>
          </View>
        ))}
    </View>
  )
}

const estilos = StyleSheet.create({
  grafico: { gap: espaco.p },
  desenho: { position: 'absolute', top: 0, left: 0 },
  colunas: { flexDirection: 'row', gap: 2 },
  alvo: { flex: 1, alignItems: 'center', gap: 4 },
  trilho: {
    alignSelf: 'stretch',
    alignItems: 'center',
    justifyContent: 'flex-end',
    borderBottomWidth: 1,
    borderColor: cores.borda,
  },
  lados: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'center', gap: 2 },
  meia: { width: '40%', maxWidth: 14 },
  coluna: { width: '60%', maxWidth: 28, borderTopLeftRadius: 4, borderTopRightRadius: 4 },
  pilha: { overflow: 'hidden', gap: 2, flexDirection: 'column-reverse' },
  rotulo: { fontSize: 12 },
  linha: { flexDirection: 'row', alignItems: 'center', gap: espaco.p },
  marca: { width: 12, height: 12, borderRadius: 3 },
  nome: { flex: 1 },
})
