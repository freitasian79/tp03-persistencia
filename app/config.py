import os
from dotenv import load_dotenv

load_dotenv()

def mongo_uri() ->str:
    return os.getenv("MONGODB_URI", "mongodb://localhost:27017")

def mongo_db_name()->str:
    return os.getenv("MONGODB_DB", "camara_deputados")