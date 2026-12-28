import Svg, { Path } from 'react-native-svg'
import { cores } from './tema'

// Ícones próprios, em traço, numa grade de 24.
const DESENHOS = {
  inicio: 'M3 11l9-8 9 8 M5 10v10h5v-6h4v6h5V10',
  extrato: 'M8 6h12 M8 12h12 M8 18h12 M4 6h.01 M4 12h.01 M4 18h.01',
  transferir: 'M4 8h14l-4-4 M20 16H6l4 4',
  boleto: 'M4 5v14 M8 5v14 M11 5v14 M15 5v14 M17 5v14 M20 5v14',
  cartao: 'M3 6h18v12H3z M3 10h18 M7 15h4',
  investimentos: 'M4 20h16 M5 16l5-5 3 3 6-7 M14 7h5v5',
  mais: 'M4 4h6v6H4z M14 4h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z',
  criar: 'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z M19 17v4 M17 19h4',
  fechar: 'M6 6l12 12 M18 6L6 18',
  // Categorias do extrato
  renda: 'M3 7h18v10H3z M12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5 M6 12h.01 M18 12h.01',
  contas: 'M6 3h12v18l-3-2-3 2-3-2-3 2z M9 8h6 M9 12h6',
  mercado: 'M3 4h2l2.5 11h10l2.5-8H6 M9 20h.01 M17 20h.01',
  saude: 'M12 20s-8-5-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 9c0 6-8 11-8 11z M9 11h6 M12 8v6',
  lazer: 'M3 8h18v3a2 2 0 0 0 0 4v3H3v-3a2 2 0 0 0 0-4z M14 8v2 M14 13v1 M14 16v2',
  alimentacao: 'M6 3v7a2 2 0 0 0 4 0V3 M8 3v18 M18 21V3c-3 2-4 5-4 9h4',
  outros: 'M5 12h.01 M12 12h.01 M19 12h.01',
}

export type NomeIcone = keyof typeof DESENHOS

const CATEGORIAS: Record<string, NomeIcone> = {
  Renda: 'renda',
  Contas: 'contas',
  Mercado: 'mercado',
  Saúde: 'saude',
  Lazer: 'lazer',
  Transferência: 'transferir',
  Alimentação: 'alimentacao',
  Investimentos: 'investimentos',
}

export const iconeDaCategoria = (categoria: string): NomeIcone => CATEGORIAS[categoria] ?? 'outros'

export function Icone({ nome, cor = cores.texto }: { nome: NomeIcone; cor?: string }) {
  return (
    <Svg width={24} height={24} viewBox="0 0 24 24" fill="none">
      <Path
        d={DESENHOS[nome]}
        stroke={cor}
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  )
}
