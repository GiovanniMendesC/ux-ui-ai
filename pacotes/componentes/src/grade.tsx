import type { ReactNode } from 'react'
import { StyleSheet, View } from 'react-native'
import { espaco } from './tema'
import type { Aparencia } from './tipos'

type Props<T> = { itens: T[]; desenhar: (item: T) => ReactNode }

/** Desenha os itens na ordem. Dois de meia largura seguidos ficam lado a lado. */
export function Grade<T extends { largura?: Aparencia['largura'] }>({ itens, desenhar }: Props<T>) {
  return (
    <View style={estilos.grade}>
      {itens.map((item, i) => (
        <View key={i} style={item.largura === 'metade' ? estilos.metade : estilos.inteira}>
          {desenhar(item)}
        </View>
      ))}
    </View>
  )
}

const estilos = StyleSheet.create({
  grade: { flexDirection: 'row', flexWrap: 'wrap', gap: espaco.m },
  inteira: { width: '100%' },
  // Sozinho na linha, o item de meia largura cresce e ocupa tudo.
  metade: { flexBasis: '40%', flexGrow: 1 },
})
