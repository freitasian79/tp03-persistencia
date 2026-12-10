import re
from datetime import datetime, time
from pymongo.database import Database
from app.dependencias import PaginacaoParams, montar_pagina

CAMPOS_ORDENACAO_DEPUTADOS = {
    "nome",
    "id_deputado",
    "ufNascimento",
    "dataNascimento",
    "idLegislaturaInicial",
    "idLegislaturaFinal",
}


def _converter_data(valor: str | None, fim_dia: bool = False) -> datetime | None:
    if not valor:
        return None
    dt = datetime.strptime(valor, "%Y-%m-%d")
    return datetime.combine(dt.date(), time.max if fim_dia else time.min)


def listar_deputados(
    db: Database,
    pag: PaginacaoParams,
    nome: str | None = None,
    uf: str | None = None,
    sexo: str | None = None,
    legislatura: int | None = None,
    nascido_de: str | None = None,
    nascido_ate: str | None = None,
    com_website: bool | None = None,
    com_rede_social: bool | None = None,
    ids: list[str] | None = None,
    partido: str | None = None,
) -> dict:
    filtro: dict = {}

    if nome:
        padrao = re.escape(nome.strip())
        filtro["$or"] = [
            {"nome": {"$regex": padrao, "$options": "i"}},
            {"nomeCivil": {"$regex": padrao, "$options": "i"}},
        ]

    if uf:
        filtro["ufNascimento"] = uf.strip().upper()

    if sexo:
        filtro["siglaSexo"] = sexo.strip().upper()

    if legislatura is not None:
        filtro["idLegislaturaInicial"] = {"$lte": legislatura}
        filtro["idLegislaturaFinal"] = {"$gte": legislatura}

    if nascido_de or nascido_ate:
        faixa: dict = {}
        if nascido_de:
            faixa["$gte"] = _converter_data(nascido_de, fim_dia=False)
        if nascido_ate:
            faixa["$lte"] = _converter_data(nascido_ate, fim_dia=True)
        filtro["dataNascimento"] = faixa

    if com_website is True:
        filtro["urlWebsite"] = {"$ne": None}
    elif com_website is False:
        filtro["urlWebsite"] = None

    if com_rede_social is True:
        filtro["urlRedeSocial.0"] = {"$exists": True}
    elif com_rede_social is False:
        filtro["urlRedeSocial"] = {"$size": 0}

    if partido:
        filtro_partido = {"siglaPartido": {"$regex": f"^{re.escape(partido.strip())}$", "$options": "i"}}
        ids_partido = db["gabinetes"].distinct("id_deputado", filtro_partido)
        filtro["id_deputado"] = {"$in": [i for i in ids_partido if ids is None or i in ids]}
    elif ids:
        filtro["id_deputado"] = {"$in": ids}

    campo_ordem = pag.ordenar_por if pag.ordenar_por in CAMPOS_ORDENACAO_DEPUTADOS else "nome"

    total = db["deputados"].count_documents(filtro)
    cursor = (
        db["deputados"]
        .find(filtro)
        .sort(campo_ordem, pag.direcao)
        .skip(pag.skip)
        .limit(pag.limit)
    )
    return montar_pagina(list(cursor), total, pag)


def existe_deputado(db: Database, id_deputado: str) -> bool:
    return db["deputados"].find_one({"id_deputado": id_deputado}, {"_id": 1}) is not None


