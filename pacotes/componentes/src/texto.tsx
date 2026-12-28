import { StyleSheet, Text, type TextProps } from 'react-native'
import { cores } from './tema'

type Variante = 'normal' | 'titulo' | 'destaque' | 'suave' | 'erro'

export function Texto({ variante = 'normal', style, ...props }: TextProps & { variante?: Variante }) {
  return <Text {...props} style={[estilos.normal, estilos[variante], style]} />
}

const estilos = StyleSheet.create({
  normal: { color: cores.texto, fontSize: 16 },
  titulo: { fontSize: 18, fontWeight: '600' },
  destaque: { fontSize: 30, fontWeight: '700' },
  suave: { color: cores.suave, fontSize: 14 },
  erro: { color: cores.erro },
})
