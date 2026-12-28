from fastapi import FastAPI

from app.api import loja
from app.api.routes import router

app = FastAPI(title="UX/UI AI")
app.include_router(router)
app.include_router(loja.router)
