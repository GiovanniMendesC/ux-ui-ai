import { Pressable, StyleSheet, Text } from 'react-native'
import { cores, espaco, raio } from './tema'

type Props = { titulo: string; onPress: () => void; secundario?: boolean; desativado?: boolean }

export function Botao({ titulo, onPress, secundario, desativado }: Props) {
  return (
    <Pressable
      role="button"
      onPress={onPress}
      disabled={desativado}
      style={({ pressed }) => [
        estilos.botao,
        secundario && estilos.secundario,
        (pressed || desativado) && estilos.apagado,
      ]}
    >
      <Text style={[estilos.texto, secundario && estilos.textoSecundario]}>{titulo}</Text>
    </Pressable>
  )
}

const estilos = StyleSheet.create({
  botao: {
    minHeight: 48,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: espaco.m,
    borderRadius: raio,
    borderWidth: 1,
    borderColor: cores.primaria,
    backgroundColor: cores.primaria,
  },
  secundario: { backgroundColor: cores.vidro, borderColor: cores.borda },
  apagado: { opacity: 0.6 },
  texto: { color: cores.texto, fontSize: 16, fontWeight: '600' },
  textoSecundario: { color: cores.clara },
})
