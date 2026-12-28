from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import banco, telas
from app.services.ai.base import IAIndisponivel

app = FastAPI(title="UX/UI AI")
# Só aceita o front (porta 8081) no próprio computador ou na rede local.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+"
        r"|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+):8081"
    ),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Usuario-Id"],
)


@app.exception_handler(IAIndisponivel)
def ia_indisponivel(_: Request, erro: IAIndisponivel) -> JSONResponse:
    return JSONResponse({"detail": str(erro)}, status_code=503)


app.include_router(banco.router)
app.include_router(telas.router)
