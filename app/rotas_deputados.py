from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app import consultas_deputados as consultas
from app.database import get_db
from app.dependencias import PaginacaoOcupacoesParams, PaginacaoParams, validar_faixas, validar_id_deputado
from app.schemas import (
    ComparativoDeputadosOut, DeputadoDetalheOut, GabineteOut,
    PaginaDeputados, PaginaDespesas, PaginaFrentes, PaginaOcupacoes,
)

router = APIRouter(prefix="/deputados", tags=["Deputados"])


@router.get("", response_model=PaginaDeputados)
def listar_deputados(
    nome: str | None = Query(None, description="Busca parcial por nome"),
    uf: str | None = Query(None, min_length=2, max_length=2, description="UF (ex: CE, SP)"),
    sexo: str | None = Query(None, pattern="^(M|F|m|f)$"),
    legislatura: int | None = Query(None, ge=1),
    partido: str | None = Query(None),
    nascimento_de: date | None = Query(None),
    nascimento_ate: date | None = Query(None),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    if nascimento_de and nascimento_ate and nascimento_de > nascimento_ate:
        raise HTTPException(status_code=422, detail="A data inicial deve ser anterior ou igual à data final.")
    return consultas.listar_deputados(
        db=db,
        pag=pag,
        nome=nome,
        uf=uf,
        sexo=sexo,
        legislatura=legislatura,
        partido=partido,
        nascido_de=nascimento_de.isoformat() if nascimento_de else None,
        nascido_ate=nascimento_ate.isoformat() if nascimento_ate else None,
    )


@router.get("/comparar", response_model=ComparativoDeputadosOut)
def comparar_deputados(
    ids: list[str] = Query(..., min_length=2, max_length=5, description="De 2 a 5 IDs de deputados"),
    ano: int = Query(2026, ge=2000, le=2030, description="Ano de referência das despesas"),
    db: Database = Depends(get_db),
):
    if len(set(ids)) != len(ids):
        raise HTTPException(status_code=422, detail="Informe IDs de deputados distintos.")
    for dep_id in ids:
        if not dep_id.isdigit():
            raise HTTPException(status_code=422, detail=f"ID inválido: {dep_id}")

    resultado = consultas.comparar_deputados(db=db, ids=ids, ano=ano)
    if resultado["total_comparados"] == 0:
        raise HTTPException(status_code=404, detail="Nenhum deputado encontrado para os IDs informados.")
    return resultado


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


def _verificar_deputado(db: Database, id_deputado: str) -> None:
    if not consultas.existe_deputado(db, id_deputado):
        raise HTTPException(status_code=404, detail=f"Deputado {id_deputado} não encontrado.")


@router.get("/{id_deputado}/gabinete", response_model=GabineteOut)
def obter_gabinete_deputado(
    id_deputado: str = Depends(validar_id_deputado),
    db: Database = Depends(get_db),
):
    _verificar_deputado(db, id_deputado)
    gabinete = consultas.listar_gabinete_deputado(db, id_deputado)
    if not gabinete:
        raise HTTPException(status_code=404, detail=f"Gabinete do deputado {id_deputado} não encontrado.")
    return gabinete


@router.get("/{id_deputado}/ocupacoes", response_model=PaginaOcupacoes)
def listar_ocupacoes_deputado(
    id_deputado: str = Depends(validar_id_deputado),
    pag: PaginacaoParams = Depends(PaginacaoOcupacoesParams),
    db: Database = Depends(get_db),
):
    _verificar_deputado(db, id_deputado)
    return consultas.listar_ocupacoes_deputado(db, id_deputado, pag)


@router.get("/{id_deputado}/frentes", response_model=PaginaFrentes)
def listar_frentes_deputado(
    id_deputado: str = Depends(validar_id_deputado),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    _verificar_deputado(db, id_deputado)
    return consultas.listar_frentes_deputado(db, id_deputado, pag)


@router.get("/{id_deputado}/despesas", response_model=PaginaDespesas)
def listar_despesas_deputado(
    id_deputado: str = Depends(validar_id_deputado),
    ano: int | None = Query(None, ge=2000, le=2030),
    mes: int | None = Query(None, ge=1, le=12),
    tipo: str | None = Query(None),
    data_inicio: date | None = Query(None),
    data_fim: date | None = Query(None),
    valor_min: float | None = Query(None, allow_inf_nan=False),
    valor_max: float | None = Query(None, allow_inf_nan=False),
    pag: PaginacaoParams = Depends(),
    db: Database = Depends(get_db),
):
    validar_faixas(data_inicio, data_fim, valor_min, valor_max)
    _verificar_deputado(db, id_deputado)
    return consultas.listar_despesas_deputado(
        db=db, id_deputado=id_deputado, pag=pag, ano=ano, mes=mes, tipo_despesa=tipo,
        valor_min=valor_min, valor_max=valor_max, data_inicio=data_inicio, data_fim=data_fim,
    )
