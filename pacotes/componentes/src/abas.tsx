import { Fragment, useState, type ReactNode } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import { cores, espaco, raio } from './tema'
import { Texto } from './texto'

type Props<T> = { abas: T[]; desenhar: (aba: T) => ReactNode }

export function Abas<T extends { titulo: string }>({ abas, desenhar }: Props<T>) {
  const [escolhida, setEscolhida] = useState(0)
  const atual = abas[escolhida] ?? abas[0]

  return (
    <View style={estilos.abas}>
      <View role="tablist" style={estilos.fila}>
        {abas.map((aba, i) => (
          <Pressable
            key={i}
            role="tab"
            aria-selected={aba === atual}
            onPress={() => setEscolhida(i)}
            style={[estilos.aba, aba === atual && estilos.abaAtiva]}
          >
            <Texto variante={aba === atual ? undefined : 'suave'} style={estilos.nome}>
              {aba.titulo}
            </Texto>
          </Pressable>
        ))}
      </View>
      <Fragment key={escolhida}>{desenhar(atual)}</Fragment>
    </View>
  )
}

const estilos = StyleSheet.create({
  abas: { gap: espaco.m },
  fila: {
    flexDirection: 'row',
    gap: 4,
    padding: 4,
    borderRadius: raio,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.vidro,
  },
  aba: {
    flex: 1,
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 4,
    borderRadius: raio - 4,
  },
  abaAtiva: { backgroundColor: cores.primaria },
  nome: { textAlign: 'center', fontSize: 14 },
})
