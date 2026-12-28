import { router } from 'expo-router'
import {
  Platform,
  ScrollView,
  StyleSheet,
  View,
  type ViewStyle,
} from 'react-native'
import {
  Abas,
  Atalho,
  BarrasCategoria,
  Botao,
  Cartao,
  cores,
  espaco,
  formatar,
  Grade,
  GraficoComposicao,
  GraficoTempo,
  type NomeIcone,
  raio,
  Texto,
  tons,
} from 'componentes-telas'
import type { Usuario } from '@/lib/api'
import { CATEGORIAS_DE_GASTO, iconeDaCategoria } from '@/lib/categorias'
import type { Bloco, Destino } from '@/lib/telas'
import { CartaoBanco } from './cartao-banco'
import { ExtratoPorMes } from './extrato-por-mes'
import { ItemExtrato } from './item-extrato'
import { ItemInvestimento } from './item-investimento'

const ICONES: Record<Destino, NomeIcone> = {
  extrato: 'extrato',
  transferir: 'transferir',
  boleto: 'boleto',
  cartoes: 'cartao',
  investimentos: 'investimentos',
}
// Na web, a barra de rolagem padrão é branca. No celular ela já é discreta.
const barraFina =
  Platform.OS === 'web'
    ? ({ scrollbarWidth: 'thin', scrollbarColor: 'rgba(255,255,255,0.25) transparent' } as ViewStyle)
    : undefined

const COR_DO_TOM = { positivo: cores.entrada, negativo: cores.saida }
const FONTE_DO_NUMERO = { compacto: 22, normal: 30, grande: 42 }
const ALTURA_DO_GRAFICO = { compacto: 80, normal: 120, grande: 180 }
const RAIO_DO_DISCO = { compacto: 56, normal: 80, grande: 110 }

export function Blocos({ blocos, usuario }: { blocos: Bloco[]; usuario?: Usuario }) {
  return <Grade itens={blocos} desenhar={(bloco) => <BlocoTela bloco={bloco} usuario={usuario} />} />
}

function Cabecalho({ bloco }: { bloco: Bloco }) {
  return (
    <View>
      <Texto variante="titulo">{bloco.titulo}</Texto>
      {bloco.subtitulo ? <Texto variante="suave">{bloco.subtitulo}</Texto> : null}
    </View>
  )
}

/** Catálogo do que uma tela gerada pode conter: a IA escolhe, o app desenha. */
function BlocoTela({ bloco, usuario }: { bloco: Bloco; usuario?: Usuario }) {
  const tamanho = bloco.tamanho ?? 'normal'
  const estreito = bloco.largura === 'metade'

  switch (bloco.tipo) {
    case 'abas':
      return (
        <Abas
          abas={bloco.abas}
          desenhar={(aba) => <Blocos blocos={aba.blocos} usuario={usuario} />}
        />
      )
    case 'resumo': {
      // Em meia largura o número diminui para caber numa linha.
      const fonte = estreito ? Math.min(FONTE_DO_NUMERO[tamanho], 24) : FONTE_DO_NUMERO[tamanho]
      return (
        <Cartao aparencia={bloco}>
          <Texto variante="suave">{bloco.titulo}</Texto>
          <Texto variante="destaque" style={{ fontSize: fonte }}>
            {bloco.formato === 'dinheiro' ? formatar(bloco.valor) : bloco.valor}
          </Texto>
          {bloco.subtitulo ? <Texto variante="suave">{bloco.subtitulo}</Texto> : null}
        </Cartao>
      )
    }
    case 'por_categoria':
      return (
        <Cartao aparencia={bloco}>
          <Cabecalho bloco={bloco} />
          {bloco.itens.length ? (
            <BarrasCategoria itens={bloco.itens} icone={iconeDaCategoria} />
          ) : (
            <Texto variante="suave">Nenhum gasto no período.</Texto>
          )}
        </Cartao>
      )
    case 'colunas':
    case 'composicao':
      return (
        <Cartao aparencia={bloco}>
          <Cabecalho bloco={bloco} />
          {!bloco.itens.length ? (
            <Texto variante="suave">Nada para mostrar no período.</Texto>
          ) : bloco.tipo === 'colunas' ? (
            <GraficoTempo
              forma={bloco.forma}
              agrupar={bloco.agrupar}
              series={bloco.series?.map((s) => ({ chave: s.chave, cor: COR_DO_TOM[s.tom] }))}
              cor={COR_DO_TOM[bloco.tom]}
              ordem={bloco.dividir === 'categoria' ? CATEGORIAS_DE_GASTO : undefined}
              itens={bloco.itens}
              altura={ALTURA_DO_GRAFICO[tamanho]}
            />
          ) : (
            <GraficoComposicao
              ordem={bloco.campo === 'categoria' ? CATEGORIAS_DE_GASTO : undefined}
              forma={bloco.forma}
              itens={bloco.itens}
              raio={estreito ? 56 : RAIO_DO_DISCO[tamanho]}
              estreito={estreito}
            />
          )}
        </Cartao>
      )
    case 'lista':
      return <Lista bloco={bloco} usuario={usuario} />
    case 'atalho': {
      const abrir = () => router.push(`/${bloco.destino}`)
      const tom = bloco.cor && bloco.cor !== 'padrao' ? tons[bloco.cor] : undefined
      // Pequeno ou em meia largura vira ícone com nome; senão, um botão.
      return estreito || tamanho === 'compacto' ? (
        <View style={estilos.icone}>
          <Atalho titulo={bloco.titulo} icone={ICONES[bloco.destino]} onPress={abrir} />
        </View>
      ) : (
        <Botao titulo={bloco.titulo} tom={tom} onPress={abrir} />
      )
    }
  }
}

