import { router, type Href } from 'expo-router'
import { Pressable, StyleSheet, View } from 'react-native'
import { Cartao } from '@/components/cartao'
import { Icone, type NomeIcone } from '@/components/icone'
import { Tela } from '@/components/tela'
import { cores, espaco } from '@/components/tema'
import { Texto } from '@/components/texto'
import { useDados } from '@/lib/sessao'
import type { ResumoTela } from '@/lib/telas'

type Permissoes = Record<string, string[]>

// Telas feitas à mão. `exige`: recurso e ação que o perfil precisa ter.
const DO_BANCO: { titulo: string; icone: NomeIcone; rota: Href; exige?: [string, string] }[] = [
  { titulo: 'Início', icone: 'inicio', rota: '/' },
  { titulo: 'Extrato', icone: 'extrato', rota: '/extrato', exige: ['transacoes', 'ver'] },
  {
    titulo: 'Transferir (Pix)',
    icone: 'transferir',
    rota: '/transferir',
    exige: ['transacoes', 'transferir'],
  },
  {
    titulo: 'Pagar boleto',
    icone: 'boleto',
    rota: '/boleto',
    exige: ['transacoes', 'pagar_boleto'],
  },
  { titulo: 'Cartões', icone: 'cartao', rota: '/cartoes', exige: ['cartoes', 'ver'] },
  {
    titulo: 'Investimentos',
    icone: 'investimentos',
    rota: '/investimentos',
    exige: ['investimentos', 'ver'],
  },
]

function Linha({ titulo, icone, onPress }: { titulo: string; icone: NomeIcone; onPress: () => void }) {
  return (
    <Pressable
      role="button"
      onPress={onPress}
      style={({ pressed }) => [estilos.linha, pressed && estilos.apertado]}
    >
      <View style={estilos.icone}>
        <Icone nome={icone} cor={cores.clara} />
      </View>
      <Texto style={estilos.titulo}>{titulo}</Texto>
    </Pressable>
  )
}

export default function Mais() {
  const permissoes = useDados<Permissoes>('/permissoes')
  const telas = useDados<ResumoTela[]>('/telas')
  const erro = permissoes.erro || telas.erro

  return (
    <Tela>
      {erro ? (
        <Texto role="alert" variante="erro">
          {erro}
        </Texto>
      ) : null}
      {permissoes.dados && (
        <Cartao>
          <Texto variante="titulo">Do banco</Texto>
          {DO_BANCO.filter(
            ({ exige }) => !exige || permissoes.dados?.[exige[0]]?.includes(exige[1]),
          ).map((tela) => (
            <Linha
              key={tela.titulo}
              titulo={tela.titulo}
              icone={tela.icone}
              onPress={() => (tela.rota === '/' ? router.dismissTo('/') : router.push(tela.rota))}
            />
          ))}
        </Cartao>
      )}
      {telas.dados && (
        <Cartao>
          <Texto variante="titulo">Criadas com IA</Texto>
          {telas.dados.length ? (
            telas.dados.map((tela) => (
              <Linha
                key={tela.id}
                titulo={tela.titulo}
                icone="criar"
                onPress={() => router.push(`/tela/${tela.id}` as Href)}
              />
            ))
          ) : (
            <Texto variante="suave">Nenhuma ainda. Use o botão com o brilho para criar.</Texto>
          )}
        </Cartao>
      )}
    </Tela>
  )
}

const estilos = StyleSheet.create({
  linha: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    minHeight: 48,
    paddingVertical: espaco.p / 2,
  },
  apertado: { opacity: 0.6 },
  icone: {
    width: 44,
    height: 44,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: cores.vidro,
  },
  titulo: { flex: 1 },
})
