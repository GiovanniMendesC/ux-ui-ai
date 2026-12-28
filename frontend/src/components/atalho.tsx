import { Pressable, StyleSheet, Text, View } from 'react-native'
import { Icone, type NomeIcone } from './icone'
import { cores, espaco, raio } from './tema'

type Props = { titulo: string; icone: NomeIcone; onPress: () => void }

export function Atalho({ titulo, icone, onPress }: Props) {
  return (
    <Pressable
      role="button"
      onPress={onPress}
      style={({ pressed }) => [estilos.atalho, pressed && estilos.apertado]}
    >
      <View style={estilos.circulo}>
        <Icone nome={icone} cor={cores.clara} />
      </View>
      <Text style={estilos.titulo}>{titulo}</Text>
    </Pressable>
  )
}

const estilos = StyleSheet.create({
  atalho: { flex: 1, alignItems: 'center', gap: espaco.p },
  apertado: { opacity: 0.6 },
  circulo: {
    width: 60,
    height: 60,
    borderRadius: raio,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: cores.vidro,
    borderWidth: 1,
    borderColor: cores.borda,
  },
  titulo: { color: cores.texto, fontSize: 13, textAlign: 'center' },
})
