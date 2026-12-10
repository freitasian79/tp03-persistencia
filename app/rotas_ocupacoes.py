from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app import consultas_ocupacoes as consultas
from app.database import get_db
from app.dependencias import PaginacaoOcupacoesParams, PaginacaoParams
from app.schemas import PaginaOcupacoes

router = APIRouter(prefix="/ocupacoes", tags=["Ocupações"])


@router.get("", response_model=PaginaOcupacoes)
def listar_ocupacoes(
    cargo: str | None = Query(None),
    entidade: str | None = Query(None),
    uf: str | None = Query(None, min_length=2, max_length=2),
    pag: PaginacaoParams = Depends(PaginacaoOcupacoesParams),
    db: Database = Depends(get_db),
):
    return consultas.listar_ocupacoes(db, pag, cargo, entidade, uf)
