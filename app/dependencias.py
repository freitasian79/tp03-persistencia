import math
from fastapi import HTTPException, Path, Query
from pymongo import ASCENDING, DESCENDING


class PaginacaoParams:
    def __init__(
        self,
        pagina: int = Query(1, ge=1),
        tamanho: int = Query(20, ge=1, le=100),
        ordenar_por: str | None = Query(None),
        ordem: str = Query("asc", pattern="^(asc|desc)$"),
    ):
        self.pagina = pagina
        self.tamanho = tamanho
        self.skip = (pagina - 1) * tamanho
        self.limit = tamanho
        self.ordenar_por = ordenar_por
        self.direcao = ASCENDING if ordem == "asc" else DESCENDING


class PaginacaoOcupacoesParams(PaginacaoParams):
    def __init__(
        self,
        pagina: int = Query(1, ge=1),
        tamanho: int = Query(20, ge=1, le=100),
        ordenar_por: str | None = Query(None),
        ordem: str = Query("desc", pattern="^(asc|desc)$"),
    ):
        super().__init__(pagina, tamanho, ordenar_por, ordem)


def validar_id_deputado(id_deputado: str = Path(...)) -> str:
    if not id_deputado.isdigit():
        raise HTTPException(
            status_code=422,
            detail="O id_deputado deve conter apenas dígitos numéricos.",
        )
    return id_deputado


def montar_pagina(itens: list, total: int, pag: PaginacaoParams) -> dict:
    total_paginas = math.ceil(total / pag.tamanho) if total > 0 else 0
    return {
        "total": total,
        "pagina": pag.pagina,
        "tamanho": pag.tamanho,
        "total_paginas": total_paginas,
        "itens": itens,
    }
