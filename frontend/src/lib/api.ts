import Constants from 'expo-constants'
import { Platform } from 'react-native'

export type Usuario = { id: number; nome: string }
export type Item = Record<string, string | number | boolean | null>
export type Listagem = {
  campos: { nome: string; rotulo: string; tipo: string }[]
  acoes: string[]
  itens: Item[]
}

// O back-end roda no mesmo computador que serve o front: no navegador é o endereço
// da página; no celular é o endereço do servidor do Expo.
const host =
  Platform.OS === 'web'
    ? window.location.hostname
    : (Constants.expoConfig?.hostUri?.split(':')[0] ?? 'localhost')
const BASE = process.env.EXPO_PUBLIC_API_URL ?? `http://${host}:8000`

export async function api<T>(caminho: string, usuarioId?: number, corpo?: unknown, metodo = 'GET') {
  const resposta = await fetch(`${BASE}/api${caminho}`, {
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
  if (resposta.status === 204) return undefined as T // sem conteúdo (ex.: avaliação)
  return (await resposta.json()) as T
}
