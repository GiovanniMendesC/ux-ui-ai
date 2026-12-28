import { BlurView } from 'expo-blur'
import { router, usePathname, type Href } from 'expo-router'
import { useEffect, useState, type ComponentRef, type RefObject } from 'react'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { api, type Listagem } from '@/lib/api'
import { useSessao } from '@/lib/sessao'
import { Icone, type NomeIcone } from './icone'
import { cores, espaco, raio } from './tema'

const ITENS: { titulo: string; icone: NomeIcone; rota: Href; acao?: string }[] = [
  { titulo: 'Início', icone: 'inicio', rota: '/' },
  { titulo: 'Extrato', icone: 'extrato', rota: '/extrato' },
  { titulo: 'Transferir', icone: 'transferir', rota: '/transferir', acao: 'transferir' },
  { titulo: 'Cartões', icone: 'cartao', rota: '/cartoes' },
  { titulo: 'Mais', icone: 'mais', rota: '/mais' },
]

/** Fica fora das telas, por isso não some ao navegar. */
export function BarraNavegacao({ alvo }: { alvo: RefObject<ComponentRef<typeof View> | null> }) {
  const { usuario } = useSessao()
  const atual = usePathname()
  const margens = useSafeAreaInsets()
  const [acoes, setAcoes] = useState<string[]>([])

  useEffect(() => {
    if (!usuario) return
    api<Listagem>('/transacoes', usuario.id)
      .then((lista) => setAcoes(lista.acoes))
      .catch(() => setAcoes([]))
  }, [usuario])

  function abrir(rota: Href) {
    if (rota === atual) return
    // "Voltar" sempre leva ao início, sem empilhar uma tela sobre a outra.
    if (rota === '/') router.dismissTo(rota)
    else if (atual === '/') router.push(rota)
    else router.replace(rota)
  }

  if (!usuario) return null

  return (
    <View style={[estilos.area, { paddingBottom: margens.bottom + espaco.p }]}>
      <BlurView
        blurTarget={alvo}
        blurMethod="dimezisBlurViewSdk31Plus"
        intensity={40}
        tint="dark"
        style={estilos.barra}
      >
        {ITENS.filter((item) => !item.acao || acoes.includes(item.acao)).map((item) => {
          const ativo = item.rota === atual
          return (
            <Pressable
              key={item.titulo}
              role="button"
              aria-current={ativo ? 'page' : undefined}
              onPress={() => abrir(item.rota)}
              style={({ pressed }) => [estilos.item, pressed && estilos.apertado]}
            >
              <View style={[estilos.pilula, ativo && estilos.pilulaAtiva]}>
                <Icone nome={item.icone} cor={ativo ? cores.texto : cores.suave} />
              </View>
              <Text style={[estilos.titulo, ativo && estilos.tituloAtivo]}>{item.titulo}</Text>
            </Pressable>
          )
        })}
      </BlurView>
    </View>
  )
}

const estilos = StyleSheet.create({
  area: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    alignItems: 'center',
    paddingHorizontal: espaco.m,
  },
  barra: {
    width: '100%',
    maxWidth: 448,
    flexDirection: 'row',
    paddingVertical: espaco.p,
    borderRadius: raio,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: cores.borda,
    backgroundColor: 'rgba(27, 16, 48, 0.6)',
  },
  item: { flex: 1, alignItems: 'center', gap: 4, minHeight: 48 },
  apertado: { opacity: 0.6 },
  pilula: { paddingHorizontal: 12, paddingVertical: 2, borderRadius: 14 },
  pilulaAtiva: { backgroundColor: cores.primaria },
  titulo: { color: cores.suave, fontSize: 12 },
  tituloAtivo: { color: cores.texto, fontWeight: '600' },
})