type BlocoLista = Extract<Bloco, { tipo: 'lista' }>

function Lista({ bloco, usuario }: { bloco: BlocoLista; usuario?: Usuario }) {
  const estilo = bloco.estilo ?? 'detalhada'
  const compacto = estilo === 'compacta' || bloco.tamanho === 'compacto'
  const titular = usuario?.nome.split(' ')[0] ?? ''

  if (bloco.grupos) {
    return (
      <ExtratoPorMes
        titulo={bloco.titulo}
        grupos={bloco.grupos}
        aparencia={bloco}
        compacto={compacto}
      />
    )
  }

  if (estilo === 'carrossel' && bloco.itens.length) {
    return (
      <View style={estilos.lista}>
        <Cabecalho bloco={bloco} />
        <ScrollView horizontal style={barraFina} contentContainerStyle={estilos.carrossel}>
          {bloco.itens.map((item) =>
            bloco.fonte === 'cartoes' ? (
              <View key={String(item.id)} style={{ width: compacto ? 180 : 260 }}>
                <CartaoBanco
                  final={String(item.final)}
                  titular={titular}
                  bloqueado={Boolean(item.bloqueado)}
                  tamanho={compacto ? 'compacto' : 'normal'}
                />
              </View>
            ) : (
              <View key={String(item.id)} style={estilos.ficha}>
                <Cartao aparencia={bloco}>
                  <Texto variante="suave" numberOfLines={1}>
                    {bloco.fonte === 'investimentos' ? item.nome : item.descricao}
                  </Texto>
                  <Texto variante="titulo">{formatar(Number(item.valor))}</Texto>
                </Cartao>
              </View>
            ),
          )}
        </ScrollView>
      </View>
    )
  }

  if (bloco.fonte === 'cartoes' && estilo !== 'compacta') {
    return (
      <View style={estilos.lista}>
        <Cabecalho bloco={bloco} />
        {bloco.itens.map((cartao) => (
          <CartaoBanco
            key={String(cartao.id)}
            final={String(cartao.final)}
            titular={titular}
            bloqueado={Boolean(cartao.bloqueado)}
            tamanho={bloco.tamanho}
          />
        ))}
      </View>
    )
  }

  return (
    <Cartao aparencia={bloco}>
      <Cabecalho bloco={bloco} />
      {bloco.itens.length ? null : <Texto variante="suave">Nada para mostrar no período.</Texto>}
      {bloco.itens.map((item) =>
        bloco.fonte === 'investimentos' ? (
          <ItemInvestimento key={String(item.id)} item={item} compacto={compacto} />
        ) : bloco.fonte === 'cartoes' ? (
          <Texto key={String(item.id)} variante="suave">
            Cartão final {item.final} · {item.bloqueado ? 'bloqueado' : 'ativo'}
          </Texto>
        ) : bloco.fonte === 'contas' ? (
          <Texto key={String(item.id)}>
            Agência {item.agencia} · Conta {item.numero}
          </Texto>
        ) : bloco.fonte === 'rendimentos' ? (
          <Texto key={String(item.id)} variante="suave">
            {item.investimento}: {formatar(Number(item.valor))}
          </Texto>
        ) : (
          <ItemExtrato key={String(item.id)} item={item} compacto={compacto} />
        ),
      )}
    </Cartao>
  )
}

const estilos = StyleSheet.create({
  icone: { flexDirection: 'row' },
  lista: { gap: espaco.m },
  carrossel: { gap: espaco.m, padding: 2, paddingBottom: espaco.p },
  ficha: { width: 190 },
})
