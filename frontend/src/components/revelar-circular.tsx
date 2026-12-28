import type { ReactNode } from 'react'
import { StyleSheet, View } from 'react-native'
import Animated, { useAnimatedStyle, type SharedValue } from 'react-native-reanimated'

type Props = {
  progresso: SharedValue<number>
  /** Centro do círculo, em coordenadas da área coberta. */
  x: number
  y: number
  largura: number
  altura: number
  raioInicial: number
  semMovimento: boolean
  children: ReactNode
}

/**
 * Revela o conteúdo por um círculo que cresce a partir de (x, y). Só usa transformações:
 * o círculo aumenta e o conteúdo é reduzido na mesma proporção, ficando parado na tela.
 */
export function RevelarCircular({
  progresso, x, y, largura, altura, raioInicial, semMovimento, children,
}: Props) {
  // Raio que alcança o canto mais distante.
  const raio = Math.hypot(Math.max(x, largura - x), Math.max(y, altura - y))
  const minimo = raioInicial / raio
  const escala = (p: number) => {
    'worklet'
    return semMovimento ? 1 : minimo + (1 - minimo) * p
  }

  const circulo = useAnimatedStyle(() => ({
    opacity: semMovimento ? progresso.get() : Math.min(progresso.get() * 20, 1),
    transform: [{ scale: escala(progresso.get()) }],
  }))
  const conteudo = useAnimatedStyle(() => ({
    transform: [{ scale: 1 / escala(progresso.get()) }],
  }))

  return (
    <View style={[StyleSheet.absoluteFill, estilos.recorte]} pointerEvents="box-none">
      <Animated.View
        style={[
          estilos.recorte,
          {
            position: 'absolute',
            left: x - raio,
            top: y - raio,
            width: raio * 2,
            height: raio * 2,
            borderRadius: raio,
          },
          circulo,
        ]}
      >
        <Animated.View
          style={[
            {
              position: 'absolute',
              left: raio - x,
              top: raio - y,
              width: largura,
              height: altura,
              transformOrigin: `${x}px ${y}px`,
            },
            conteudo,
          ]}
        >
          {children}
        </Animated.View>
      </Animated.View>
    </View>
  )
}

const estilos = StyleSheet.create({ recorte: { overflow: 'hidden' } })
