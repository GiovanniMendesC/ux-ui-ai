import { useEffect, useState } from 'react'
import { StyleSheet, View } from 'react-native'
import Animated, {
  cancelAnimation,
  Easing,
  ReduceMotion,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withTiming,
} from 'react-native-reanimated'
import Svg, { Circle, Defs, RadialGradient, Stop } from 'react-native-svg'

// x, y, raio e deriva são frações da tela. Tempos diferentes evitam que pisquem juntas.
const MANCHAS = [
  { cor: '#F27BF5', x: 0.05, y: 0.08, raio: 0.55, dx: 0.18, dy: 0.08, ms: 7000 },
  { cor: '#3B82F6', x: 1.0, y: 0.3, raio: 0.5, dx: -0.2, dy: 0.12, ms: 9500 },
  { cor: '#8B5CF6', x: 0.15, y: 0.55, raio: 0.6, dx: 0.22, dy: -0.1, ms: 11000 },
  { cor: '#22D3EE', x: 0.85, y: 0.78, raio: 0.45, dx: -0.15, dy: -0.14, ms: 8200 },
  { cor: '#C427FB', x: 0.2, y: 0.98, raio: 0.55, dx: 0.2, dy: -0.08, ms: 12500 },
]

type Props = (typeof MANCHAS)[number] & {
  indice: number
  largura: number
  altura: number
  parado: boolean
}

function Mancha({ cor, x, y, raio, dx, dy, ms, indice, largura, altura, parado }: Props) {
  const fase = useSharedValue(parado ? 0.5 : 0)
  const r = raio * largura
  const id = `lava${indice}`

  useEffect(() => {
    if (parado) return
    const suave = {
      duration: ms,
      easing: Easing.inOut(Easing.sin),
      reduceMotion: ReduceMotion.Never,
    }
    fase.set(withRepeat(withTiming(1, suave), -1, true, undefined, ReduceMotion.Never))
    return () => cancelAnimation(fase)
  }, [fase, ms, parado])

  // Deriva, cresce e acende ao mesmo tempo, como numa lâmpada de lava.
  const estilo = useAnimatedStyle(() => {
    const p = fase.get()
    return {
      opacity: 0.35 + 0.65 * p,
      transform: [
        { translateX: dx * largura * p },
        { translateY: dy * altura * p },
        { scale: 0.85 + 0.3 * p },
      ],
    }
  })

  return (
    <Animated.View
      style={[{ position: 'absolute', left: x * largura - r, top: y * altura - r }, estilo]}
    >
      <Svg width={r * 2} height={r * 2}>
        <Defs>
          <RadialGradient id={id} cx="50%" cy="50%" r="50%">
            <Stop offset="0" stopColor={cor} stopOpacity={0.6} />
            <Stop offset="0.5" stopColor={cor} stopOpacity={0.26} />
            <Stop offset="1" stopColor={cor} stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Circle cx={r} cy={r} r={r} fill={`url(#${id})`} />
      </Svg>
    </Animated.View>
  )
}

/** Manchas de cor que se movem e pulsam devagar em algumas regiões da tela. */
export function ManchasVivas({ parado }: { parado: boolean }) {
  const [area, setArea] = useState({ width: 0, height: 0 })

  return (
    <View
      style={[StyleSheet.absoluteFill, estilos.recorte]}
      pointerEvents="none"
      onLayout={(e) => setArea(e.nativeEvent.layout)}
    >
      {area.width > 0 &&
        MANCHAS.map((mancha, i) => (
          <Mancha
            key={mancha.cor}
            {...mancha}
            indice={i}
            largura={area.width}
            altura={area.height}
            parado={parado}
          />
        ))}
    </View>
  )
}

const estilos = StyleSheet.create({ recorte: { overflow: 'hidden' } })
