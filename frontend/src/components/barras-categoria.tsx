import { StyleSheet, View } from 'react-native'
import { formatar } from '@/lib/dinheiro'
import { Icone, iconeDaCategoria } from './icone'
import { cores, espaco } from './tema'
import { Texto } from './texto'

export function BarrasCategoria({ itens }: { itens: { categoria: string; valor: number }[] }) {
  const maior = Math.max(...itens.map((i) => i.valor), 1)
  return (
    <View style={estilos.lista}>
      {itens.map((item) => (
        <View key={item.categoria} style={estilos.linha}>
          <Icone nome={iconeDaCategoria(item.categoria)} cor={cores.clara} />
          <View style={estilos.corpo}>
            <View style={estilos.rotulos}>
              <Texto>{item.categoria}</Texto>
              <Texto style={{ color: cores.saida }}>{formatar(item.valor)}</Texto>
            </View>
            <View style={estilos.trilho}>
              <View style={[estilos.barra, { width: `${(item.valor / maior) * 100}%` }]} />
            </View>
          </View>
        </View>
      ))}
    </View>
  )
}

const estilos = StyleSheet.create({
  lista: { gap: 12 },
  linha: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  corpo: { flex: 1, gap: 4 },
  rotulos: { flexDirection: 'row', justifyContent: 'space-between', gap: espaco.p },
  trilho: { height: 8, borderRadius: 4, backgroundColor: cores.vidro },
  barra: { height: 8, borderRadius: 4, backgroundColor: cores.saida },
})
