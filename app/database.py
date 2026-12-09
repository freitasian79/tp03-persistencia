from functools import lru_cache
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from app.config import mongo_db_name, mongo_uri


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(mongo_uri(), serverSelectionTimeoutMS=4000)


def get_db() -> Database:
    return get_client()[mongo_db_name()]


def criar_indices(db: Database) -> None:
    for collection, indexes in {
        "deputados": [
            [("id_deputado", ASCENDING)],
            [("nome", ASCENDING)],
            [("ufNascimento", ASCENDING), ("siglaSexo", ASCENDING)],
            [("dataNascimento", ASCENDING)],
            [("idLegislaturaInicial", ASCENDING), ("idLegislaturaFinal", ASCENDING)],
        ],
        "gabinetes": [
            [("id_deputado", ASCENDING)],
            [("siglaUf", ASCENDING), ("siglaPartido", ASCENDING)],
        ],
        "ocupacoes": [
            [("id_deputado", ASCENDING)],
            [("anoInicio", ASCENDING)],
        ],
        "despesas": [
            [("id_deputado", ASCENDING), ("ano", ASCENDING), ("mes", ASCENDING)],
            [("tipoDespesa", ASCENDING)],
            [("dataDocumeto", ASCENDING)],
        ],
        "frentes": [
            [("id_frente", ASCENDING)],
            [("deputados_ids", ASCENDING)],
            [("idLegislatura", ASCENDING)],
        ],
    }.items():
        for index in indexes:
            db[collection].create_index(index)