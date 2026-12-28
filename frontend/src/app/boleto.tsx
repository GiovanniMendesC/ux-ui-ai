import { Pagamento } from '@/components/pagamento'

export default function Boleto() {
  return (
    <Pagamento caminho="/boletos" chave="codigo" rotulo="Código do boleto" acao="Pagamento" />
  )
}
