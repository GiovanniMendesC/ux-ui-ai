import { useState } from 'react'
import { api } from '@/lib/api'
import { formatar, paraCentavos } from '@/lib/dinheiro'
import { useSessao } from '@/lib/sessao'
import { Botao } from './botao'
import { Campo } from './campo'
import { Cartao } from './cartao'
import { Tela } from './tela'
import { Texto } from './texto'

type Props = { caminho: string; chave: string; rotulo: string; acao: string }

/** Formulário de saída de dinheiro. Sempre passa por uma tela de confirmação. */
export function Pagamento({ caminho, chave, rotulo, acao }: Props) {
  const { usuario } = useSessao()
  const [destino, setDestino] = useState('')
  const [valor, setValor] = useState('')
  const [confirmando, setConfirmando] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [mensagem, setMensagem] = useState<{ texto: string; erro?: boolean }>()
  const centavos = paraCentavos(valor)

  function revisar() {
    if (!destino.trim() || !centavos) {
      setMensagem({ texto: 'Preencha os dois campos. Exemplo de valor: 25,00', erro: true })
      return
    }
    setMensagem(undefined)
    setConfirmando(true)
  }

  async function confirmar() {
    setEnviando(true)
    try {
      const corpo = { [chave]: destino, valor_centavos: centavos }
      await api(caminho, usuario?.id, corpo, 'POST')
      setMensagem({ texto: `${acao} concluído.` })
      setDestino('')
      setValor('')
    } catch (e) {
      setMensagem({ texto: (e as Error).message, erro: true })
    }
    setEnviando(false)
    setConfirmando(false)
  }

  if (!usuario) return null

  return (
    <Tela>
      {confirmando ? (
        <Cartao>
          <Texto variante="titulo">Confirme os dados</Texto>
          <Texto>
            {rotulo}: {destino}
          </Texto>
          <Texto variante="destaque">{formatar(centavos!)}</Texto>
          <Botao titulo="Confirmar" onPress={confirmar} desativado={enviando} />
          <Botao
            titulo="Voltar"
            secundario
            onPress={() => setConfirmando(false)}
            desativado={enviando}
          />
        </Cartao>
      ) : (
        <Cartao>
          <Campo rotulo={rotulo} value={destino} onChangeText={setDestino} maxLength={60} />
          <Campo
            rotulo="Valor (R$)"
            value={valor}
            onChangeText={setValor}
            keyboardType="decimal-pad"
            placeholder="0,00"
          />
          <Botao titulo="Continuar" onPress={revisar} />
        </Cartao>
      )}
      {mensagem && (
        <Texto role="alert" variante={mensagem.erro ? 'erro' : 'titulo'}>
          {mensagem.texto}
        </Texto>
      )}
    </Tela>
  )
}
