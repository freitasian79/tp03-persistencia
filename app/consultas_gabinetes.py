import re
from pymongo.database import Database

from app.dependencias import PaginacaoParams, montar_pagina


def listar_gabinetes(
    db: Database,
    pag: PaginacaoParams,
    partido: str | None = None,
    uf: str | None = None,
    predio: str | None = None,
    andar: str | None = None,
    situacao: str | None = None,
    situacao_diferente_de: str | None = None,
) -> dict:
    filtro: dict = {}
    if partido:
        filtro["siglaPartido"] = {"$regex": f"^{re.escape(partido.strip())}$", "$options": "i"}
    if uf:
        filtro["siglaUf"] = uf.strip().upper()
    if predio:
        filtro["predio"] = predio.strip()
    if andar:
        filtro["andar"] = andar.strip()
    if situacao:
        filtro["situacao"] = {"$eq": situacao.strip()}
    if situacao_diferente_de:
        filtro.setdefault("situacao", {})["$ne"] = situacao_diferente_de.strip()

    campos_validos = {"nome", "siglaPartido", "siglaUf", "predio", "andar", "situacao", "id_deputado"}
    campo_ordem = pag.ordenar_por if pag.ordenar_por in campos_validos else "nome"
    total = db["gabinetes"].count_documents(filtro)
    cursor = db["gabinetes"].find(filtro).sort(campo_ordem, pag.direcao).skip(pag.skip).limit(pag.limit)
    return montar_pagina(list(cursor), total, pag)
