const { getDefaultConfig } = require('expo/metro-config')
const path = require('path')

const config = getDefaultConfig(__dirname)

// No Windows, o atalho que o npm cria para a biblioteca pode apontar para "c:\" enquanto o Expo
// roda em "C:\", e o Metro trata os dois como lugares diferentes. Aqui o caminho vem do próprio
// projeto, sem passar pelo atalho.
const BIBLIOTECA = path.join(__dirname, '..', 'pacotes', 'componentes', 'src', 'index.ts')

config.resolver.resolveRequest = (context, nome, plataforma) =>
  nome === 'componentes-telas'
    ? { type: 'sourceFile', filePath: BIBLIOTECA }
    : context.resolveRequest(context, nome, plataforma)

module.exports = config
