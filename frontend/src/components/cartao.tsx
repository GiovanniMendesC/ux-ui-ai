import type { ReactNode } from 'react'
import { StyleSheet } from 'react-native'
import type { Aparencia } from '@/lib/telas'
import { espaco, tons } from './tema'
import { Vidro } from './vidro'

/** `aparencia` é a escolhida para um bloco gerado; as telas do banco usam o padrão. */
export function Cartao({ children, aparencia }: { children: ReactNode; aparencia?: Aparencia }) {
  const { cor, efeito, tamanho } = aparencia ?? {}
  return (
    <Vidro
      tom={cor && cor !== 'padrao' ? tons[cor] : undefined}
      efeito={efeito}
      style={[
        estilos.cartao,
        tamanho === 'compacto' && estilos.compacto,
        tamanho === 'grande' && estilos.grande,
        efeito === 'nenhum' && estilos.solto,
      ]}
    >
      {children}
    </Vidro>
  )
}

const estilos = StyleSheet.create({
  // flexGrow: dois cartões lado a lado ficam com a mesma altura.
  cartao: { padding: espaco.m, gap: espaco.p, flexGrow: 1 },
  compacto: { padding: 12, gap: 4 },
  grande: { padding: espaco.g },
  solto: { paddingHorizontal: 0 },
})
