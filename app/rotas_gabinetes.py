from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app import consultas_gabinetes as consultas
from app.database import get_db
from app.dependencias import PaginacaoParams
from app.schemas import PaginaGabinetes

router = APIRouter(prefix="/gabinetes", tags=["Gabinetes"])


@router.get("", response_model=PaginaGabinetes)
def listar_gabinetes(
    partido: str | None = Query(None),
    uf: str | None = Query(None, min_length=2, max_length=2),
    predio: str | None = Query(None),
    andar: str | None = Query(None),
    situacao: str | None = Query(None),
    situacao_diferente_de: str | None = Query(None),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    return consultas.listar_gabinetes(db, pag, partido, uf, predio, andar, situacao, situacao_diferente_de)
