"""Compara explain() sem e com índice em uma cópia temporária da coleção despesas."""
import argparse
import json
from datetime import date, datetime, time
from pathlib import Path
from uuid import uuid4

from pymongo.database import Database

from app.database import get_db

PASTA_RELATORIOS = Path(__file__).resolve().parents[1] / "relatorios"


def etapas_plano(plano: dict) -> list[str]:
    etapas = set()
    for chave, valor in plano.items():
        if chave == "stage":
            etapas.add(valor)
        elif isinstance(valor, dict):
            etapas.update(etapas_plano(valor))
        elif isinstance(valor, list):
            for item in valor:
                if isinstance(item, dict):
                    etapas.update(etapas_plano(item))
    return sorted(etapas)


def resumir_explain(resultado: dict) -> dict:
    estatisticas = resultado["executionStats"]
    return {
        "etapas": etapas_plano(resultado["queryPlanner"]["winningPlan"]),
        "documentos_retornados": estatisticas["nReturned"],
        "documentos_examinados": estatisticas["totalDocsExamined"],
        "chaves_examinadas": estatisticas["totalKeysExamined"],
        "tempo_ms": estatisticas["executionTimeMillis"],
    }


def comparar_indices(db: Database, inicio: date, fim: date) -> dict:
    if inicio > fim:
        raise ValueError("A data inicial deve ser anterior ou igual à data final")
    colecao = db[f"explain_despesas_{uuid4().hex}"]
    consulta = {"dataDocumento": {
        "$gte": datetime.combine(inicio, time.min), "$lte": datetime.combine(fim, time.max),
    }}
    try:
        registros = list(db["despesas"].find({}, {"dataDocumento": 1}))
        if not registros:
            raise ValueError("Importe as despesas antes de executar a comparação")
        colecao.insert_many(registros)
        comando = {"find": colecao.name, "filter": consulta}
        antes = db.command("explain", comando, verbosity="executionStats")
        colecao.create_index("dataDocumento")
        depois = db.command("explain", comando, verbosity="executionStats")
        return {
            "colecao_origem": "despesas", "documentos_copiados": len(registros),
            "consulta": consulta, "indice": "dataDocumento_1",
            "sem_indice": resumir_explain(antes), "com_indice": resumir_explain(depois),
            "explain_sem_indice": antes, "explain_com_indice": depois,
        }
    finally:
        colecao.drop()


def main() -> None:
    p = argparse.ArgumentParser(description="Comparar consulta por data sem alterar os índices originais")
    p.add_argument("--inicio", type=date.fromisoformat, default=date(2026, 1, 1))
    p.add_argument("--fim", type=date.fromisoformat, default=date(2026, 1, 31))
    p.add_argument("--saida", type=Path, default=PASTA_RELATORIOS / "explain_indices.json")
    args = p.parse_args()
    if args.inicio > args.fim:
        p.error("A data inicial deve ser anterior ou igual à data final")
    resultado = comparar_indices(get_db(), args.inicio, args.fim)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in resultado.items() if not k.startswith("explain_")},
                     ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
