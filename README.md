# ux-ui-ai
Trabalho de TCC

## Estrutura

- `pacotes/motor/`: biblioteca do back-end (acesso, telas salvas, IA). Não conhece nenhum app.
- `pacotes/componentes/`: biblioteca do front (tema, componentes, gráficos, abas e grade). Não conhece
  nenhum app.
- `backend/` e `frontend/`: o app do banco, que usa as duas bibliotecas.

## Como rodar

Dois terminais, a partir da raiz do repositório.

### Back-end (http://127.0.0.1:8000, documentação em /docs)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m app.seed
.venv\Scripts\python -m uvicorn app.main:app --reload --reload-dir . --reload-dir ..\pacotes
```

Testes: `.venv\Scripts\python -m pytest`

#### IA das telas

Por padrão a IA é simulada (palavras-chave). Para usar o Gemini, copie `backend/.env.example` para `backend/.env`, preencha `GEMINI_API_KEY` (chave do Google AI Studio), troque para `AI_PROVIDER=gemini` e reinicie o back-end. Na camada gratuita o Google pode usar e revisar o que é enviado: não digite dados pessoais nos pedidos.

#### Campos e permissões

O que a IA pode usar e o que cada perfil vê é declarado em `app/models.py` (`campo(...)`) e
`app/declaracao.py`. Coluna sem `campo(...)` é invisível, e um teste falha até ela ser classificada.
A declaração é aplicada quando o back-end sobe: alterar permissões direto no banco não dura.

Depois de criar ou alterar modelos (ficam em `app/models.py`):

```powershell
.venv\Scripts\alembic revision --autogenerate -m "descricao"
.venv\Scripts\alembic upgrade head
```

### Front-end (Expo: site em http://localhost:8081 e app)

```powershell
npm install        # na raiz: instala o app e a biblioteca de componentes
cd frontend
npm run web
```

### No celular (Expo Go, mesma rede Wi-Fi)

Suba o back-end com `--host 0.0.0.0`, rode `npm start` no front e leia o QR code.
Não há autenticação real: faça isso só em rede confiável e com dados fictícios.
