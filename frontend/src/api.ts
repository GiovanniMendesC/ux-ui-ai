export type Usuario = { id: number; nome: string }
export type Item = Record<string, string | number | null>
export type Listagem = {
  campos: { nome: string; rotulo: string }[]
  acoes: string[]
  itens: Item[]
}

export async function api<T>(caminho: string, usuarioId?: number, corpo?: unknown, metodo = 'GET') {
  const resposta = await fetch(`/api${caminho}`, {
    method: metodo,
    headers: {
      'Content-Type': 'application/json',
      ...(usuarioId ? { 'X-Usuario-Id': String(usuarioId) } : {}),
    },
    body: corpo ? JSON.stringify(corpo) : undefined,
  })
  if (!resposta.ok) {
    const erro = await resposta.json().catch(() => null)
    throw new Error(typeof erro?.detail === 'string' ? erro.detail : `Erro ${resposta.status}`)
  }
  return (await resposta.json()) as T
}
