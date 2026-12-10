from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app import consultas_estatisticas as consultas
from app.database import get_db
from app.schemas import (
    EstatisticaDespesaDeputado, EstatisticaDespesaMes, EstatisticaDespesaPartido,
    EstatisticaFrenteNumerosa, EstatisticaGeneroPartido, EstatisticaPorUF,
    EstatisticaRedeSocial, EstatisticaTopFornecedor,
)

router = APIRouter(prefix="/estatisticas", tags=["Estatísticas"])


@router.get("/deputados-por-uf", response_model=list[EstatisticaPorUF])
def deputados_por_uf(
    base: str = Query("nascimento", pattern="^(nascimento|representacao)$"),
    db: Database = Depends(get_db),
):
    return consultas.deputados_por_uf(db, base)


@router.get("/ranking-despesas", response_model=list[EstatisticaDespesaDeputado])
def ranking_despesas(
    ano: int = Query(2026, ge=2000, le=2030),
    limite: int = Query(10, ge=1, le=100),
    db: Database = Depends(get_db),
):
    return consultas.ranking_despesas(db, ano, limite)


@router.get("/despesas-por-partido", response_model=list[EstatisticaDespesaPartido])
def despesas_por_partido(
    ano: int = Query(2026, ge=2000, le=2030),
    db: Database = Depends(get_db),
):
    return consultas.despesas_por_partido(db, ano)


@router.get("/top-fornecedores", response_model=list[EstatisticaTopFornecedor])
def top_fornecedores(
    ano: int = Query(2026, ge=2000, le=2030),
    limite: int = Query(10, ge=1, le=100),
    db: Database = Depends(get_db),
):
    return consultas.top_fornecedores(db, ano, limite)


@router.get("/despesas-por-mes", response_model=list[EstatisticaDespesaMes])
def despesas_por_mes(
    ano: int = Query(2026, ge=2000, le=2030),
    db: Database = Depends(get_db),
):
    return consultas.despesas_por_mes(db, ano)


@router.get("/redes-sociais", response_model=list[EstatisticaRedeSocial])
def redes_sociais(db: Database = Depends(get_db)):
    return consultas.redes_sociais(db)


@router.get("/bancadas-por-genero", response_model=list[EstatisticaGeneroPartido])
def bancadas_por_genero(db: Database = Depends(get_db)):
    return consultas.bancadas_por_genero(db)


@router.get("/frentes-mais-numerosas", response_model=list[EstatisticaFrenteNumerosa])
def frentes_mais_numerosas(
    limite: int = Query(10, ge=1, le=100),
    db: Database = Depends(get_db),
):
    return consultas.frentes_mais_numerosas(db, limite)
