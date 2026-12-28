# ux-ui-ai
Trabalho de TCC

## Como rodar

Dois terminais, a partir da raiz do repositório.

### Back-end (http://127.0.0.1:8000, documentação em /docs)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Criar o banco com os dados fictícios:

```powershell
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m app.seed
```

Testes: `.venv\Scripts\python -m pytest`

Depois de criar ou alterar modelos (ficam em `app/models.py`):

```powershell
.venv\Scripts\alembic revision --autogenerate -m "descricao"
.venv\Scripts\alembic upgrade head
```

### Front-end (http://localhost:5173)

```powershell
cd frontend
npm install
npm run dev
```
