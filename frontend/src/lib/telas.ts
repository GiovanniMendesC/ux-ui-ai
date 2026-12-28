import type { Item } from './api'

export type Destino = 'extrato' | 'transferir' | 'boleto' | 'cartoes'

/** Blocos já preenchidos pelo back-end. */
export type Bloco = { titulo: string } & (
  | { tipo: 'resumo'; valor: number; formato: 'dinheiro' | 'numero' }
  | { tipo: 'lista'; fonte: 'transacoes' | 'cartoes'; itens: Item[] }
  | { tipo: 'por_categoria'; itens: { categoria: string; valor: number }[] }
  | { tipo: 'atalho'; destino: Destino }
)

export type TelaGerada = {
  id: number
  titulo: string
  pedido: string
  provider: string
  gostou: boolean | null
  blocos: Bloco[]
}

export type ResumoTela = { id: number; titulo: string; gostou: boolean | null }
