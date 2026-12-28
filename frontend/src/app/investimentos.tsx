import { Cartao, formatar, GraficoComposicao, Tela, Texto } from 'componentes-telas'
import { ItemInvestimento } from '@/components/item-investimento'
import type { Listagem } from '@/lib/api'
import { useDados } from '@/lib/sessao'

export default function Investimentos() {
  const { dados, erro } = useDados<Listagem>('/investimentos')
  const soma = (campo: string) => dados?.itens.reduce((t, i) => t + Number(i[campo]), 0) ?? 0
  const rendimento = soma('valor') - soma('aplicado')

  return (
    <Tela>
      {erro ? (
        <Texto role="alert" variante="erro">
          {erro}
        </Texto>
      ) : null}
      {dados && (
        <>
          <Cartao>
            <Texto variante="suave">Total investido</Texto>
            <Texto variante="destaque">{formatar(soma('valor'))}</Texto>
            <Texto variante="suave">
              Rendimento: {rendimento > 0 ? '+ ' : ''}
              {formatar(rendimento)}
            </Texto>
          </Cartao>
          <Cartao>
            <Texto variante="titulo">Como está dividido</Texto>
            <GraficoComposicao
              itens={dados.itens.map((i) => ({
                chave: Number(i.id),
                rotulo: String(i.nome),
                valor: Number(i.valor),
              }))}
            />
          </Cartao>
          <Cartao>
            {dados.itens.map((item) => (
              <ItemInvestimento key={String(item.id)} item={item} />
            ))}
          </Cartao>
        </>
      )}
    </Tela>
  )
}
