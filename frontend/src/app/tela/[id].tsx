import { router, useLocalSearchParams, type Href } from 'expo-router'
import { useState } from 'react'
import { StyleSheet, View } from 'react-native'
import { BlocoTela } from '@/components/bloco-tela'
import { Botao } from '@/components/botao'
import { GerenciarTela } from '@/components/gerenciar-tela'
import { Cartao } from '@/components/cartao'
import { Tela } from '@/components/tela'
import { espaco } from '@/components/tema'
import { Texto } from '@/components/texto'
import { api } from '@/lib/api'
import { useDados, useSessao } from '@/lib/sessao'
import type { TelaGerada } from '@/lib/telas'

export default function TelaDoUsuario() {
  const { id } = useLocalSearchParams<{ id: string }>()
  const { usuario } = useSessao()
  const { dados, erro, recarregar } = useDados<TelaGerada>(`/telas/${id}`)
  const [erroVoto, setErroVoto] = useState('')

  async function avaliar(gostou: boolean) {
    setErroVoto('')
    try {
      await api(`/telas/${id}/avaliacao`, usuario?.id, { gostou }, 'POST')
      recarregar()
    } catch (e) {
      setErroVoto((e as Error).message)
    }
  }

  return (
    <Tela>
      {erro || erroVoto ? (
        <Texto role="alert" variante="erro">
          {erro || erroVoto}
        </Texto>
      ) : null}
      {dados && (
        <>
          <Texto variante="titulo">{dados.titulo}</Texto>
          {dados.provider === 'mock' && (
            <Texto variante="suave">Gerada por IA simulada (palavras-chave).</Texto>
          )}
          {dados.aviso ? (
            <Cartao>
              <Texto role="status">{dados.aviso}</Texto>
            </Cartao>
          ) : null}
          {dados.blocos.map((bloco, i) => (
            <BlocoTela key={i} bloco={bloco} usuario={usuario} />
          ))}
          <Cartao>
            <Texto variante="titulo">O que achou dessa tela?</Texto>
            <View style={estilos.votos}>
              {[true, false].map((gostou) => (
                <View key={String(gostou)} style={estilos.voto}>
                  <Botao
                    titulo={gostou ? '👍 Gostei' : '👎 Não gostei'}
                    secundario={dados.gostou !== gostou}
                    onPress={() => avaliar(gostou)}
                  />
                </View>
              ))}
            </View>
          </Cartao>
          {/* A key fecha o formulário ao passar para outra tela. */}
          <GerenciarTela
            key={dados.id}
            id={dados.id}
            usuarioId={usuario?.id}
            aoEditar={(nova) => router.replace(`/tela/${nova}` as Href)}
            aoExcluir={() => router.dismissTo('/mais')}
          />
        </>
      )}
    </Tela>
  )
}

const estilos = StyleSheet.create({
  votos: { flexDirection: 'row', gap: espaco.p },
  voto: { flex: 1 },
})
