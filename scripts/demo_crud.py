"""Demonstra os métodos do PyMongo em uma coleção temporária, sem alterar os dados importados."""
import argparse
import json
from pathlib import Path
from uuid import uuid4

from pymongo.database import Database

from app.database import get_db

PASTA_RELATORIOS = Path(__file__).resolve().parents[1] / "relatorios"


def executar_demo(db: Database) -> dict:
    colecao = db[f"demo_crud_{uuid4().hex}"]
    try:
        primeiro = colecao.insert_one({"_id": "demo_1", "valorLiquido": 100.0, "situacao": "pendente"})
        varios = colecao.insert_many([
            {"_id": "demo_2", "valorLiquido": 200.0, "situacao": "pendente"},
            {"_id": "demo_3", "valorLiquido": 300.0, "situacao": "pendente"},
        ])
        encontrado = colecao.find_one({"_id": primeiro.inserted_id})
        atualizado = colecao.update_one({"_id": "demo_1"}, {"$set": {"situacao": "conferida"}})
        atualizados = colecao.update_many({"valorLiquido": {"$gte": 200}}, {"$set": {"situacao": "conferida"}})
        consulta = {"valorLiquido": {"$gt": 100, "$lt": 300}}
        encontrados = list(colecao.find(consulta).sort("valorLiquido", -1).skip(0).limit(2))
        removido = colecao.delete_one({"_id": "demo_1"})
        removidos = colecao.delete_many({"situacao": "conferida"})
        return {
            "colecao_temporaria": colecao.name,
            "insert_one": primeiro.inserted_id,
            "insert_many": varios.inserted_ids,
            "find_one": encontrado,
            "update_one": atualizado.modified_count,
            "update_many": atualizados.modified_count,
            "consulta_find": consulta,
            "find": encontrados,
            "delete_one": removido.deleted_count,
            "delete_many": removidos.deleted_count,
            "registros_restantes": colecao.count_documents({}),
        }
    finally:
        colecao.drop()


def main() -> None:
    p = argparse.ArgumentParser(description="Demonstrar CRUD em uma coleção temporária")
    p.add_argument("--saida", type=Path, default=PASTA_RELATORIOS / "demo_crud.json")
    args = p.parse_args()
    resultado = executar_demo(get_db())
    resultado["colecao_removida"] = True
    conteudo = json.dumps(resultado, ensure_ascii=False, indent=2)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(conteudo + "\n", encoding="utf-8")
    print(conteudo)


if __name__ == "__main__":
    main()
