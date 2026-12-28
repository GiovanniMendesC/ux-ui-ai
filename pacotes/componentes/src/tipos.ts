export type Aparencia = {
  subtitulo?: string | null
  largura?: 'inteira' | 'metade'
  tamanho?: 'compacto' | 'normal' | 'grande'
  cor?: 'padrao' | 'roxo' | 'rosa' | 'verde' | 'neutro'
  efeito?: 'vidro' | 'brilho' | 'nenhum'
}

export type FormaTempo = 'colunas' | 'linha' | 'area' | 'empilhadas'
export type FormaPartes = 'barra' | 'pizza' | 'rosca'
export type Periodo = {
  rotulo: string
  valor: number
  partes: { chave: string; valor: number }[]
}
export type Parte = { chave: string | number; rotulo: string; valor: number }

/** Uma das séries de um gráfico lado a lado; `chave` casa com a das partes do período. */
export type Serie = { chave: string; cor: string }
