import { Cartao } from '@/components/cartao'
import { ItemExtrato } from '@/components/item-extrato'
import { Tela } from '@/components/tela'
import { Texto } from '@/components/texto'
import type { Listagem } from '@/lib/api'
import { useDados } from '@/lib/sessao'

export default function Extrato() {
  const { dados, erro } = useDados<Listagem>('/transacoes')
  return (
    <Tela>
      {erro && <Texto role="alert" variante="erro">{erro}</Texto>}
      {dados && (
        <Cartao>
          {dados.itens.map((item) => (
            <ItemExtrato key={String(item.id)} item={item} />
          ))}
        </Cartao>
      )}
    </Tela>
  )
}
