"""Consulta a API REST v2 da Câmara e gera dados/gabinetes.csv (57ª Legislatura)."""
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"
URL_LISTA = "https://dadosabertos.camara.leg.br/api/v2/deputados?idLegislatura=57&itens=1000"
URL_DETALHE = "https://dadosabertos.camara.leg.br/api/v2/deputados/{}"
HEADERS = {
    "User-Agent": "TP03-Persistencia-UFC/1.0 (academico)",
    "Accept": "application/json",
}

CAMPOS = [
    "id_deputado", "nome", "siglaPartido", "siglaUf",
    "predio", "sala", "andar", "telefone", "email", "situacao",
]


def buscar_json(url: str, tentativas: int = 5) -> dict:
    req = Request(url, headers=HEADERS)
    for tentativa in range(1, tentativas + 1):
        try:
            with urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except HTTPError as e:
            if e.code == 429 or 500 <= e.code < 600:
                retry_after = e.headers.get("Retry-After")
                espera = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** tentativa)
                time.sleep(espera)
                continue
            raise
        except URLError:
            if tentativa == tentativas:
                raise
            time.sleep(2 ** tentativa)
    raise RuntimeError(f"Falha ao consultar {url} após {tentativas} tentativas")


def extrair_gabinete(dep_id: str) -> dict:
    time.sleep(0.35)  # mantém ~3-4 req/s no total com 2 workers
    dados = buscar_json(URL_DETALHE.format(dep_id)).get("dados", {})
    status = dados.get("ultimoStatus") or {}
    gab = status.get("gabinete") or {}
    return {
        "id_deputado": dep_id,
        "nome": gab.get("nome") or status.get("nome") or "",
        "siglaPartido": status.get("siglaPartido") or "",
        "siglaUf": status.get("siglaUf") or "",
        "predio": gab.get("predio") or "",
        "sala": gab.get("sala") or "",
        "andar": gab.get("andar") or "",
        "telefone": gab.get("telefone") or "",
        "email": gab.get("email") or "",
        "situacao": status.get("situacao") or "",
    }


def main() -> None:
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    lista = buscar_json(URL_LISTA).get("dados", [])
    ids_unicos = sorted({str(d["id"]) for d in lista if d.get("id")})
    total = len(ids_unicos)
    print(f"Coletando gabinetes de {total} deputados únicos (leva ~2 min)...")

    registros = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i, registro in enumerate(pool.map(extrair_gabinete, ids_unicos), start=1):
            registros.append(registro)
            if i % 50 == 0 or i == total:
                print(f"  Progresso: {i}/{total} coletados")

    destino = PASTA_DADOS / "gabinetes.csv"
    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";")
        writer.writeheader()
        writer.writerows(registros)

    print(f"Arquivo gerado com sucesso: {destino} ({len(registros)} registros)")


if __name__ == "__main__":
    main()