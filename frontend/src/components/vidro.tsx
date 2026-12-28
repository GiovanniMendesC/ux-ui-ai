import { useId, useState, type ReactNode } from 'react'
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native'
import Svg, { Defs, LinearGradient, Rect, Stop } from 'react-native-svg'

type Props = {
  children?: ReactNode
  style?: StyleProp<ViewStyle>
  raio?: number
}

/**
 * Superfície de vidro: preenchimento translúcido e borda de 1,5 px com brilho que
 * varia ao longo do contorno, como no modelo "Dark Mode NFT app".
 */
export function Vidro({ children, style, raio = 24 }: Props) {
  const [tamanho, setTamanho] = useState({ width: 0, height: 0 })
  const id = useId().replace(/:/g, '')
  const { width, height } = tamanho

  return (
    <View style={[{ borderRadius: raio }, style]} onLayout={(e) => setTamanho(e.nativeEvent.layout)}>
      {width > 0 && (
        <Svg width={width} height={height} style={StyleSheet.absoluteFill} pointerEvents="none">
          <Defs>
            <LinearGradient id={`fundo${id}`} x1="0" y1="0" x2="1" y2="1">
              <Stop offset="0" stopColor="#FFFFFF" stopOpacity={0.1} />
              <Stop offset="1" stopColor="#8B5CF6" stopOpacity={0.06} />
            </LinearGradient>
            <LinearGradient id={`borda${id}`} x1="0" y1="0" x2="1" y2="1">
              <Stop offset="0" stopColor="#FFFFFF" stopOpacity={0.55} />
              <Stop offset="0.35" stopColor="#FFFFFF" stopOpacity={0.1} />
              <Stop offset="0.7" stopColor="#8B5CF6" stopOpacity={0.2} />
              <Stop offset="1" stopColor="#C084FC" stopOpacity={0.65} />
            </LinearGradient>
          </Defs>
          <Rect
            x={0.75}
            y={0.75}
            width={width - 1.5}
            height={height - 1.5}
            rx={raio}
            fill={`url(#fundo${id})`}
            stroke={`url(#borda${id})`}
            strokeWidth={1.5}
          />
        </Svg>
      )}
      {children}
    </View>
  )
}
