from datetime import date
from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app import consultas_despesas as consultas
from app.database import get_db
from app.dependencias import PaginacaoParams, validar_faixas
from app.schemas import PaginaDespesas

router = APIRouter(prefix="/despesas", tags=["Despesas"])


@router.get("", response_model=PaginaDespesas)
def listar_despesas(
    fornecedor: str | None = Query(None),
    cnpj_cpf: str | None = Query(None),
    tipo: str | None = Query(None),
    ano: int | None = Query(None, ge=2000, le=2030),
    mes: int | None = Query(None, ge=1, le=12),
    valor_min: float | None = Query(None, allow_inf_nan=False),
    valor_max: float | None = Query(None, allow_inf_nan=False),
    data_inicio: date | None = Query(None),
    data_fim: date | None = Query(None),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    validar_faixas(data_inicio, data_fim, valor_min, valor_max)
    return consultas.listar_despesas(
        db=db, pag=pag, fornecedor=fornecedor, cnpj_cpf=cnpj_cpf, tipo=tipo,
        ano=ano, mes=mes, valor_min=valor_min, valor_max=valor_max,
        data_inicio=data_inicio, data_fim=data_fim,
    )
