from pymongo.database import Database


def deputados_por_uf(db: Database, base: str = "nascimento") -> list[dict]:
    colecao = "deputados" if base == "nascimento" else "gabinetes"
    campo = "ufNascimento" if base == "nascimento" else "siglaUf"
    pipeline = [
        {"$match": {campo: {"$nin": [None, ""]}}},
        {"$group": {"_id": f"${campo}", "total_deputados": {"$sum": 1}}},
        {"$sort": {"total_deputados": -1, "_id": 1}},
        {"$project": {"_id": 0, "uf": "$_id", "total_deputados": 1}},
    ]
    return list(db[colecao].aggregate(pipeline))


def ranking_despesas(db: Database, ano: int = 2026, limite: int = 10) -> list[dict]:
    pipeline = [
        {"$match": {"ano": ano}},
        {"$group": {
            "_id": "$id_deputado", "total_gasto": {"$sum": "$valorLiquido"},
            "quantidade_notas": {"$sum": 1}, "ticket_medio": {"$avg": "$valorLiquido"},
        }},
        {"$sort": {"total_gasto": -1, "_id": 1}},
        {"$limit": limite},
        {"$lookup": {
            "from": "deputados", "localField": "_id", "foreignField": "id_deputado", "as": "deputado",
        }},
        {"$lookup": {
            "from": "gabinetes", "localField": "_id", "foreignField": "id_deputado", "as": "gabinete",
        }},
        {"$project": {
            "_id": 0, "id_deputado": "$_id", "nome": {"$arrayElemAt": ["$deputado.nome", 0]},
            "partido": {"$arrayElemAt": ["$gabinete.siglaPartido", 0]},
            "uf": {"$arrayElemAt": ["$gabinete.siglaUf", 0]},
            "total_gasto": {"$round": ["$total_gasto", 2]}, "quantidade_notas": 1,
            "ticket_medio": {"$round": ["$ticket_medio", 2]},
        }},
    ]
    return list(db["despesas"].aggregate(pipeline))


def despesas_por_partido(db: Database, ano: int = 2026) -> list[dict]:
    pipeline = [
        {"$match": {"ano": ano}},
        {"$group": {
            "_id": "$id_deputado", "total_gasto": {"$sum": "$valorLiquido"}, "notas": {"$sum": 1},
        }},
        {"$lookup": {
            "from": "gabinetes", "localField": "_id", "foreignField": "id_deputado", "as": "gabinete",
        }},
        {"$unwind": {"path": "$gabinete", "preserveNullAndEmptyArrays": True}},
        {"$group": {
            "_id": {"$ifNull": ["$gabinete.siglaPartido", "NÃO INFORMADO"]},
            "total_gasto": {"$sum": "$total_gasto"}, "quantidade_notas": {"$sum": "$notas"},
            "deputados_com_despesa": {"$sum": 1},
        }},
        {"$sort": {"total_gasto": -1, "_id": 1}},
        {"$project": {
            "_id": 0, "partido": "$_id", "total_gasto": {"$round": ["$total_gasto", 2]},
            "quantidade_notas": 1, "deputados_com_despesa": 1,
            "media_por_deputado": {"$round": [{"$divide": ["$total_gasto", "$deputados_com_despesa"]}, 2]},
        }},
    ]
    return list(db["despesas"].aggregate(pipeline))


def top_fornecedores(db: Database, ano: int = 2026, limite: int = 10) -> list[dict]:
    pipeline = [
        {"$match": {"ano": ano, "cnpjCpfFornecedor": {"$nin": [None, ""]}}},
        {"$group": {
            "_id": "$cnpjCpfFornecedor", "fornecedor": {"$first": "$nomeFornecedor"},
            "total_recebido": {"$sum": "$valorLiquido"}, "quantidade_notas": {"$sum": 1},
            "deputados": {"$addToSet": "$id_deputado"},
        }},
        {"$sort": {"total_recebido": -1, "_id": 1}},
        {"$limit": limite},
        {"$project": {
            "_id": 0, "cnpj_cpf": "$_id", "fornecedor": 1,
            "total_recebido": {"$round": ["$total_recebido", 2]}, "quantidade_notas": 1,
            "deputados_atendidos": {"$size": "$deputados"},
        }},
    ]
    return list(db["despesas"].aggregate(pipeline))