def obter_deputado_detalhe(db: Database, id_deputado: str, limite_despesas: int = 20) -> dict | None:
    pipeline = [
        {"$match": {"id_deputado": id_deputado}},
        {
            "$lookup": {
                "from": "gabinetes",
                "localField": "id_deputado",
                "foreignField": "id_deputado",
                "as": "gabinete_lista",
            }
        },
        {
            "$lookup": {
                "from": "ocupacoes",
                "let": {"dep_id": "$id_deputado"},
                "pipeline": [
                    {"$match": {"$expr": {"$eq": ["$id_deputado", "$$dep_id"]}}},
                    {"$sort": {"anoInicio": -1}},
                ],
                "as": "ocupacoes",
            }
        },
        {
            "$lookup": {
                "from": "frentes",
                "let": {"dep_id": "$id_deputado"},
                "pipeline": [
                    {"$match": {"$expr": {"$in": ["$$dep_id", "$deputados_ids"]}}},
                    {"$sort": {"idLegislatura": -1, "titulo": 1}},
                ],
                "as": "frentes",
            }
        },
        {
            "$lookup": {
                "from": "despesas",
                "let": {"dep_id": "$id_deputado"},
                "pipeline": [
                    {"$match": {"$expr": {"$eq": ["$id_deputado", "$$dep_id"]}}},
                    {"$sort": {"ano": -1, "mes": -1, "dataDocumento": -1}},
                    {"$limit": limite_despesas},
                ],
                "as": "despesas",
            }
        },
        {
            "$addFields": {
                "gabinete": {"$arrayElemAt": ["$gabinete_lista", 0]},
            }
        },
        {"$project": {"gabinete_lista": 0}},
    ]
    resultado = list(db["deputados"].aggregate(pipeline))
    return resultado[0] if resultado else None


def listar_gabinete_deputado(db: Database, id_deputado: str) -> dict | None:
    return db["gabinetes"].find_one({"id_deputado": id_deputado})


def listar_ocupacoes_deputado(db: Database, id_deputado: str, pag: PaginacaoParams) -> dict:
    filtro = {"id_deputado": id_deputado}
    campo_ordem = pag.ordenar_por if pag.ordenar_por in {"anoInicio", "anoFim", "titulo"} else "anoInicio"
    total = db["ocupacoes"].count_documents(filtro)
    cursor = (
        db["ocupacoes"]
        .find(filtro)
        .sort(campo_ordem, pag.direcao)
        .skip(pag.skip)
        .limit(pag.limit)
    )
    return montar_pagina(list(cursor), total, pag)


def listar_frentes_deputado(db: Database, id_deputado: str, pag: PaginacaoParams) -> dict:
    filtro = {"deputados_ids": id_deputado}
    campo_ordem = pag.ordenar_por if pag.ordenar_por in {"titulo", "idLegislatura"} else "titulo"
    total = db["frentes"].count_documents(filtro)
    cursor = (
        db["frentes"]
        .find(filtro)
        .sort(campo_ordem, pag.direcao)
        .skip(pag.skip)
        .limit(pag.limit)
    )
    return montar_pagina(list(cursor), total, pag)


def listar_despesas_deputado(
    db: Database,
    id_deputado: str,
    pag: PaginacaoParams,
    ano: int | None = None,
    mes: int | None = None,
    tipo_despesa: str | None = None,
    valor_min: float | None = None,
    valor_max: float | None = None,
) -> dict:
    filtro: dict = {"id_deputado": id_deputado}

    if ano is not None:
        filtro["ano"] = ano
    if mes is not None:
        filtro["mes"] = mes
    if tipo_despesa:
        filtro["tipoDespesa"] = {"$regex": re.escape(tipo_despesa.strip()), "$options": "i"}

    if valor_min is not None or valor_max is not None:
        faixa: dict = {}
        if valor_min is not None:
            faixa["$gte"] = valor_min
        if valor_max is not None:
            faixa["$lte"] = valor_max
        filtro["valorLiquido"] = faixa

    campos_validos = {"valorLiquido", "valorDocumento", "dataDocumento", "ano", "mes"}
    campo_ordem = pag.ordenar_por if pag.ordenar_por in campos_validos else "dataDocumento"

    total = db["despesas"].count_documents(filtro)
    cursor = (
        db["despesas"]
        .find(filtro)
        .sort(campo_ordem, pag.direcao)
        .skip(pag.skip)
        .limit(pag.limit)
    )
    return montar_pagina(list(cursor), total, pag)


