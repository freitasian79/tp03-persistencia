import re
from pymongo.database import Database

from app.dependencias import PaginacaoParams, montar_pagina


def listar_frentes(
    db: Database,
    pag: PaginacaoParams,
    titulo: str | None = None,
    legislatura: int | None = None,
) -> dict:
    filtro: dict = {}
    if titulo:
        filtro["titulo"] = {"$regex": re.escape(titulo.strip()), "$options": "i"}
    if legislatura is not None:
        filtro["idLegislatura"] = legislatura

    campo_ordem = pag.ordenar_por if pag.ordenar_por in {"titulo", "idLegislatura", "id_frente"} else "titulo"
    total = db["frentes"].count_documents(filtro)
    cursor = db["frentes"].find(filtro).sort(campo_ordem, pag.direcao).skip(pag.skip).limit(pag.limit)
    return montar_pagina(list(cursor), total, pag)


def obter_frente_detalhe(db: Database, id_frente: str) -> dict | None:
    pipeline = [
        {"$match": {"id_frente": id_frente}},
        {"$lookup": {
            "from": "deputados", "localField": "deputados_ids",
            "foreignField": "id_deputado", "as": "membros",
        }},
    ]
    resultado = list(db["frentes"].aggregate(pipeline))
    return resultado[0] if resultado else None
