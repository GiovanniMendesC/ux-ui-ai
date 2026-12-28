import { LinearGradient } from 'expo-linear-gradient'
import { useId } from 'react'
import { StyleSheet, View } from 'react-native'
import Svg, { Circle, Defs, RadialGradient, Stop } from 'react-native-svg'
import { cores } from './tema'

function Brilho({ cor }: { cor: string }) {
  // Um id por tela: na web as telas anteriores continuam na página, escondidas, e um id
  // repetido faria o brilho apontar para o gradiente de uma delas e sumir.
  const id = `brilho${useId().replace(/\W/g, '')}`
  return (
    <Svg width={380} height={380}>
      <Defs>
        <RadialGradient id={id} cx="50%" cy="50%" r="50%">
          <Stop offset="0" stopColor={cor} stopOpacity={0.32} />
          <Stop offset="1" stopColor={cor} stopOpacity={0} />
        </RadialGradient>
      </Defs>
      <Circle cx={190} cy={190} r={190} fill={`url(#${id})`} />
    </Svg>
  )
}

/** Gradiente com dois brilhos, para o vidro ter o que deixar transparecer. */
export function Fundo() {
  return (
    <View style={[StyleSheet.absoluteFill, estilos.recorte]} pointerEvents="none">
      <LinearGradient colors={[cores.fundoTopo, cores.fundo]} style={StyleSheet.absoluteFill} />
      <View style={estilos.alto}>
        <Brilho cor={cores.destaque} />
      </View>
      <View style={estilos.baixo}>
        <Brilho cor={cores.primaria} />
      </View>
    </View>
  )
}

const estilos = StyleSheet.create({
  recorte: { overflow: 'hidden' },
  alto: { position: 'absolute', top: -150, right: -150 },
  baixo: { position: 'absolute', bottom: -130, left: -170 },
})
