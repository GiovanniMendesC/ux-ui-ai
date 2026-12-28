import { LinearGradient } from 'expo-linear-gradient'
import { StyleSheet, Text, View } from 'react-native'
import { cores, espaco, raio } from 'componentes-telas'

type Props = {
  final: string
  titular: string
  bloqueado: boolean
  tamanho?: 'compacto' | 'normal' | 'grande'
}

/** Representação de um cartão físico. Só os 4 últimos dígitos existem no sistema. */
export function CartaoBanco({ final, titular, bloqueado, tamanho }: Props) {
  const compacto = tamanho === 'compacto' 
  return (
    <LinearGradient
      colors={bloqueado ? ['#4B4860', '#2C2A3B'] : ['#7C3AED', '#4C1D95', '#A21CAF']}
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={[
        estilos.cartao,
        compacto && estilos.compacto,
        tamanho === 'grande' && estilos.grande,
      ]}
      aria-label={`Cartão final ${final}, ${bloqueado ? 'bloqueado' : 'ativo'}`}
    >
      <View style={estilos.linha}>
        <Text style={estilos.marca}>Banco Modelo</Text>
        <Text style={estilos.situacao}>{bloqueado ? 'BLOQUEADO' : 'ATIVO'}</Text>
      </View>
      {compacto ? null : (
        <View style={estilos.chip}>
          <View style={estilos.trilha} />
          <View style={estilos.trilha} />
        </View>
      )}
      <Text style={estilos.numero}>
        {compacto ? '••••' : '•••• •••• ••••'} {final}
      </Text>
      <View style={estilos.linha}>
        <Text style={estilos.titular}>{titular.toUpperCase()}</Text>
        <Text style={estilos.titular}>DÉBITO</Text>
      </View>
    </LinearGradient>
  )
}

const estilos = StyleSheet.create({
  cartao: {
    width: '100%',
    maxWidth: 300,
    alignSelf: 'center',
    aspectRatio: 1.586, // proporção de um cartão real
    borderRadius: raio,
    padding: espaco.m,
    justifyContent: 'space-between',
    borderWidth: 1.5,
    borderColor: 'rgba(255, 255, 255, 0.3)',
  },
  compacto: { maxWidth: 200, padding: 12 },
  grande: { maxWidth: 380, padding: espaco.g },
  linha: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  marca: { color: cores.texto, fontSize: 15, fontWeight: '700' },
  situacao: { color: cores.texto, fontSize: 12, fontWeight: '600', letterSpacing: 1 },
  chip: {
    width: 44,
    height: 32,
    borderRadius: 6,
    backgroundColor: '#E8C872',
    justifyContent: 'space-evenly',
  },
  trilha: { height: 1, backgroundColor: 'rgba(0, 0, 0, 0.35)' },
  numero: { color: cores.texto, fontSize: 22, letterSpacing: 2 },
  titular: { color: cores.texto, fontSize: 13, letterSpacing: 1 },
})
