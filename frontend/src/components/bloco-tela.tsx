import { router } from 'expo-router'
import { View } from 'react-native'
import type { Usuario } from '@/lib/api'
import { formatar } from '@/lib/dinheiro'
import type { Bloco } from '@/lib/telas'
import { BarrasCategoria } from './barras-categoria'
import { Botao } from './botao'
import { Cartao } from './cartao'
import { CartaoBanco } from './cartao-banco'
import { ItemExtrato } from './item-extrato'
import { espaco } from './tema'
import { Texto } from './texto'

/** Catálogo do que uma tela gerada pode conter: a IA escolhe, o app desenha. */
export function BlocoTela({ bloco, usuario }: { bloco: Bloco; usuario?: Usuario }) {
  switch (bloco.tipo) {
    case 'resumo':
      return (
        <Cartao>
          <Texto variante="suave">{bloco.titulo}</Texto>
          <Texto variante="destaque">
            {bloco.formato === 'dinheiro' ? formatar(bloco.valor) : bloco.valor}
          </Texto>
        </Cartao>
      )
    case 'por_categoria':
      return (
        <Cartao>
          <Texto variante="titulo">{bloco.titulo}</Texto>
          {bloco.itens.length ? (
            <BarrasCategoria itens={bloco.itens} />
          ) : (
            <Texto variante="suave">Nenhum gasto no período.</Texto>
          )}
        </Cartao>
      )
    case 'lista':
      if (bloco.fonte === 'cartoes') {
        return (
          <View style={{ gap: espaco.m }}>
            <Texto variante="titulo">{bloco.titulo}</Texto>
            {bloco.itens.map((cartao) => (
              <CartaoBanco
                key={String(cartao.id)}
                final={String(cartao.final)}
                titular={usuario?.nome.split(' ')[0] ?? ''}
                bloqueado={Boolean(cartao.bloqueado)}
              />
            ))}
          </View>
        )
      }
      return (
        <Cartao>
          <Texto variante="titulo">{bloco.titulo}</Texto>
          {bloco.itens.length ? (
            bloco.itens.map((item) => <ItemExtrato key={String(item.id)} item={item} />)
          ) : (
            <Texto variante="suave">Nenhum lançamento no período.</Texto>
          )}
        </Cartao>
      )
    case 'atalho':
      return <Botao titulo={bloco.titulo} onPress={() => router.push(`/${bloco.destino}`)} />
  }
}
