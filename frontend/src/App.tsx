import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api, type Listagem, type Usuario } from './api'
import Tabela from './Tabela'
import './App.css'

export default function App() {
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [usuarioId, setUsuarioId] = useState<number>()
  const [erro, setErro] = useState('')

  useEffect(() => {
    api<Usuario[]>('/usuarios')
      .then((lista) => {
        setUsuarios(lista)
        setUsuarioId(lista[0]?.id)
      })
      .catch(() => setErro('Não foi possível carregar. O back-end está rodando?'))
  }, [])

  return (
    <main>
      <h1>Loja de chips</h1>
      <label>
        Entrar como{' '}
        <select value={usuarioId ?? ''} onChange={(e) => setUsuarioId(Number(e.target.value))}>
          {usuarios.map((u) => (
            <option key={u.id} value={u.id}>
              {u.nome}
            </option>
          ))}
        </select>
      </label>
      {erro && <p role="alert">{erro}</p>}
      {/* A key recria o painel ao trocar de usuário, sem sobrar dados do anterior. */}
      {usuarioId && <Painel key={usuarioId} usuarioId={usuarioId} />}
    </main>
  )
}

function Painel({ usuarioId }: { usuarioId: number }) {
  const [clientes, setClientes] = useState<Listagem>()
  const [simcards, setSimcards] = useState<Listagem>()
  const [erro, setErro] = useState('')

  const carregar = useCallback(
    () =>
      Promise.all([
        api<Listagem>('/clientes', usuarioId),
        api<Listagem>('/simcards', usuarioId),
      ])
        .then(([c, s]) => {
          setClientes(c)
          setSimcards(s)
        })
        .catch((e: Error) => setErro(e.message)),
    [usuarioId],
  )

  useEffect(() => {
    carregar()
  }, [carregar])

  async function liberar(id: number) {
    setErro('')
    try {
      await api(`/simcards/${id}/liberar`, usuarioId, undefined, 'POST')
    } catch (e) {
      setErro((e as Error).message)
    }
    await carregar()
  }

  async function cadastrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const formulario = evento.currentTarget
    const { simcard_id, ...dados } = Object.fromEntries(new FormData(formulario))
    setErro('')
    try {
      const corpo = { ...dados, simcard_id: simcard_id ? Number(simcard_id) : null }
      await api('/clientes', usuarioId, corpo, 'POST')
      formulario.reset()
      await carregar()
    } catch (e) {
      setErro((e as Error).message)
    }
  }

  if (!clientes || !simcards) return <p>{erro || 'Carregando…'}</p>

  const disponiveis = simcards.itens.filter((s) => s.status === 'disponivel')

  return (
    <>
      {erro && <p role="alert">{erro}</p>}

      {clientes.acoes.includes('criar') && (
        <section>
          <h2>Novo cliente</h2>
          <form onSubmit={cadastrar}>
            <label>
              Nome <input name="nome" required maxLength={100} />
            </label>
            <label>
              CPF <input name="cpf" required maxLength={14} />
            </label>
            <label>
              Telefone <input name="telefone" required maxLength={20} />
            </label>
            <label>
              Chip
              <select name="simcard_id">
                <option value="">Sem chip</option>
                {disponiveis.map((s) => (
                  <option key={s.id} value={s.id!}>
                    {s.iccid}
                  </option>
                ))}
              </select>
            </label>
            <button>Cadastrar</button>
          </form>
        </section>
      )}

      <Tabela titulo="Clientes" dados={clientes} />
      <Tabela
        titulo="Chips"
        dados={simcards}
        acao={
          simcards.acoes.includes('liberar')
            ? (s) =>
                s.status === 'aguardando_liberacao' && (
                  <button onClick={() => liberar(Number(s.id))}>Liberar</button>
                )
            : undefined
        }
      />
    </>
  )
}
