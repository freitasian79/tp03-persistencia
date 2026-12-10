"""Importa os conjuntos CSV/ZIP da Câmara dos Deputados para o MongoDB em lotes.

Exemplos:
    python -m scripts.importar_dados
    python -m scripts.importar_dados --colecao deputados
    python -m scripts.importar_dados --colecao despesas --limite 100
"""
import argparse
import csv
import logging
import zipfile
from collections import Counter
from contextlib import ExitStack
from io import TextIOWrapper
from pathlib import Path

from pymongo import ReplaceOne
from pymongo.database import Database

from app.database import criar_indices, get_db
from scripts.camara_transformacao import (
    ARQUIVOS,
    COLUNAS,
    TRANSFORMAR,
    campo,
    inteiro,
    texto,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("importar_camara")
PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"


def localizar_arquivo(pasta: Path, colecao: str) -> Path:
    prefixo = ARQUIVOS[colecao]
    for nome in (f"{prefixo}.csv", f"{prefixo}.zip"):
        arquivo = pasta / nome
        if arquivo.is_file():
            return arquivo
    raise FileNotFoundError(
        f"Arquivo de {colecao} não encontrado em {pasta}. "
        f"Coloque {prefixo}.csv ou {prefixo}.zip nessa pasta."
    )


def escolher_csv(nomes: list[str], prefixo: str) -> str:
    arquivos = [n for n in nomes if n.lower().endswith(".csv")]
    candidatos = [n for n in arquivos if Path(n).name.lower().startswith(prefixo.lower())]
    if candidatos:
        return sorted(candidatos)[0]
    raise ValueError(f"Não existe CSV com prefixo {prefixo} dentro do ZIP")


def carregar_detalhes_frentes(pasta: Path) -> dict[str, dict]:
    arquivo = pasta / "frentesDetalhes.csv"
    campos = {
        "id_frente", "situacao", "telefone", "email", "urlDocumento",
        "coordenador_id", "coordenador_nome", "coordenador_partido", "coordenador_uf",
    }
    with arquivo.open(encoding="utf-8-sig", newline="") as entrada:
        leitor = csv.DictReader(entrada, delimiter=";")
        faltando = campos - set(leitor.fieldnames or [])
        if faltando:
            raise ValueError(f"Colunas ausentes em {arquivo.name}: {', '.join(sorted(faltando))}")
        return {campo(linha, "id_frente"): linha for linha in leitor}


def importar_frentes(
    db: Database,
    leitor: csv.DictReader,
    nome_csv: str,
    detalhes: dict[str, dict],
    ids_deputados: set[str],
    limite: int = 0,
    tamanho_lote: int = 1000,
) -> dict:
    """Consolida as linhas de frentesDeputados.csv em 1 documento por frente (N:N)."""
    frentes: dict[str, dict] = {}
    membros_por_frente: dict[str, set[str]] = {}
    ignorados = 0
    orfaos = 0
    duplicatas = 0

    for linha in leitor:
        id_frente = texto(campo(linha, "id"))
        titulo = texto(campo(linha, "titulo"))
        if not id_frente or not titulo:
            ignorados += 1
            continue

        if id_frente not in frentes:
            frentes[id_frente] = {
                "_id": f"frente_{id_frente}",
                "id_frente": id_frente,
                "titulo": titulo,
                "idLegislatura": inteiro(campo(linha, "deputado_.idLegislatura")),
                "situacao": None,
                "telefone": None,
                "email": None,
                "urlDocumento": None,
                "coordenador": None,
                "deputados_ids": [],
            }
            membros_por_frente[id_frente] = set()

        id_dep = texto(campo(linha, "deputado_.id"))
        if id_dep not in ids_deputados:
            orfaos += 1
        elif id_dep in membros_por_frente[id_frente]:
            duplicatas += 1
        else:
            membros_por_frente[id_frente].add(id_dep)

    for id_frente, doc in frentes.items():
        doc["deputados_ids"] = sorted(membros_por_frente[id_frente])
        if id_frente not in detalhes:
            raise ValueError(f"Detalhes não encontrados para a frente {id_frente}")
        detalhe = detalhes[id_frente]
        for nome in ("situacao", "telefone", "email", "urlDocumento"):
            doc[nome] = texto(campo(detalhe, nome))
        coordenador_id = texto(campo(detalhe, "coordenador_id"))
        if coordenador_id and coordenador_id not in ids_deputados:
            orfaos += 1
            coordenador_id = None
        doc["coordenador"] = {
            "id_deputado": coordenador_id,
            "nome": texto(campo(detalhe, "coordenador_nome")),
            "siglaPartido": texto(campo(detalhe, "coordenador_partido")),
            "siglaUf": texto(campo(detalhe, "coordenador_uf")),
        }

    registros = list(frentes.values())
    if limite:
        registros = registros[:limite]

    ops = []
    for reg in registros:
        ops.append(ReplaceOne({"_id": reg["_id"]}, reg, upsert=True))
        if len(ops) >= tamanho_lote:
            db["frentes"].bulk_write(ops, ordered=False)
            ops.clear()
    if ops:
        db["frentes"].bulk_write(ops, ordered=False)

    logger.info(
        "frentes: %d frentes consolidadas, %d linhas ignoradas, %d referências órfãs, %d membros repetidos",
        len(registros), ignorados, orfaos, duplicatas,
    )
    return {
        "colecao": "frentes",
        "registros_processados": len(registros),
        "linhas_ignoradas": ignorados,
        "referencias_orfas": orfaos,
        "duplicatas_descartadas": duplicatas,
        "csv": nome_csv,
    }


def importar_colecao(
    db: Database,
    colecao: str,
    arquivo: Path,
    limite: int = 0,
    tamanho_lote: int = 1000,
) -> dict:
    if colecao not in COLUNAS:
        raise ValueError(f"Coleção não suportada: {colecao}")
    if limite < 0 or tamanho_lote < 1:
        raise ValueError("Limite deve ser >= 0; lote deve ser >= 1")

    ids_deputados = set(db["deputados"].distinct("id_deputado")) if colecao != "deputados" else set()
    if colecao != "deputados" and not ids_deputados:
        raise ValueError("Importe a coleção deputados antes das coleções relacionadas")

    with ExitStack() as stack:
        if zipfile.is_zipfile(arquivo):
            z = stack.enter_context(zipfile.ZipFile(arquivo))
            nome_csv = escolher_csv(z.namelist(), ARQUIVOS[colecao])
            binario = stack.enter_context(z.open(nome_csv))
        elif arquivo.suffix.lower() == ".csv":
            nome_csv = arquivo.name
            binario = stack.enter_context(arquivo.open("rb"))
        else:
            raise ValueError("Informe CSV ou ZIP")

        texto_io = stack.enter_context(TextIOWrapper(binario, encoding="utf-8-sig", newline=""))
        leitor = csv.DictReader(texto_io, delimiter=";")
        faltando = COLUNAS[colecao] - set(leitor.fieldnames or [])
        if faltando:
            raise ValueError(f"Colunas ausentes em {nome_csv}: {', '.join(sorted(faltando))}")

        if colecao == "frentes":
            return importar_frentes(
                db,
                leitor,
                nome_csv,
                carregar_detalhes_frentes(arquivo.parent),
                ids_deputados,
                limite=limite,
                tamanho_lote=tamanho_lote,
            )

        ops, total, ignorados = [], 0, 0
        chaves = set()
        motivos = Counter()
        duplicatas = 0
        orfaos = 0
        for linha in leitor:
            try:
                registro = TRANSFORMAR[colecao](linha)
            except ValueError as erro:
                ignorados += 1
                motivos[str(erro)] += 1
                continue

            if colecao != "deputados" and registro["id_deputado"] not in ids_deputados:
                orfaos += 1
                ignorados += 1
                motivos["Deputado inexistente"] += 1
                continue
            if registro["_id"] in chaves:
                duplicatas += 1
                ignorados += 1
                motivos["Registro duplicado"] += 1
                continue
            chaves.add(registro["_id"])

            ops.append(ReplaceOne({"_id": registro["_id"]}, registro, upsert=True))
            total += 1

            if len(ops) >= tamanho_lote:
                db[colecao].bulk_write(ops, ordered=False)
                ops.clear()

            if limite and total >= limite:
                break

        if ops:
            db[colecao].bulk_write(ops, ordered=False)

    logger.info("%s: %d registros processados, %d linhas ignoradas", colecao, total, ignorados)
    for motivo, quantidade in motivos.items():
        logger.info("%s: %s (%d)", colecao, motivo, quantidade)
    return {
        "colecao": colecao,
        "registros_processados": total,
        "linhas_ignoradas": ignorados,
        "referencias_orfas": orfaos,
        "duplicatas_descartadas": duplicatas,
        "motivos_descartes": dict(motivos),
        "csv": nome_csv,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Importar CSV/ZIP da Câmara para MongoDB local/Atlas")
    p.add_argument("--pasta", type=Path, default=PASTA_DADOS)
    p.add_argument("--colecao", choices=["todas", *ARQUIVOS], default="todas")
    p.add_argument("--limite", type=int, default=0, help="0 importa tudo")
    p.add_argument("--lote", type=int, default=1000)
    args = p.parse_args()

    escolhidas = list(ARQUIVOS) if args.colecao == "todas" else [args.colecao]
    db = get_db()
    db.client.admin.command("ping")

    for nome in escolhidas:
        arquivo = localizar_arquivo(args.pasta, nome)
        resultado = importar_colecao(db, nome, arquivo, limite=args.limite, tamanho_lote=args.lote)
        print(resultado)

    criar_indices(db)
    print("Importação finalizada e índices criados.")


if __name__ == "__main__":
    main()
