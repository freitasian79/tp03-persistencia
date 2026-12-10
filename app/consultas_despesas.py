import re
from datetime import date, datetime, time
from pymongo.database import Database

from app.dependencias import PaginacaoParams, montar_pagina


def listar_despesas(
    db: Database,
    pag: PaginacaoParams,
    id_deputado: str | None = None,
    fornecedor: str | None = None,
    cnpj_cpf: str | None = None,
    tipo: str | None = None,
    ano: int | None = None,
    mes: int | None = None,
    valor_min: float | None = None,
    valor_max: float | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> dict:
    filtro: dict = {}
    if id_deputado:
        filtro["id_deputado"] = id_deputado
    if fornecedor:
        filtro["nomeFornecedor"] = {"$regex": re.escape(fornecedor.strip()), "$options": "i"}
    if cnpj_cpf:
        filtro["cnpjCpfFornecedor"] = cnpj_cpf.strip()
    if tipo:
        filtro["tipoDespesa"] = {"$regex": re.escape(tipo.strip()), "$options": "i"}
    if ano is not None:
        filtro["ano"] = ano
    if mes is not None:
        filtro["mes"] = mes

    faixas = []
    if valor_min is not None or valor_max is not None:
        valores: dict = {}
        if valor_min is not None:
            valores["$gte"] = valor_min
        if valor_max is not None:
            valores["$lte"] = valor_max
        faixas.append({"valorLiquido": valores})
    if data_inicio is not None or data_fim is not None:
        datas: dict = {}
        if data_inicio is not None:
            datas["$gte"] = datetime.combine(data_inicio, time.min)
        if data_fim is not None:
            datas["$lte"] = datetime.combine(data_fim, time.max)
        faixas.append({"dataDocumento": datas})
    if faixas:
        filtro["$and"] = faixas

    campos_validos = {"valorLiquido", "valorDocumento", "dataDocumento", "ano", "mes", "nomeFornecedor"}
    campo_ordem = pag.ordenar_por if pag.ordenar_por in campos_validos else "dataDocumento"
    total = db["despesas"].count_documents(filtro)
    cursor = db["despesas"].find(filtro).sort(campo_ordem, pag.direcao).skip(pag.skip).limit(pag.limit)
    return montar_pagina(list(cursor), total, pag)
