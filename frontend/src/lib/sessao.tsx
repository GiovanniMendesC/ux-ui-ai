import { useFocusEffect } from 'expo-router'
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'
import { api, type Usuario } from './api'

type Sessao = {
  usuario?: Usuario
  usuarios: Usuario[]
  erro?: string
  entrar: (usuario: Usuario) => void
}

const Contexto = createContext<Sessao>({ usuarios: [], entrar: () => {} })

/** Login SIMULADO: só guarda qual perfil foi escolhido. */
export function ProvedorSessao({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario>()
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [erro, setErro] = useState<string>()

  // Carregado aqui, e não na tela inicial, para funcionar ao abrir qualquer tela.
  useEffect(() => {
    api<Usuario[]>('/usuarios')
      .then((lista) => {
        setUsuarios(lista)
        setUsuario(lista[0])
      })
      .catch(() => setErro('Não foi possível conectar. O back-end está rodando?'))
  }, [])

  return (
    <Contexto value={{ usuario, usuarios, erro, entrar: setUsuario }}>{children}</Contexto>
  )
}

export const useSessao = () => useContext(Contexto)

/** Busca os dados sempre que a tela ganha foco ou o usuário muda. */
export function useDados<T>(caminho: string) {
  const { usuario } = useSessao()
  const [resultado, setResultado] = useState<{ chave: string; dados?: T; erro?: string }>()
  const [versao, setVersao] = useState(0)
  const chave = `${usuario?.id}${caminho}`

  useFocusEffect(
    useCallback(() => {
      if (!usuario) return
      let ativo = true
      api<T>(caminho, usuario.id)
        .then((dados) => ativo && setResultado({ chave, dados }))
        .catch((e: Error) => ativo && setResultado({ chave, erro: e.message }))
      return () => {
        ativo = false
      }
    }, [caminho, usuario, chave, versao]),
  )

  // Nunca mostra dados de outro usuário enquanto os novos não chegam.
  const atual = resultado?.chave === chave ? resultado : undefined
  return { dados: atual?.dados, erro: atual?.erro, recarregar: () => setVersao((v) => v + 1) }
}
