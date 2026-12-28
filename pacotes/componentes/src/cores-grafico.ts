import { coresGrafico } from './tema'

export const corNaPosicao = (posicao: number) =>
  coresGrafico[posicao] ?? coresGrafico[coresGrafico.length - 1]
