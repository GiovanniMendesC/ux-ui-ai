import { StyleSheet, TextInput, View, type TextInputProps } from 'react-native'
import { cores, espaco, raio } from './tema'
import { Texto } from './texto'

export function Campo({ rotulo, ...props }: TextInputProps & { rotulo: string }) {
  return (
    <View style={estilos.grupo}>
      <Texto variante="suave">{rotulo}</Texto>
      <TextInput
        aria-label={rotulo}
        placeholderTextColor={cores.suave}
        {...props} style={estilos.entrada} />
    </View>
  )
}

const estilos = StyleSheet.create({
  grupo: { gap: 4 },
  entrada: {
    minHeight: 48,
    borderWidth: 1,
    borderColor: cores.borda,
    borderRadius: raio,
    paddingHorizontal: espaco.m,
    fontSize: 16,
    color: cores.texto,
    backgroundColor: cores.solida,
  },
})
