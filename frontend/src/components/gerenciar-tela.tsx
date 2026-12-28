import { useState } from 'react'
import { StyleSheet, View } from 'react-native'
import { api } from '@/lib/api'
import type { TelaGerada } from '@/lib/telas'
import { Botao } from './botao'
import { BotaoIA } from './botao-ia'
import { Campo } from './campo'
import { Cartao } from './cartao'
import { espaco } from './tema'
import { Texto } from './texto'

type Props = {
  id: number
  usuarioId?: number
  aoEditar: (novaTela: number) => void
  aoExcluir: () => void
}

/** Editar (com a IA) ou excluir uma tela gerada. */
export function GerenciarTela({ id, usuarioId, aoEditar, aoExcluir }: Props) {
  const [modo, setModo] = useState<'editar' | 'excluir'>()
  const [pedido, setPedido] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState('')

  async function tentar(acao: () => Promise<void>) {
    if (enviando) return
    setErro('')
    setEnviando(true)
    try {
      await acao()
    } catch (e) {
      setErro((e as Error).message)
    }
    setEnviando(false)
  }

  const editar = () =>
    tentar(async () => {
      if (pedido.trim().length < 3) throw new Error('Escreva o que mudar.')
      const corpo = { pedido, editar: true, tela_aberta: { tela_id: id } }
      const nova = await api<TelaGerada>('/telas', usuarioId, corpo, 'POST')
      aoEditar(nova.id)
    })

  const excluir = () =>
    tentar(async () => {
      await api(`/telas/${id}`, usuarioId, undefined, 'DELETE')
      aoExcluir()
    })

  function mudar(novo?: 'editar' | 'excluir') {
    setErro('')
    setModo(novo)
  }

  return (
    <Cartao>
      {modo === 'editar' && (
        <>
          <Campo
            rotulo="O que mudar nesta tela?"
            value={pedido}
            onChangeText={setPedido}
            onSubmitEditing={editar}
            maxLength={300}
          />
          <BotaoIA
            titulo={enviando ? 'Alterando…' : 'Alterar tela'}
            onPress={editar}
            desativado={enviando}
          />
          <Botao titulo="Cancelar" secundario onPress={() => mudar()} />
        </>
      )}
      {modo === 'excluir' && (
        <>
          <Texto>Excluir esta tela?</Texto>
          <Botao titulo="Sim, excluir" onPress={excluir} desativado={enviando} />
          <Botao titulo="Cancelar" secundario onPress={() => mudar()} />
        </>
      )}
      {!modo && (
        <View style={estilos.linha}>
          <View style={estilos.metade}>
            <Botao titulo="Editar" secundario onPress={() => mudar('editar')} />
          </View>
          <View style={estilos.metade}>
            <Botao titulo="Excluir" secundario onPress={() => mudar('excluir')} />
          </View>
        </View>
      )}
      {erro ? (
        <Texto role="alert" variante="erro">
          {erro}
        </Texto>
      ) : null}
    </Cartao>
  )
}

const estilos = StyleSheet.create({
  linha: { flexDirection: 'row', gap: espaco.p },
  metade: { flex: 1 },
})
