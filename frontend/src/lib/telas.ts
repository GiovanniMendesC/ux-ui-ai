import type { Aparencia, FormaPartes, FormaTempo, Parte, Periodo } from 'componentes-telas'
import type { Item } from './api'

export type { Aparencia, FormaPartes, FormaTempo, Parte, Periodo }

export type Destino = 'extrato' | 'transferir' | 'boleto' | 'cartoes' | 'investimentos'

export type DadosTempo = 'movimentacoes' | 'entradas_saidas' | 'rendimentos'
export type Grupo = {
  rotulo: string
  entradas: number
  saidas: number
  rendimento: number | null
  itens: Item[]
}

export type EstiloLista = 'detalhada' | 'compacta' | 'carrossel'

/** Blocos já preenchidos pelo back-end. */
export type Bloco = { titulo: string } & Aparencia & (
  | { tipo: 'abas'; abas: { titulo: string; blocos: Bloco[] }[] }
  | { tipo: 'resumo'; valor: number; formato: 'dinheiro' | 'numero' }
  | {
      tipo: 'lista'
      fonte: 'transacoes' | 'cartoes' | 'investimentos'
      itens: Item[]
      estilo?: EstiloLista
      grupos?: Grupo[] // extrato separado por mês; nesse caso `itens` vem vazio
    }
  | { tipo: 'por_categoria'; itens: { categoria: string; valor: number }[] }
  | { tipo: 'colunas'; forma: FormaTempo; agrupar: 'semana' | 'mes'; dados: DadosTempo; itens: Periodo[] }
  | { tipo: 'composicao'; fonte: 'gastos' | 'cartoes' | 'investimentos'; forma: FormaPartes; itens: Parte[] }
  | { tipo: 'atalho'; destino: Destino }
)

export type TelaGerada = {
  id: number
  titulo: string
  pedido: string
  aviso: string | null
  provider: string
  gostou: boolean | null
  blocos: Bloco[]
}

/** A tela em que o usuário está, para a IA entender "essa tela". */
export function telaAberta(caminho: string) {
  const gerada = /^\/tela\/(\d+)$/.exec(caminho)
  return gerada ? { tela_id: Number(gerada[1]) } : { rota: caminho }
}

export type ResumoTela = { id: number; titulo: string; gostou: boolean | null }
