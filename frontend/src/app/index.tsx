import { router, type Href } from 'expo-router'
import { LinearGradient } from 'expo-linear-gradient'
import { Pressable, StyleSheet, View } from 'react-native'
import { Atalho } from '@/components/atalho'
import { Cartao } from '@/components/cartao'
import type { NomeIcone } from '@/components/icone'
import { ItemExtrato } from '@/components/item-extrato'
import { Tela } from '@/components/tela'
import { cores, espaco, raio } from '@/components/tema'
import { Texto } from '@/components/texto'
import type { Listagem } from '@/lib/api'
import { formatar } from '@/lib/dinheiro'
import { useDados, useSessao } from '@/lib/sessao'

export default function Inicio() {
  const { usuario, usuarios, erro: erroSessao, entrar } = useSessao()
  const conta = useDados<Listagem>('/conta')
  const extrato = useDados<Listagem>('/transacoes')

  const dados = conta.dados?.itens[0]
  const pode = (acao: string) => extrato.dados?.acoes.includes(acao)
  const atalhos: { titulo: string; icone: NomeIcone; rota: Href; visivel?: boolean }[] = [
    { titulo: 'Transferir', icone: 'transferir', rota: '/transferir', visivel: pode('transferir') },
    { titulo: 'Pagar', icone: 'boleto', rota: '/boleto', visivel: pode('pagar_boleto') },
    { titulo: 'Extrato', icone: 'extrato', rota: '/extrato', visivel: true },
    { titulo: 'Cartões', icone: 'cartao', rota: '/cartoes', visivel: true },
  ]
  const erro = erroSessao || conta.erro || extrato.erro

  return (
    <Tela semCabecalho>
      <View style={estilos.topo}>
        <View>
          <Texto variante="suave">Banco Modelo</Texto>
          <Texto variante="titulo">Olá, {usuario?.nome.split(' ')[0] ?? '…'}</Texto>
        </View>
        {/* Troca de perfil: recurso do teste, não faria parte de um banco real. */}
        <View style={estilos.perfis}>
          {usuarios.map((u) => (
            <Pressable
              key={u.id}
              role="button"
              aria-label={`Entrar como ${u.nome}`}
              onPress={() => entrar(u)}
              style={[estilos.perfil, u.id === usuario?.id && estilos.perfilAtivo]}
            >
              <Texto>{u.nome[0]}</Texto>
            </Pressable>
          ))}
        </View>
      </View>
      {erro ? (
        <Texto role="alert" variante="erro">
          {erro}
        </Texto>
      ) : null}

      {dados && (
        <LinearGradient
          colors={[cores.primaria, cores.primariaEscura]}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          style={estilos.saldo}
        >
          <Texto variante="suave">Saldo disponível</Texto>
          <Texto variante="destaque">{formatar(Number(dados.saldo))}</Texto>
          <Texto variante="suave">
            Agência {dados.agencia} · Conta {dados.numero}
          </Texto>
          {dados.limite_transferencia != null && (
            <Texto variante="suave">
              Limite por transferência: {formatar(Number(dados.limite_transferencia))}
            </Texto>
          )}
        </LinearGradient>
      )}

      {dados && (
        <View style={estilos.atalhos}>
          {atalhos
            .filter((a) => a.visivel)
            .map((a) => (
              <Atalho
                key={a.titulo}
                titulo={a.titulo}
                icone={a.icone}
                onPress={() => router.push(a.rota)}
              />
            ))}
        </View>
      )}

      {extrato.dados && (
        <Cartao>
          <Texto variante="titulo">Últimos lançamentos</Texto>
          {extrato.dados.itens.slice(0, 5).map((item) => (
            <ItemExtrato key={String(item.id)} item={item} />
          ))}
        </Cartao>
      )}
    </Tela>
  )
}

const estilos = StyleSheet.create({
  topo: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  perfis: { flexDirection: 'row', gap: espaco.p },
  perfil: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: cores.vidro,
    borderWidth: 1,
    borderColor: cores.borda,
  },
  perfilAtivo: { backgroundColor: cores.primaria, borderColor: cores.clara },
  saldo: {
    borderRadius: raio,
    padding: espaco.g,
    gap: 4,
    borderWidth: 1,
    borderColor: cores.borda,
  },
  atalhos: { flexDirection: 'row', gap: espaco.p },
})
