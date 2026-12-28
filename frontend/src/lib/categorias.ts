import type { NomeIcone } from 'componentes-telas'

const ICONES: Record<string, NomeIcone> = {
  Renda: 'renda',
  Contas: 'contas',
  Mercado: 'mercado',
  Saúde: 'saude',
  Lazer: 'lazer',
  Transferência: 'transferir',
  Alimentação: 'alimentacao',
  Investimentos: 'investimentos',
}

export const iconeDaCategoria = (categoria: string): NomeIcone => ICONES[categoria] ?? 'outros'

/** Ordem fixa dos gastos: a cor acompanha a categoria, não a posição dela no ranking. */
export const CATEGORIAS_DE_GASTO = [
  'Mercado',
  'Contas',
  'Lazer',
  'Saúde',
  'Transferência',
  'Alimentação',
]
