import { router, usePathname, type Href } from 'expo-router'
import { useEffect, useState } from 'react'
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { api, type Usuario } from '@/lib/api'
import { telaAberta, type ResumoTela, type TelaGerada } from '@/lib/telas'
import { Botao } from './botao'
import { BotaoIA } from './botao-ia'
import { Campo } from './campo'
import { Icone } from './icone'
import { espaco } from './tema'
import { Texto } from './texto'

const EXEMPLOS = [
  'Quanto gastei com mercado este mês?',
  'Quero ver meus gastos do mês',
  'Meu saldo e um atalho para Pix',
  'Compare meus gastos mês a mês',
  'Quanto gastei em cada cartão?',
]

/** Conteúdo da sobreposição: pedir uma tela nova ou abrir uma salva. */
export function PainelIA({ usuario, fechar }: { usuario: Usuario; fechar: () => void }) {
  const margens = useSafeAreaInsets()
  const [salvas, setSalvas] = useState<ResumoTela[]>([])
  const [pedido, setPedido] = useState('')
  const [gerando, setGerando] = useState(false)
  const [erro, setErro] = useState('')
  const caminho = usePathname()

  useEffect(() => {
    api<ResumoTela[]>('/telas', usuario.id)
      .then(setSalvas)
      .catch((e: Error) => setErro(e.message))
  }, [usuario.id])

  function abrir(id: number) {
    fechar()
    router.push(`/tela/${id}` as Href)
  }

  async function gerar() {
    if (gerando) return
    if (pedido.trim().length < 3) {
      setErro('Escreva o que você quer ver.')
      return
    }
    setErro('')
    setGerando(true)
    try {
      const tela = await api<TelaGerada>(
        '/telas',
        usuario.id,
        { pedido, tela_aberta: telaAberta(caminho) },
        'POST',
      )
      abrir(tela.id)
    } catch (e) {
      setErro((e as Error).message)
      setGerando(false)
    }
  }

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'web' ? undefined : 'padding'}
      style={[
        estilos.area,
        { paddingTop: margens.top + espaco.m, paddingBottom: margens.bottom + espaco.m },
      ]}
    >
      <View style={estilos.coluna}>
        <View style={estilos.topo}>
          <Texto variante="titulo">Criar com IA</Texto>
          <Pressable role="button" aria-label="Fechar" onPress={fechar} style={estilos.fechar}>
            <Icone nome="fechar" />
          </Pressable>
        </View>
        <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={estilos.conteudo}>
          <Campo
            rotulo="O que você quer ver?"
            value={pedido}
            onChangeText={setPedido}
            onSubmitEditing={gerar}
            maxLength={300}
          />
          <Texto variante="suave">
            A IA sabe qual tela está aberta: dá para pedir “faz uma versão melhor dessa tela”.
          </Texto>
          {EXEMPLOS.map((exemplo) => (
            <Pressable key={exemplo} role="button" onPress={() => setPedido(exemplo)}>
              <Texto variante="suave">“{exemplo}”</Texto>
            </Pressable>
          ))}
          <BotaoIA
            titulo={gerando ? 'Criando…' : 'Criar tela'}
            onPress={gerar}
            desativado={gerando}
          />
          {erro ? (
            <Texto role="alert" variante="erro">
              {erro}
            </Texto>
          ) : null}
          {salvas.length ? <Texto variante="titulo">Minhas telas</Texto> : null}
          {salvas.map((tela) => (
            <Botao key={tela.id} titulo={tela.titulo} secundario onPress={() => abrir(tela.id)} />
          ))}
        </ScrollView>
      </View>
    </KeyboardAvoidingView>
  )
}

const estilos = StyleSheet.create({
  area: { flex: 1, paddingHorizontal: espaco.g, alignItems: 'center' },
  coluna: { flex: 1, width: '100%', maxWidth: 448 },
  topo: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  fechar: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  conteudo: { gap: espaco.m, paddingTop: espaco.m },
})
