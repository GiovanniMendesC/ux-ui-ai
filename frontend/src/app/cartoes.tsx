import { useState } from 'react'
import { View } from 'react-native'
import { Botao } from '@/components/botao'
import { CartaoBanco } from '@/components/cartao-banco'
import { Tela } from '@/components/tela'
import { espaco } from '@/components/tema'
import { Texto } from '@/components/texto'
import { api, type Listagem } from '@/lib/api'
import { useDados, useSessao } from '@/lib/sessao'

export default function Cartoes() {
  const { usuario } = useSessao()
  const { dados, erro, recarregar } = useDados<Listagem>('/cartoes')
  const [erroAcao, setErroAcao] = useState('')

  async function mudar(id: number, acao: 'bloquear' | 'desbloquear') {
    setErroAcao('')
    try {
      await api(`/cartoes/${id}/${acao}`, usuario?.id, undefined, 'POST')
    } catch (e) {
      setErroAcao((e as Error).message)
    }
    recarregar()
  }

  return (
    <Tela>
      {erro || erroAcao ? (
        <Texto role="alert" variante="erro">
          {erro || erroAcao}
        </Texto>
      ) : null}
      {dados?.itens.map((cartao) => {
        const acao = cartao.bloqueado ? 'desbloquear' : 'bloquear'
        return (
          <View key={String(cartao.id)} style={{ gap: espaco.m }}>
            <CartaoBanco
              final={String(cartao.final)}
              titular={usuario?.nome.split(' ')[0] ?? ''}
              bloqueado={Boolean(cartao.bloqueado)}
            />
            {dados.acoes.includes(acao) && (
              <Botao
                titulo={acao === 'bloquear' ? 'Bloquear cartão' : 'Desbloquear cartão'}
                onPress={() => mudar(Number(cartao.id), acao)}
              />
            )}
          </View>
        )
      })}
    </Tela>
  )
}
