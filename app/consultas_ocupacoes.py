import re
from pymongo.database import Database

from app.dependencias import PaginacaoParams, montar_pagina


def listar_ocupacoes(
    db: Database,
    pag: PaginacaoParams,
    cargo: str | None = None,
    entidade: str | None = None,
    uf: str | None = None,
) -> dict:
    filtro: dict = {}
    if cargo:
        filtro["titulo"] = {"$regex": re.escape(cargo.strip()), "$options": "i"}
    if entidade:
        filtro["entidade"] = {"$regex": re.escape(entidade.strip()), "$options": "i"}
    if uf:
        filtro["entidadeUF"] = uf.strip().upper()

    campos_validos = {"titulo", "entidade", "anoInicio", "anoFim", "entidadeUF", "id_deputado"}
    campo_ordem = pag.ordenar_por if pag.ordenar_por in campos_validos else "anoInicio"
    total = db["ocupacoes"].count_documents(filtro)
    cursor = db["ocupacoes"].find(filtro).sort(campo_ordem, pag.direcao).skip(pag.skip).limit(pag.limit)
    return montar_pagina(list(cursor), total, pag)
