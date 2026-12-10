from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pymongo.database import Database

from app import consultas_frentes as consultas
from app.database import get_db
from app.dependencias import PaginacaoParams
from app.schemas import FrenteDetalheOut, PaginaFrentes

router = APIRouter(prefix="/frentes", tags=["Frentes"])


@router.get("", response_model=PaginaFrentes)
def listar_frentes(
    titulo: str | None = Query(None),
    legislatura: int | None = Query(None, ge=1),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    return consultas.listar_frentes(db, pag, titulo, legislatura)


@router.get("/{id_frente}", response_model=FrenteDetalheOut)
def detalhar_frente(
    id_frente: str = Path(..., pattern="^[0-9]+$"),
    db: Database = Depends(get_db),
):
    frente = consultas.obter_frente_detalhe(db, id_frente)
    if not frente:
        raise HTTPException(status_code=404, detail=f"Frente {id_frente} não encontrada.")
    return frente
