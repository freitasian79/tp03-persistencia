"""Consulta a API REST v2 da Câmara e gera dados/frentesDetalhes.csv.

Lê os ids das frentes em dados/frentesDeputados.csv e busca o detalhe de cada
uma em /frentes/{id} (situação, contato, palavras-chave, coordenador...).

O arquivo é salvo a cada lote. Se a coleta for interrompida (queda de rede,
Ctrl+C), basta rodar de novo: só as frentes que faltam são consultadas.

Uso:  python -m scripts.gerar_frentes_csv
"""
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"
ARQUIVO_ENTRADA = PASTA_DADOS / "frentesDeputados.csv"
ARQUIVO_SAIDA = PASTA_DADOS / "frentesDetalhes.csv"
URL_DETALHE = "https://dadosabertos.camara.leg.br/api/v2/frentes/{}"
HEADERS = {
    "User-Agent": "TP03-Persistencia-UFC/1.0 (academico)",
    "Accept": "application/json",
}
TAMANHO_LOTE = 100

CAMPOS = [
    "id_frente", "titulo", "idLegislatura", "situacao", "telefone", "email",
    "keywords", "urlWebsite", "urlDocumento",
    "coordenador_id", "coordenador_nome", "coordenador_partido", "coordenador_uf",
]


def buscar_json(url: str, tentativas: int = 5) -> dict:
    req = Request(url, headers=HEADERS)
    for tentativa in range(1, tentativas + 1):
        try:
            with urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except HTTPError as e:
            if e.code == 429 or 500 <= e.code < 600:
                retry_after = e.headers.get("Retry-After")
                espera = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** tentativa)
                time.sleep(espera)
                continue
            raise  # 404 e outros erros definitivos
        except (URLError, OSError, HTTPException, ValueError):
            # Rede instável: timeout, conexão resetada, resposta cortada ou JSON inválido.
            if tentativa == tentativas:
                raise
            time.sleep(2 ** tentativa)
    raise RuntimeError(f"Falha ao consultar {url} após {tentativas} tentativas")


def ler_ids_frentes() -> list[str]:
    ids = set()
    with ARQUIVO_ENTRADA.open(encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f, delimiter=";"):
            valor = (linha.get("id") or "").strip()
            if valor:
                ids.add(valor)
    return sorted(ids, key=int)


def texto(valor) -> str:
    """Converte qualquer valor da API em texto simples para o CSV."""
    if valor is None:
        return ""
    if isinstance(valor, (list, tuple)):
        return ", ".join(str(v).strip() for v in valor if str(v).strip())
    return str(valor).strip()


def extrair_frente(frente_id: str) -> dict:
    time.sleep(0.35)  # ~3-4 req/s no total com 2 workers
    registro = {campo: "" for campo in CAMPOS}
    registro["id_frente"] = frente_id
    try:
        dados = buscar_json(URL_DETALHE.format(frente_id)).get("dados") or {}
    except Exception as erro:  # uma frente com problema não pode derrubar a coleta
        registro["_erro"] = f"{type(erro).__name__}: {erro}"
        return registro

    coord = dados.get("coordenador") or {}
    registro.update({
        "titulo": texto(dados.get("titulo")),
        "idLegislatura": texto(dados.get("idLegislatura")),
        "situacao": texto(dados.get("situacao")),
        "telefone": texto(dados.get("telefone")),
        "email": texto(dados.get("email")),
        "keywords": texto(dados.get("keywords")),
        "urlWebsite": texto(dados.get("urlWebsite")),
        "urlDocumento": texto(dados.get("urlDocumento")),
        "coordenador_id": texto(coord.get("id")),
        "coordenador_nome": texto(coord.get("nome")),
        "coordenador_partido": texto(coord.get("siglaPartido")),
        "coordenador_uf": texto(coord.get("siglaUf")),
    })
    return registro


def carregar_existentes() -> dict[str, dict]:
    """Frentes já coletadas com sucesso (têm título) em execuções anteriores."""
    if not ARQUIVO_SAIDA.exists():
        return {}
    with ARQUIVO_SAIDA.open(encoding="utf-8-sig", newline="") as f:
        return {r["id_frente"]: r for r in csv.DictReader(f, delimiter=";") if r.get("titulo")}


def salvar(registros: dict[str, dict]) -> None:
    ordenados = sorted(registros.values(), key=lambda r: int(r["id_frente"]))
    with ARQUIVO_SAIDA.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(ordenados)


def main() -> None:
    ids = ler_ids_frentes()
    registros = carregar_existentes()
    pendentes = [i for i in ids if i not in registros]
    if registros:
        print(f"Retomando: {len(registros)} frentes já coletadas, {len(pendentes)} pendentes.")
    print(f"Coletando detalhes de {len(pendentes)} frentes (leva alguns minutos)...")

    falhas: list[dict] = []
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for inicio in range(0, len(pendentes), TAMANHO_LOTE):
                lote = pendentes[inicio:inicio + TAMANHO_LOTE]
                for r in pool.map(extrair_frente, lote):
                    registros[r["id_frente"]] = r
                    if "_erro" in r:
                        falhas.append(r)
                salvar(registros)
                print(f"  Progresso: {min(inicio + TAMANHO_LOTE, len(pendentes))}/{len(pendentes)} (arquivo salvo)")
    except KeyboardInterrupt:
        salvar(registros)
        print("\nInterrompido. O que foi coletado ficou salvo; rode de novo para continuar.")
        return

    sem_dados = [r for r in registros.values() if not r.get("titulo")]
    print(f"\nArquivo gerado: {ARQUIVO_SAIDA} ({len(registros)} registros)")
    print(f"Frentes com falha nesta execução: {len(falhas)}")
    for r in falhas[:10]:
        print(f"  - frente {r['id_frente']}: {r['_erro']}")
    if sem_dados:
        print(f"Frentes ainda sem dados: {len(sem_dados)} -> rode o script de novo para tentar outra vez.")

    total = len(ids)
    print("\nColunas preenchidas (quantas frentes têm valor):")
    for campo in CAMPOS[1:]:
        preenchidas = sum(1 for r in registros.values() if r.get(campo))
        print(f"  {campo:<20} {preenchidas:>5} / {total}")


if __name__ == "__main__":
    main()