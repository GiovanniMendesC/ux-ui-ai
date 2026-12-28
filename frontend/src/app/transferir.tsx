import { Pagamento } from '@/components/pagamento'

export default function Transferir() {
  return (
    <Pagamento caminho="/transferencias" chave="destino" rotulo="Para quem" acao="Pix" />
  )
}
