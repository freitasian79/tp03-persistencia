from app import rotas_deputados, rotas_despesas, rotas_estatisticas, rotas_frentes, rotas_gabinetes, rotas_ocupacoes
import time
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException

from app.config import mongo_db_name
from app.database import get_client, get_db
from app.logging_config import configurar_logging

logger = configurar_logging()

app = FastAPI(
    title="API Câmara dos Deputados",
    description="API REST em FastAPI sobre dados abertos da Câmara dos Deputados armazenados em MongoDB.",
    version="1.0.0",
)

app.include_router(rotas_deputados.router)
app.include_router(rotas_despesas.router)
app.include_router(rotas_estatisticas.router)
app.include_router(rotas_frentes.router)
app.include_router(rotas_gabinetes.router)
app.include_router(rotas_ocupacoes.router)


@app.middleware("http")
async def log_requisicoes(request: Request, call_next):
    inicio = time.perf_counter()
    resposta = await call_next(request)
    duracao_ms = (time.perf_counter() - inicio) * 1000
    logger.info(
        "%s %s -> %d (%.1f ms)",
        request.method,
        request.url.path,
        resposta.status_code,
        duracao_ms,
    )
    return resposta


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"erro": exc.detail, "status": exc.status_code},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "erro": "Parâmetros inválidos na requisição.",
            "detalhes": exc.errors(),
            "status": 422,
        },
    )


@app.exception_handler(PyMongoError)
async def pymongo_exception_handler(request: Request, exc: PyMongoError):
    logger.error("Erro no MongoDB: %s", exc)
    return JSONResponse(
        status_code=503,
        content={
            "erro": "Serviço temporariamente indisponível: falha ao acessar o MongoDB.",
            "status": 503,
        },
    )


@app.get("/", tags=["Sistema"])
def raiz():
    return {
        "api": "API Câmara dos Deputados",
        "versao": "1.0.0",
        "documentacao": "/docs",
        "saude": "/health",
        "rotas_principais": [
            "/deputados",
            "/gabinetes",
            "/ocupacoes",
            "/despesas",
            "/frentes",
            "/estatisticas/deputados-por-uf",
        ],
    }


@app.get("/health", tags=["Sistema"])
def healthcheck():
    client = get_client()
    client.admin.command("ping")
    db = get_db()
    colecoes = ["deputados", "gabinetes", "ocupacoes", "despesas", "frentes"]
    contagens = {col: db[col].count_documents({}) for col in colecoes}
    return {
        "status": "ok",
        "banco": mongo_db_name(),
        "colecoes": contagens,
    }
