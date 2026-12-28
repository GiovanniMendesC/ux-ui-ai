import { BlurTargetView } from 'expo-blur'
import { Stack } from 'expo-router'
import { StatusBar } from 'expo-status-bar'
import { useRef, type ComponentRef } from 'react'
import { StyleSheet, View } from 'react-native'
import { cores } from 'componentes-telas'
import { AcaoIA } from '@/components/acao-ia'
import { BarraNavegacao } from '@/components/barra-navegacao'
import { ProvedorSessao } from '@/lib/sessao'

export default function Layout() {
  // No Android, o desfoque da barra só enxerga o que está dentro do BlurTargetView.
  const alvo = useRef<ComponentRef<typeof View>>(null)

  return (
    <ProvedorSessao>
      <StatusBar style="light" />
      <View style={estilos.raiz}>
        <BlurTargetView ref={alvo} style={estilos.raiz}>
          <Stack
            screenOptions={{
              headerStyle: { backgroundColor: cores.fundoTopo },
              headerTintColor: cores.texto,
              headerShadowVisible: false,
              contentStyle: { backgroundColor: cores.fundo },
            }}
          >
            <Stack.Screen name="index" options={{ title: 'Banco Modelo', headerShown: false }} />
            <Stack.Screen name="extrato" options={{ title: 'Extrato' }} />
            <Stack.Screen name="transferir" options={{ title: 'Transferir (Pix)' }} />
            <Stack.Screen name="boleto" options={{ title: 'Pagar boleto' }} />
            <Stack.Screen name="cartoes" options={{ title: 'Cartões' }} />
            <Stack.Screen name="investimentos" options={{ title: 'Investimentos' }} />
            <Stack.Screen name="mais" options={{ title: 'Todas as telas' }} />
            <Stack.Screen name="tela/[id]" options={{ title: 'Minha tela' }} />
          </Stack>
        </BlurTargetView>
        <BarraNavegacao alvo={alvo} />
        <AcaoIA alvo={alvo} />
      </View>
    </ProvedorSessao>
  )
}

const estilos = StyleSheet.create({ raiz: { flex: 1, backgroundColor: cores.fundo } })
