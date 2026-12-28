import type { ReactNode } from 'react'
import type { Item, Listagem } from './api'

const ROTULOS: Record<string, string> = {
  disponivel: 'Disponível',
  aguardando_liberacao: 'Aguardando liberação',
  liberado: 'Liberado',
}

type Props = { titulo: string; dados: Listagem; acao?: (item: Item) => ReactNode }

export default function Tabela({ titulo, dados, acao }: Props) {
  return (
    <section>
      <h2>{titulo}</h2>
      <div className="rolagem">
        <table>
          <thead>
            <tr>
              {dados.campos.map((c) => (
                <th key={c.nome}>{c.rotulo}</th>
              ))}
              {acao && <th>Ação</th>}
            </tr>
          </thead>
          <tbody>
            {dados.itens.map((item) => (
              <tr key={item.id}>
                {dados.campos.map((c) => (
                  <td key={c.nome}>
                    {c.nome === 'status' ? ROTULOS[String(item[c.nome])] : (item[c.nome] ?? '—')}
                  </td>
                ))}
                {acao && <td>{acao(item)}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