def despesas_por_mes(db: Database, ano: int = 2026) -> list[dict]:
    pipeline = [
        {"$match": {"ano": ano}},
        {"$group": {
            "_id": {"ano": "$ano", "mes": "$mes"},
            "valor_bruto": {"$sum": "$valorDocumento"}, "valor_liquido": {"$sum": "$valorLiquido"},
            "quantidade_notas": {"$sum": 1},
        }},
        {"$sort": {"_id.ano": 1, "_id.mes": 1}},
        {"$project": {
            "_id": 0, "ano": "$_id.ano", "mes": "$_id.mes",
            "valor_bruto": {"$round": ["$valor_bruto", 2]},
            "valor_liquido": {"$round": ["$valor_liquido", 2]}, "quantidade_notas": 1,
        }},
    ]
    return list(db["despesas"].aggregate(pipeline))


def redes_sociais(db: Database) -> list[dict]:
    plataformas = [
        ("Facebook", r"(^|[/.])facebook\.com(/|$)"),
        ("Instagram", r"(^|[/.])instagram\.com(/|$)"),
        ("Twitter/X", r"(^|[/.])(twitter|x)\.com(/|$)"),
        ("YouTube", r"(^|[/.])(youtube\.com|youtu\.be)(/|$)"),
        ("LinkedIn", r"(^|[/.])linkedin\.com(/|$)"),
        ("TikTok", r"(^|[/.])tiktok\.com(/|$)"),
    ]
    pipeline = [
        {"$unwind": "$urlRedeSocial"},
        {"$group": {
            "_id": {"$switch": {
                "branches": [
                    {"case": {"$regexMatch": {"input": "$urlRedeSocial", "regex": padrao, "options": "i"}},
                     "then": nome}
                    for nome, padrao in plataformas
                ],
                "default": "Outras",
            }},
            "total_perfis": {"$sum": 1},
        }},
        {"$sort": {"total_perfis": -1, "_id": 1}},
        {"$project": {"_id": 0, "plataforma": "$_id", "total_perfis": 1}},
    ]
    return list(db["deputados"].aggregate(pipeline))


def bancadas_por_genero(db: Database) -> list[dict]:
    pipeline = [
        {"$lookup": {
            "from": "deputados", "localField": "id_deputado", "foreignField": "id_deputado", "as": "deputado",
        }},
        {"$unwind": "$deputado"},
        {"$group": {
            "_id": {"partido": {"$ifNull": ["$siglaPartido", "NÃO INFORMADO"]},
                    "sexo": {"$ifNull": ["$deputado.siglaSexo", "NÃO INFORMADO"]}},
            "total_deputados": {"$sum": 1},
        }},
        {"$sort": {"_id.partido": 1, "_id.sexo": 1}},
        {"$project": {
            "_id": 0, "partido": "$_id.partido", "sexo": "$_id.sexo", "total_deputados": 1,
        }},
    ]
    return list(db["gabinetes"].aggregate(pipeline))


def frentes_mais_numerosas(db: Database, limite: int = 10) -> list[dict]:
    pipeline = [
        {"$project": {
            "_id": 0, "id_frente": 1, "titulo": 1, "idLegislatura": 1,
            "total_membros": {"$size": {"$ifNull": ["$deputados_ids", []]}},
        }},
        {"$sort": {"total_membros": -1, "id_frente": 1}},
        {"$limit": limite},
    ]
    return list(db["frentes"].aggregate(pipeline))
