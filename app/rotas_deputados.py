from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app import consultas_deputados as consultas
from app.database import get_db
from app.dependencias import PaginacaoParams, validar_id_deputado
from app.schemas import DeputadoDetalheOut, PaginaDeputados

router = APIRouter(prefix="/deputados", tags=["Deputados"])


@router.get("", response_model=PaginaDeputados)
def listar_deputados(
    nome: str | None = Query(None, description="Busca parcial por nome"),
    uf: str | None = Query(None, min_length=2, max_length=2, description="UF (ex: CE, SP)"),
    sexo: str | None = Query(None, pattern="^(M|F|m|f)$"),
    legislatura: int | None = Query(None, ge=1),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    return consultas.listar_deputados(
        db=db,
        pag=pag,
        nome=nome,
        uf=uf,
        sexo=sexo,
        legislatura=legislatura,
    )


@router.get("/{id_deputado}", response_model=DeputadoDetalheOut)
def detalhar_deputado(
    id_deputado: str = Depends(validar_id_deputado),
    limite_despesas: int = Query(20, ge=1, le=100),
    db: Database = Depends(get_db),
):
    deputado = consultas.obter_deputado_detalhe(db, id_deputado, limite_despesas=limite_despesas)
    if not deputado:
        raise HTTPException(status_code=404, detail=f"Deputado {id_deputado} não encontrado.")
    return deputado