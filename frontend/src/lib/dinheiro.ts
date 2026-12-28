export function formatar(centavos: number) {
  const [inteiro, decimal] = (Math.abs(centavos) / 100).toFixed(2).split('.')
  const milhar = inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  return `${centavos < 0 ? '- ' : ''}R$ ${milhar},${decimal}`
}

/** "1.234,5" -> 123450. Devolve null se não for um valor positivo válido. */
export function paraCentavos(texto: string) {
  const limpo = texto.trim()
  if (!/^(\d+|\d{1,3}(\.\d{3})+)(,\d{1,2})?$/.test(limpo)) return null
  const centavos = Math.round(Number(limpo.replace(/\./g, '').replace(',', '.')) * 100)
  return centavos > 0 ? centavos : null
}
