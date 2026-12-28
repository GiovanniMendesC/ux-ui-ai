import { useState } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import { formatar } from '@/lib/dinheiro'
import type { Aparencia, Grupo } from '@/lib/telas'
import { Cartao } from './cartao'
import { ItemExtrato } from './item-extrato'
import { cores, espaco } from './tema'
import { Texto } from './texto'

/** Um cartão por mês, com os totais à vista. Só o mais recente começa aberto. */
type Props = { titulo: string; grupos: Grupo[]; aparencia?: Aparencia; compacto?: boolean }

export function ExtratoPorMes({ titulo, grupos, aparencia, compacto }: Props) {
  const [abertos, setAbertos] = useState<Record<string, boolean>>({})

  return (
    <View style={estilos.lista}>
      <Texto variante="titulo">{titulo}</Texto>
      {grupos.length ? null : <Texto variante="suave">Nenhum lançamento no período.</Texto>}
      {grupos.map((grupo, i) => {
        const aberto = abertos[grupo.rotulo] ?? i === 0
        return (
          <Cartao key={grupo.rotulo} aparencia={aparencia}>
            <Pressable
              role="button"
              aria-expanded={aberto}
              onPress={() => setAbertos({ ...abertos, [grupo.rotulo]: !aberto })}
              style={estilos.cabecalho}
            >
              <View style={estilos.linha}>
                <Texto variante="titulo">{grupo.rotulo}</Texto>
                <Texto variante="suave">{aberto ? 'Ocultar' : 'Ver lançamentos'}</Texto>
              </View>
              <Total nome="Entradas" valor={grupo.entradas} cor={cores.entrada} />
              <Total nome="Saídas" valor={-grupo.saidas} cor={cores.saida} />
              {grupo.rendimento === null ? null : (
                <Total
                  nome="Rendimento dos investimentos"
                  valor={grupo.rendimento}
                  cor={grupo.rendimento < 0 ? cores.saida : cores.entrada}
                />
              )}
            </Pressable>
            {aberto
              ? grupo.itens.map((item) => (
                  <ItemExtrato key={String(item.id)} item={item} compacto={compacto} />
                ))
              : null}
          </Cartao>
        )
      })}
    </View>
  )
}

function Total({ nome, valor, cor }: { nome: string; valor: number; cor: string }) {
  return (
    <View style={estilos.linha}>
      <Texto variante="suave">{nome}</Texto>
      <Texto style={{ color: cor }}>
        {valor > 0 ? '+ ' : ''}
        {formatar(valor)}
      </Texto>
    </View>
  )
}

const estilos = StyleSheet.create({
  lista: { gap: espaco.m },
  cabecalho: { gap: 4 },
  linha: { flexDirection: 'row', justifyContent: 'space-between', gap: espaco.p },
})
