"""
Transformação dos layouts de CSV da Câmara dos Deputados.
"""
from datetime import datetime

AUSENTES = {"", "NULO", "NULL", "NONE", "NA", "N/A"}

COLUNAS = {
    "deputados": {
        "uri", "nome", "idLegislaturaInicial", "idLegislaturaFinal",
        "nomeCivil", "siglaSexo", "dataNascimento", "ufNascimento",
        "municipioNascimento",
    },
}

ARQUIVOS = {
    "deputados": "deputados",
}


def campo(linha: dict, chave: str) -> str | None:
    v = str(linha.get(chave, "") or "").strip()
    return None if v.upper() in AUSENTES else v


def inteiro(valor: str | None) -> int | None:
    try:
        return int(valor) if valor is not None else None
    except (ValueError, TypeError):
        return None


def data_iso(valor: str | None) -> str | None:
    if not valor:
        return None
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor, formato).date().isoformat()
        except ValueError:
            continue
    return None


def extrair_id_uri(uri: str | None) -> str | None:
    if not uri:
        return None
    parte_final = uri.rstrip("/").split("/")[-1].strip()
    return parte_final or None


def lista_urls(valor: str | None) -> list[str]:
    if not valor:
        return []
    return [item.strip() for item in valor.split(",") if item.strip()]


def identificador(*partes: str | None) -> str:
    if not all(partes):
        raise ValueError("Linha sem identificadores mínimos")
    return "camara_" + "_".join(partes)


def transformar_deputado(r: dict) -> dict:
    c = lambda k: campo(r, k)
    uri = c("uri")
    id_dep = extrair_id_uri(uri)
    return {
        "_id": identificador(id_dep),
        "id_deputado": id_dep,
        "origem": "camara",
        "uri": uri,
        "nome": c("nome") or "NÃO INFORMADO",
        "nomeCivil": c("nomeCivil") or "NÃO INFORMADO",
        "idLegislaturaInicial": inteiro(c("idLegislaturaInicial")),
        "idLegislaturaFinal": inteiro(c("idLegislaturaFinal")),
        "siglaSexo": c("siglaSexo"),
        "urlRedeSocial": lista_urls(c("urlRedeSocial")),
        "urlWebsite": c("urlWebsite"),
        "dataNascimento": data_iso(c("dataNascimento")),
        "dataFalecimento": data_iso(c("dataFalecimento")),
        "ufNascimento": c("ufNascimento"),
        "municipioNascimento": c("municipioNascimento"),
    }


TRANSFORMAR = {
    "deputados": transformar_deputado,
}