def comparar_deputados(db: Database, ids: list[str], ano: int = 2026) -> dict:
    deputados_docs = list(db["deputados"].find({"id_deputado": {"$in": ids}}))
    mapa_dep = {d["id_deputado"]: d for d in deputados_docs}

    gabinetes_docs = list(db["gabinetes"].find({"id_deputado": {"$in": ids}}))
    mapa_gab = {g["id_deputado"]: g for g in gabinetes_docs}

    despesas_agg = list(
        db["despesas"].aggregate(
            [
                {"$match": {"id_deputado": {"$in": ids}, "ano": ano}},
                {
                    "$group": {
                        "_id": {"id_deputado": "$id_deputado", "tipo": "$tipoDespesa"},
                        "subtotal": {"$sum": "$valorLiquido"},
                        "notas": {"$sum": 1},
                    }
                },
                {"$sort": {"subtotal": -1}},
                {
                    "$group": {
                        "_id": "$_id.id_deputado",
                        "total_gasto": {"$sum": "$subtotal"},
                        "quantidade_notas": {"$sum": "$notas"},
                        "principal_categoria": {"$first": "$_id.tipo"},
                        "valor_principal": {"$first": "$subtotal"},
                    }
                },
            ]
        )
    )
    mapa_desp = {d["_id"]: d for d in despesas_agg}

    ocupacoes_agg = list(
        db["ocupacoes"].aggregate(
            [
                {"$match": {"id_deputado": {"$in": ids}}},
                {"$group": {"_id": "$id_deputado", "total": {"$sum": 1}}},
            ]
        )
    )
    mapa_ocup = {o["_id"]: o["total"] for o in ocupacoes_agg}

    frentes_docs = list(
        db["frentes"].find(
            {"deputados_ids": {"$in": ids}},
            {"_id": 0, "id_frente": 1, "titulo": 1, "idLegislatura": 1, "deputados_ids": 1},
        )
    )

    ids_presentes = [i for i in ids if i in mapa_dep]
    set_ids = set(ids_presentes)
    frentes_em_comum = []
    frentes_por_dep: dict[str, list[dict]] = {i: [] for i in ids_presentes}

    for f in frentes_docs:
        membros_set = set(f.get("deputados_ids", []))
        resumo = {
            "id_frente": f["id_frente"],
            "titulo": f["titulo"],
            "idLegislatura": f.get("idLegislatura"),
        }
        if set_ids and set_ids.issubset(membros_set):
            frentes_em_comum.append(resumo)
        for dep_id in ids_presentes:
            if dep_id in membros_set:
                frentes_por_dep[dep_id].append(resumo)

    lista_comparados = []
    for dep_id in ids_presentes:
        dep = mapa_dep[dep_id]
        gab = mapa_gab.get(dep_id, {})
        desp = mapa_desp.get(dep_id, {})

        total_gasto = round(float(desp.get("total_gasto", 0.0)), 2)
        qtd_notas = int(desp.get("quantidade_notas", 0))
        ticket_medio = round(total_gasto / qtd_notas, 2) if qtd_notas > 0 else 0.0

        ini = dep.get("idLegislaturaInicial")
        fim = dep.get("idLegislaturaFinal")
        total_leg = (fim - ini + 1) if (ini is not None and fim is not None and fim >= ini) else 0

        frentes_dep = frentes_por_dep.get(dep_id, [])

        lista_comparados.append(
            {
                "id_deputado": dep_id,
                "nome": dep["nome"],
                "ufNascimento": dep.get("ufNascimento"),
                "siglaSexo": dep.get("siglaSexo"),
                "dataNascimento": dep.get("dataNascimento"),
                "partido_atual": gab.get("siglaPartido"),
                "uf_representacao": gab.get("siglaUf"),
                "situacao": gab.get("situacao"),
                "total_legislaturas": total_leg,
                "total_redes_sociais": len(dep.get("urlRedeSocial") or []),
                "total_gasto": total_gasto,
                "quantidade_notas": qtd_notas,
                "ticket_medio": ticket_medio,
                "principal_categoria_despesa": desp.get("principal_categoria"),
                "valor_principal_categoria": round(float(desp.get("valor_principal", 0.0)), 2),
                "total_frentes": len(frentes_dep),
                "frentes": frentes_dep[:10],
                "total_ocupacoes": mapa_ocup.get(dep_id, 0),
            }
        )

    return {
        "ano_referencia": ano,
        "total_comparados": len(lista_comparados),
        "frentes_em_comum": frentes_em_comum,
        "deputados": lista_comparados,
    }
