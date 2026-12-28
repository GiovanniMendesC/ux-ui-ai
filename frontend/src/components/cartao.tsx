import type { ReactNode } from 'react'
import { StyleSheet } from 'react-native'
import { espaco } from './tema'
import { Vidro } from './vidro'

export function Cartao({ children }: { children: ReactNode }) {
  return <Vidro style={estilos.cartao}>{children}</Vidro>
}

const estilos = StyleSheet.create({
  cartao: { padding: espaco.m, gap: espaco.p },
})
