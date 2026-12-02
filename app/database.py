from functools import lru_cache
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from app.config import mongo_db _name, mongo_uri

@lru_cache
def get_client() -> MongoClient:
    return MongoClient(mongo_uri, serverSelectionTimeoutMS=4000)

def get_db() -> Database:
    return get_client()[mongo_db_name()]

def criar_indices(db: Database) ->None:

    for collection, indexes in {
        "deputados": [
            [("id_deputado", ASCENDING)],
            [("nome", ASCENDING)],
            [("ufNascimento", ASCENDING)],
            [("idLegislaturaInicial", ASCENDING), ("idLegislaturaFinal", ASCENDING)]
        ],

    }.items():
        for index in indexes:
            db[collection].create_index(index)