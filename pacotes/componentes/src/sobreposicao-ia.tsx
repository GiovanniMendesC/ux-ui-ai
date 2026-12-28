import { BlurView } from 'expo-blur'
import { LinearGradient } from 'expo-linear-gradient'
import type { ComponentRef, ReactNode, RefObject } from 'react'
import { StyleSheet, View } from 'react-native'
import Animated, {
  Extrapolation,
  interpolate,
  useAnimatedStyle,
  type SharedValue,
} from 'react-native-reanimated'
import { ManchasVivas } from './manchas-vivas'
import { cores } from './tema'

type Props = {
  progresso: SharedValue<number>
  alvo: RefObject<ComponentRef<typeof View> | null>
  semMovimento: boolean
  children: ReactNode
}

/** Vidro em tela cheia. A bola colorida cobre a tela e depois se desfaz no vidro. */
export function SobreposicaoIA({ progresso, alvo, semMovimento, children }: Props) {
  const bola = useAnimatedStyle(() => ({
    opacity: semMovimento
      ? 0
      : interpolate(progresso.get(), [0.6, 1], [1, 0], Extrapolation.CLAMP),
  }))
  const conteudo = useAnimatedStyle(() => ({
    opacity: semMovimento ? 1 : interpolate(progresso.get(), [0.65, 1], [0, 1], Extrapolation.CLAMP),
  }))

  return (
    <View style={StyleSheet.absoluteFill} aria-modal>
      <BlurView
        blurTarget={alvo}
        blurMethod="dimezisBlurViewSdk31Plus"
        intensity={40}
        tint="dark"
        style={StyleSheet.absoluteFill}
      />
      <View style={[StyleSheet.absoluteFill, estilos.veu]} />
      <ManchasVivas parado={semMovimento} />
      <Animated.View style={[StyleSheet.absoluteFill, conteudo]}>{children}</Animated.View>
      <Animated.View style={[StyleSheet.absoluteFill, bola]} pointerEvents="none">
        <LinearGradient
          colors={[cores.primaria, cores.destaque]}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          style={StyleSheet.absoluteFill}
        />
      </Animated.View>
    </View>
  )
}

// Véu leve o bastante para a tela de trás aparecer desfocada, com texto ainda legível.
const estilos = StyleSheet.create({ veu: { backgroundColor: 'rgba(72, 48, 120, 0.5)' } })
