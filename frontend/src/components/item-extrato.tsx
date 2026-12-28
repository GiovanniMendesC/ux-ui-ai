import { StyleSheet, View } from 'react-native'
import type { Item } from '@/lib/api'
import { formatar } from '@/lib/dinheiro'
import { Icone, iconeDaCategoria } from './icone'
import { cores, espaco } from './tema'
import { Texto } from './texto'

export function ItemExtrato({ item, compacto }: { item: Item; compacto?: boolean }) {
  const valor = Number(item.valor)
  // Rendimento é do mês inteiro e não tem data.
  const [, mes, dia] = item.data ? String(item.data).split('-') : []
  const cor = valor < 0 ? cores.saida : cores.entrada
  const sinal = valor > 0 ? '+ ' : ''
  if (compacto) {
    return (
      <View style={estilos.curta}>
        <Texto variante="suave" numberOfLines={1} style={estilos.descricao}>
          {item.descricao}
        </Texto>
        <Texto style={{ color: cor, fontSize: 14 }}>
          {sinal}
          {formatar(valor)}
        </Texto>
      </View>
    )
  }
  return (
    <View style={estilos.linha}>
      <View style={estilos.icone}>
        <Icone nome={iconeDaCategoria(String(item.categoria))} cor={cores.clara} />
      </View>
      <View style={estilos.descricao}>
        <Texto>{item.descricao}</Texto>
        <Texto variante="suave">
          {dia ? `${dia}/${mes} · ` : ''}
          {item.categoria}
          {item.cartao ? ` · cartão ${item.cartao}` : ''}
        </Texto>
      </View>
      {/* O sinal acompanha a cor, para não depender só dela. */}
      <Texto style={{ color: cor }}>
        {sinal}
        {formatar(valor)}
      </Texto>
    </View>
  )
}

const estilos = StyleSheet.create({
  linha: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingVertical: espaco.p,
  },
  icone: {
    width: 44,
    height: 44,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: cores.vidro,
  },
  descricao: { flex: 1 },
  curta: { flexDirection: 'row', gap: espaco.p, paddingVertical: 2 },
})
