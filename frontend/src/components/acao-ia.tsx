import { LinearGradient } from 'expo-linear-gradient'
import { usePathname } from 'expo-router'
import { useCallback, useEffect, useState, type ComponentRef, type RefObject } from 'react'
import { BackHandler, Platform, Pressable, StyleSheet, View } from 'react-native'
import {
  Easing,
  ReduceMotion,
  useReducedMotion,
  useSharedValue,
  withTiming,
} from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { scheduleOnRN } from 'react-native-worklets'
import { useSessao } from '@/lib/sessao'
import { Icone } from './icone'
import { PainelIA } from './painel-ia'
import { RevelarCircular } from './revelar-circular'
import { SobreposicaoIA } from './sobreposicao-ia'
import { cores, espaco } from './tema'

const BOTAO = 48
// Com 'reduzir movimento' ligado, o mesmo tempo vira só um esmaecimento, sem a bola.
// Começa e termina devagar, para dar tempo de ver a bola crescer.
const CURVA = Easing.bezier(0.65, 0, 0.35, 1)
// Nas telas que movem dinheiro o botão sai da frente, para evitar toques por engano.
const SEM_BOTAO = ['/transferir', '/boleto']

/** Botão flutuante que abre a IA em tela cheia. */
export function AcaoIA({ alvo }: { alvo: RefObject<ComponentRef<typeof View> | null> }) {
  const { usuario } = useSessao()
  const rota = usePathname()
  const margens = useSafeAreaInsets()
  // Em desenvolvimento a animação sempre roda; na versão final, respeita "reduzir movimento".
  const semMovimento = useReducedMotion() && !__DEV__
  const progresso = useSharedValue(0)
  const [aberto, setAberto] = useState(false)
  const [area, setArea] = useState({ width: 0, height: 0 })

  // Alinha o botão à coluna de conteúdo em telas largas.
  const direita = Math.max(espaco.m, (area.width - 448) / 2)
  const baixo = margens.bottom + 92
  const x = area.width - direita - BOTAO / 2
  const y = area.height - baixo - BOTAO / 2

  function abrir() {
    setAberto(true)
    progresso.set(withTiming(1, { duration: 340, easing: CURVA, reduceMotion: ReduceMotion.Never }))
  }

  const fechar = useCallback(() => {
    progresso.set(
      withTiming(0, { duration: 260, easing: CURVA, reduceMotion: ReduceMotion.Never }, (terminou) => {
        'worklet'
        if (terminou) scheduleOnRN(setAberto, false)
      }),
    )
  }, [progresso])

  useEffect(() => {
    if (!aberto) return
    const voltar = BackHandler.addEventListener('hardwareBackPress', () => {
      fechar()
      return true
    })
    if (Platform.OS !== 'web') return () => voltar.remove()
    const tecla = (e: KeyboardEvent) => e.key === 'Escape' && fechar()
    window.addEventListener('keydown', tecla)
    return () => {
      voltar.remove()
      window.removeEventListener('keydown', tecla)
    }
  }, [aberto, fechar])

  if (!usuario) return null

  return (
    <View
      style={StyleSheet.absoluteFill}
      pointerEvents="box-none"
      onLayout={(e) => setArea(e.nativeEvent.layout)}
    >
      {area.width > 0 && !SEM_BOTAO.includes(rota) && (
        <Pressable
          role="button"
          aria-label="Criar tela com IA"
          onPress={abrir}
          style={({ pressed }) => [
            estilos.botao,
            { right: direita, bottom: baixo },
            // A bola parte daqui: o botão some para não aparecer através do vidro.
            aberto && estilos.oculto,
            pressed && estilos.apertado,
          ]}
        >
          <LinearGradient
            colors={[cores.destaque, cores.primaria]}
            start={{ x: 0, y: 0 }}
            end={{ x: 1, y: 1 }}
            style={estilos.preenchimento}
          >
            <Icone nome="criar" />
          </LinearGradient>
        </Pressable>
      )}
      {aberto && (
        <RevelarCircular
          progresso={progresso}
          x={x}
          y={y}
          largura={area.width}
          altura={area.height}
          raioInicial={BOTAO / 2}
          semMovimento={semMovimento}
        >
          <SobreposicaoIA progresso={progresso} alvo={alvo} semMovimento={semMovimento}>
            {/* A key descarta o que foi digitado por outro usuário. */}
            <PainelIA key={usuario.id} usuario={usuario} fechar={fechar} />
          </SobreposicaoIA>
        </RevelarCircular>
      )}
    </View>
  )
}

const estilos = StyleSheet.create({
  botao: {
    position: 'absolute',
    width: BOTAO,
    height: BOTAO,
    borderRadius: BOTAO / 2,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: 'rgba(255, 255, 255, 0.45)',
  },
  apertado: { transform: [{ scale: 0.97 }] },
  oculto: { opacity: 0 },
  preenchimento: { flex: 1, alignItems: 'center', justifyContent: 'center' },
})
