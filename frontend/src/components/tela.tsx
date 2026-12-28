import type { ReactNode } from 'react'
import { ScrollView, StyleSheet, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { Fundo } from './fundo'
import { cores, espaco } from './tema'

/** `semCabecalho`: para telas sem o cabeçalho do navegador. */
export function Tela({ children, semCabecalho }: { children: ReactNode; semCabecalho?: boolean }) {
  const margens = useSafeAreaInsets()

  return (
    <View style={estilos.raiz}>
      <Fundo />
      <ScrollView keyboardShouldPersistTaps="handled">
        <View
          style={[
            estilos.conteudo,
            semCabecalho && { paddingTop: margens.top + espaco.m },
            // Espaço para a barra e o botão flutuante não cobrirem o fim do conteúdo.
            { paddingBottom: margens.bottom + 156 },
          ]}
        >
          {children}
        </View>
      </ScrollView>
    </View>
  )
}

const estilos = StyleSheet.create({
  raiz: { flex: 1, backgroundColor: cores.fundo },
  conteudo: {
    width: '100%',
    maxWidth: 480,
    alignSelf: 'center',
    padding: espaco.m,
    gap: espaco.m,
  },
})
