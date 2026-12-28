import { StyleSheet, View } from 'react-native'
import type { Item } from '@/lib/api'
import { formatar } from '@/lib/dinheiro'
import { Icone } from './icone'
import { cores, espaco } from './tema'
import { Texto } from './texto'

export function ItemInvestimento({ item, compacto }: { item: Item; compacto?: boolean }) {
  const rendimento = item.aplicado != null ? Number(item.valor) - Number(item.aplicado) : undefined
  const [ano, mes, dia] = String(item.vencimento ?? '').split('-')
  if (compacto) {
    return (
      <View style={estilos.curta}>
        <Texto variante="suave" numberOfLines={1} style={estilos.descricao}>
          {item.nome}
        </Texto>
        <Texto style={{ fontSize: 14 }}>{formatar(Number(item.valor))}</Texto>
      </View>
    )
  }
  return (
    <View style={estilos.linha}>
      <View style={estilos.icone}>
        <Icone nome="investimentos" cor={cores.clara} />
      </View>
      <View style={estilos.descricao}>
        <Texto>{item.nome}</Texto>
        <Texto variante="suave">
          {[item.tipo, item.vencimento ? `vence em ${dia}/${mes}/${ano}` : 'resgate livre']
            .filter(Boolean)
            .join(' · ')}
        </Texto>
      </View>
      <View style={estilos.valores}>
        <Texto>{formatar(Number(item.valor))}</Texto>
        {rendimento !== undefined ? (
          // O sinal acompanha a cor, para não depender só dela.
          <Texto variante="suave" style={{ color: rendimento < 0 ? cores.saida : cores.entrada }}>
            {rendimento > 0 ? '+ ' : ''}
            {formatar(rendimento)}
          </Texto>
        ) : null}
      </View>
    </View>
  )
}

const estilos = StyleSheet.create({
  linha: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: espaco.p },
  icone: {
    width: 44,
    height: 44,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: cores.vidro,
  },
  descricao: { flex: 1 },
  valores: { alignItems: 'flex-end' },
  curta: { flexDirection: 'row', gap: espaco.p, paddingVertical: 2 },
})
