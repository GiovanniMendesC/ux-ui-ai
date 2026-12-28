import { useState, type FormEvent } from 'react'
import './App.css'

type Analise = { provider: string; resultado: string }

export default function App() {
  const [descricao, setDescricao] = useState('')
  const [analise, setAnalise] = useState<Analise | null>(null)
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    setAnalise(null)
    setCarregando(true)
    try {
      const resposta = await fetch('/api/analises', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ descricao }),
      })
      if (!resposta.ok) throw new Error(`Erro ${resposta.status}`)
      setAnalise(await resposta.json())
    } catch {
      setErro('Não foi possível analisar. O back-end está rodando?')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <main>
      <h1>Análise de UX/UI</h1>
      <form onSubmit={enviar}>
        <label htmlFor="descricao">Descreva a tela</label>
        <textarea
          id="descricao"
          rows={5}
          maxLength={5000}
          required
          value={descricao}
          onChange={(e) => setDescricao(e.target.value)}
        />
        <button disabled={carregando}>{carregando ? 'Analisando…' : 'Analisar'}</button>
      </form>
      {erro && <p role="alert">{erro}</p>}
      {analise && <p aria-live="polite">{analise.resultado}</p>}
    </main>
  )
}
