"""Funções de limpeza e transformação dos CSVs da Câmara dos Deputados."""
import math
import hashlib
import re

AUSENTES = {"", "NA", "N/A", "NULL", "NONE", "#NULO#", "-1", "-3"}

ARQUIVOS = {
    "deputados": "deputados",
    "gabinetes": "gabinetes",
    "ocupacoes": "deputadosOcupacoes",
    "despesas": "Ano-2026",
    "frentes": "frentesDeputados",
}

COLUNAS = {
    "deputados": {
        "uri", "nome", "idLegislaturaInicial", "idLegislaturaFinal",
        "nomeCivil", "cpf", "siglaSexo", "urlRedeSocial", "urlWebsite",
        "dataNascimento", "dataFalecimento", "ufNascimento", "municipioNascimento",
    },
    "gabinetes": {
        "id_deputado", "nome", "predio", "sala", "andar",
        "telefone", "email", "situacao",
    },
    "ocupacoes": {
        "id", "uri", "titulo", "entidade", "entidadeUF",
        "entidadePais", "anoInicio", "anoFim",
    },
    "despesas": {
        "ideCadastro", "numAno", "numMes", "txtDescricao",
        "txtFornecedor", "txtCNPJCPF", "vlrDocumento", "vlrLiquido",
        "datEmissao", "urlDocumento", "ideDocumento",
    },
    "frentes": {
        "id", "uri", "titulo", "deputado_.id", "deputado_.idLegislatura",
    },
}


def campo(linha: dict, nome: str) -> str:
    return (linha.get(nome) or "").strip()


def texto(valor: str | None) -> str | None:
    if not valor:
        return None
    limpo = valor.strip()
    return None if limpo.upper() in AUSENTES else limpo


def inteiro(valor: str | None) -> int | None:
    limpo = texto(valor)
    if limpo is None:
        return None
    try:
        return int(float(limpo))
    except ValueError, OverflowError:
        return None


def decimal(valor: str | None) -> float:
    limpo = texto(valor)

    if limpo is None:
        return 0.0

    try:
        val = float(limpo.replace(",", "."))
        return val if math.isfinite(val) else 0.0

    except (ValueError, OverflowError):
        return 0.0
 

def data_iso(valor: str | None) -> str | None:
    limpo = texto(valor)
    if limpo is None:
        return None
    parte_data = limpo.split("T")[0]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", parte_data):
        return parte_data
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", parte_data)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return None


def extrair_id_uri(uri: str | None) -> str | None:
    limpo = texto(uri)
    if not limpo:
        return None
    m = re.search(r"/(\d+)/?$", limpo)
    return m.group(1) if m else None


def transformar_redes_sociais(valor: str | None) -> list[str]:
    limpo = texto(valor)
    if not limpo:
        return []
    return [item.strip() for item in re.split(r"[,;\s]+", limpo) if item.strip()]


def hash_curto(*partes: str | None) -> str:
    base = "|".join(p or "" for p in partes)
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]


def transformar_deputado(linha: dict) -> dict:
    uri = texto(campo(linha, "uri"))
    id_dep = extrair_id_uri(uri)
    nome = texto(campo(linha, "nome"))
    if not id_dep or not nome:
        raise ValueError("Deputado sem id ou nome válido")

    return {
        "_id": f"camara_{id_dep}",
        "id_deputado": id_dep,
        "uri": uri,
        "nome": nome,
        "idLegislaturaInicial": inteiro(campo(linha, "idLegislaturaInicial")),
        "idLegislaturaFinal": inteiro(campo(linha, "idLegislaturaFinal")),
        "nomeCivil": texto(campo(linha, "nomeCivil")),
        "cpf": texto(campo(linha, "cpf")),
        "siglaSexo": texto(campo(linha, "siglaSexo")),
        "urlRedeSocial": transformar_redes_sociais(campo(linha, "urlRedeSocial")),
        "urlWebsite": texto(campo(linha, "urlWebsite")),
        "dataNascimento": data_iso(campo(linha, "dataNascimento")),
        "dataFalecimento": data_iso(campo(linha, "dataFalecimento")),
        "ufNascimento": texto(campo(linha, "ufNascimento")),
        "municipioNascimento": texto(campo(linha, "municipioNascimento")),
    }


def transformar_gabinete(linha: dict) -> dict:
    id_dep = texto(campo(linha, "id_deputado"))
    if not id_dep:
        raise ValueError("Gabinete sem id_deputado")

    return {
        "_id": f"gab_{id_dep}",
        "id_deputado": id_dep,
        "nome": texto(campo(linha, "nome")),
        "siglaPartido": texto(campo(linha, "siglaPartido")),
        "siglaUf": texto(campo(linha, "siglaUf")),
        "predio": texto(campo(linha, "predio")),
        "sala": texto(campo(linha, "sala")),
        "andar": texto(campo(linha, "andar")),
        "telefone": texto(campo(linha, "telefone")),
        "email": texto(campo(linha, "email")),
        "situacao": texto(campo(linha, "situacao")),
    }


def transformar_ocupacao(linha: dict) -> dict:
    id_dep = texto(campo(linha, "id")) or extrair_id_uri(campo(linha, "uri"))
    if not id_dep:
        raise ValueError("Ocupação sem id de deputado")

    titulo = texto(campo(linha, "titulo"))
    entidade = texto(campo(linha, "entidade"))
    ano_ini = inteiro(campo(linha, "anoInicio"))
    ano_fim = inteiro(campo(linha, "anoFim"))
    chave = hash_curto(id_dep, titulo, entidade, str(ano_ini), str(ano_fim))

    return {
        "_id": f"ocup_{id_dep}_{chave}",
        "id_deputado": id_dep,
        "titulo": titulo,
        "entidade": entidade,
        "entidadeUF": texto(campo(linha, "entidadeUF")),
        "entidadePais": texto(campo(linha, "entidadePais")),
        "anoInicio": ano_ini,
        "anoFim": ano_fim,
        "tipoAtividade": None,
    }


def transformar_despesa(linha: dict) -> dict:
    id_dep = texto(campo(linha, "ideCadastro"))
    if not id_dep:
        raise ValueError("Despesa institucional sem ideCadastro")

    ide_doc = texto(campo(linha, "ideDocumento"))
    num_doc = texto(campo(linha, "txtNumero"))
    data_emissao = data_iso(campo(linha, "datEmissao"))
    vlr_liq = decimal(campo(linha, "vlrLiquido"))
    chave_doc = ide_doc or hash_curto(id_dep, num_doc, data_emissao, str(vlr_liq))

    return {
        "_id": f"desp_{chave_doc}",
        "id_deputado": id_dep,
        "ano": inteiro(campo(linha, "numAno")) or 2026,
        "mes": inteiro(campo(linha, "numMes")) or 1,
        "tipoDespesa": texto(campo(linha, "txtDescricao")) or "NÃO INFORMADA",
        "nomeFornecedor": texto(campo(linha, "txtFornecedor")),
        "cnpjCpfFornecedor": texto(campo(linha, "txtCNPJCPF")),
        "valorDocumento": decimal(campo(linha, "vlrDocumento")),
        "valorLiquido": vlr_liq,
        "dataDocumento": data_emissao,
        "urlDocumento": texto(campo(linha, "urlDocumento")),
    }


TRANSFORMAR = {
    "deputados": transformar_deputado,
    "gabinetes": transformar_gabinete,
    "ocupacoes": transformar_ocupacao,
    "despesas": transformar_despesa,
}