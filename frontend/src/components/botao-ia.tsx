import { LinearGradient } from 'expo-linear-gradient'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import { Icone } from './icone'
import { cores, espaco, raio } from './tema'

type Props = { titulo: string; onPress: () => void; desativado?: boolean }

/** Botão das ações com IA: borda em gradiente e sparkle. */
export function BotaoIA({ titulo, onPress, desativado }: Props) {
  return (
    <Pressable
      role="button"
      onPress={onPress}
      disabled={desativado}
      style={({ pressed }) => [pressed && estilos.apertado, desativado && estilos.desativado]}
    >
      <LinearGradient
        colors={['#F27BF5', '#8B5CF6', '#22D3EE']}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={estilos.borda}
      >
        <View style={estilos.miolo}>
          <Icone nome="criar" cor={cores.clara} />
          <Text style={estilos.texto}>{titulo}</Text>
        </View>
      </LinearGradient>
    </Pressable>
  )
}

const estilos = StyleSheet.create({
  apertado: { transform: [{ scale: 0.97 }] },
  desativado: { opacity: 0.6 },
  borda: { borderRadius: raio, padding: 2 },
  miolo: {
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: espaco.p,
    borderRadius: raio - 2,
    backgroundColor: cores.solida,
  },
  texto: { color: cores.texto, fontSize: 16, fontWeight: '600' },
})
