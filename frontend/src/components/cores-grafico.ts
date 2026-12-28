import { coresGrafico } from './tema'

// A cor acompanha a categoria, não a posição dela no ranking.
const CATEGORIAS = ['Mercado', 'Contas', 'Lazer', 'Saúde', 'Transferência', 'Alimentação']

export const corNaPosicao = (posicao: number) =>
  coresGrafico[posicao] ?? coresGrafico[coresGrafico.length - 1]

export const corDaCategoria = (categoria: string) => corNaPosicao(CATEGORIAS.indexOf(categoria))

export const ordemDaCategoria = (categoria: string) => CATEGORIAS.indexOf(categoria)
