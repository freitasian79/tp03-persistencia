"""Gera quatro gráficos PNG e um relatório HTML a partir das agregações do MongoDB."""
import argparse
import json
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from pymongo.database import Database

from app import consultas_estatisticas as consultas
from app.database import get_db

PASTA_RELATORIOS = Path(__file__).resolve().parents[1] / "relatorios"
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def moeda(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def salvar_grafico(fig, caminho: Path) -> None:
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)


def eixo_monetario(ax, horizontal: bool = False) -> None:
    formato = FuncFormatter(lambda valor, posicao: f"{valor / 1_000_000:.1f}".replace(".", ","))
    if horizontal:
        ax.xaxis.set_major_formatter(formato)
        ax.set_xlabel("R$ milhões")
        ax.grid(axis="x", alpha=0.2)
    else:
        ax.yaxis.set_major_formatter(formato)
        ax.set_ylabel("R$ milhões")
        ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)


def sem_dados(ax) -> None:
    ax.text(0.5, 0.5, "Sem dados para o período selecionado", ha="center", va="center", transform=ax.transAxes)
    ax.set_axis_off()


def gerar_relatorio(db: Database, saida: Path, ano: int = 2026, limite: int = 10) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    meses = consultas.despesas_por_mes(db, ano)
    partidos = consultas.despesas_por_partido(db, ano)
    fornecedores = consultas.top_fornecedores(db, ano, limite)
    bancadas = consultas.bancadas_por_genero(db)
    total = round(sum(m["valor_liquido"] for m in meses), 2)
    quantidade = sum(m["quantidade_notas"] for m in meses)
    secoes = []

    fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    if meses:
        x = [m["mes"] for m in meses]
        ax.plot(x, [m["valor_bruto"] for m in meses], marker="o", label="Valor bruto", color="#94a3b8")
        ax.plot(x, [m["valor_liquido"] for m in meses], marker="o", label="Valor líquido", color="#2563eb")
        ax.set_xticks(x, [MESES[m - 1] for m in x])
        ax.set_xlabel("Competência")
        eixo_monetario(ax)
        ax.legend()
        maior = max(meses, key=lambda m: m["valor_liquido"])
        leitura = (f"A base contém {len(meses)} meses de {ano}. O maior valor líquido é de "
                   f"{MESES[maior['mes'] - 1]}, com {moeda(maior['valor_liquido'])}. Meses ausentes não são estimados.")
    else:
        sem_dados(ax)
        leitura = "Sem dados de despesas para o ano selecionado."
    ax.set_title(f"Despesas por mês — {ano}")
    salvar_grafico(fig, saida / "despesas_por_mes.png")
    secoes.append(("Despesas por mês", "despesas_por_mes.png", leitura))

    fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    principais = partidos[:limite]
    if principais:
        ax.barh([p["partido"] for p in principais][::-1], [p["total_gasto"] for p in principais][::-1], color="#2563eb")
        eixo_monetario(ax, horizontal=True)
        leitura = (f"{partidos[0]['partido']} lidera o total, com {moeda(partidos[0]['total_gasto'])}. "
                   f"O gráfico mostra até {limite} partidos. O partido é o registrado no gabinete da base, "
                   "sem reconstruir mudanças partidárias ao longo do tempo. A média da API considera deputados com despesas.")
    else:
        sem_dados(ax)
        leitura = "Sem dados de despesas por partido para o ano selecionado."
    ax.set_title(f"Gasto líquido por partido — {ano}")
    salvar_grafico(fig, saida / "despesas_por_partido.png")
    secoes.append(("Gasto por partido", "despesas_por_partido.png", leitura))

    fig, ax = plt.subplots(figsize=(11, 6), layout="constrained")
    if fornecedores:
        nomes = [(f["fornecedor"] or f["cnpj_cpf"]) for f in fornecedores]
        rotulos = [n if len(n) <= 48 else n[:45] + "…" for n in nomes]
        ax.barh(rotulos[::-1], [f["total_recebido"] for f in fornecedores][::-1], color="#0f766e")
        eixo_monetario(ax, horizontal=True)
        leitura = (f"O primeiro fornecedor é {nomes[0]}, com {moeda(fornecedores[0]['total_recebido'])} "
                   f"e {fornecedores[0]['deputados_atendidos']} deputados atendidos. "
                   "O agrupamento usa CPF/CNPJ; registros sem esse identificador não entram neste ranking.")
    else:
        sem_dados(ax)
        leitura = "Sem fornecedores identificados para o ano selecionado."
    ax.set_title(f"Principais fornecedores por valor líquido — {ano}")
    salvar_grafico(fig, saida / "top_fornecedores.png")
    secoes.append(("Principais fornecedores", "top_fornecedores.png", leitura))

    totais_partido: dict[str, int] = {}
    for b in bancadas:
        totais_partido[b["partido"]] = totais_partido.get(b["partido"], 0) + b["total_deputados"]
    ordem_partidos = sorted(totais_partido, key=lambda p: (-totais_partido[p], p), reverse=True)
    fig, ax = plt.subplots(figsize=(10, max(5, len(ordem_partidos) * 0.32)), layout="constrained")
    if bancadas:
        acumulados = [0] * len(ordem_partidos)
        for sexo, cor in [("F", "#2563eb"), ("M", "#f59e0b"), ("NÃO INFORMADO", "#94a3b8")]:
            valores = [sum(b["total_deputados"] for b in bancadas if b["partido"] == p and b["sexo"] == sexo)
                       for p in ordem_partidos]
            if any(valores):
                ax.barh(ordem_partidos, valores, left=acumulados, label=sexo, color=cor)
                acumulados = [a + v for a, v in zip(acumulados, valores)]
        ax.set_xlabel("Deputados com gabinete na base")
        ax.legend(title="siglaSexo")
        ax.grid(axis="x", alpha=0.2)
        ax.set_axisbelow(True)
        total_bancadas = sum(b["total_deputados"] for b in bancadas)
        feminino = sum(b["total_deputados"] for b in bancadas if b["sexo"] == "F")
        percentual = f"{feminino / total_bancadas:.1%}".replace(".", ",")
        leitura = (f"Dos {total_bancadas} deputados com gabinete, {feminino} têm siglaSexo F "
                   f"({percentual}). O recorte inclui os gabinetes da 57ª legislatura, "
                   "inclusive suplência, e independe do ano das despesas.")
    else:
        sem_dados(ax)
        leitura = "Sem dados de gabinetes relacionados a deputados."
    ax.set_title("Distribuição de gênero por partido")
    salvar_grafico(fig, saida / "bancadas_por_genero.png")
    secoes.append(("Bancadas por gênero", "bancadas_por_genero.png", leitura))

    dados = {
        "ano": ano, "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_gasto": total, "quantidade_notas": quantidade,
        "despesas_por_mes": meses, "despesas_por_partido": partidos,
        "top_fornecedores": fornecedores, "bancadas_por_genero": bancadas,
    }
    conteudo = "\n".join(
        f'<section><h2>{escape(titulo)}</h2><p>{escape(texto)}</p>'
        f'<img src="{imagem}" alt="{escape(titulo)}"></section>'
        for titulo, imagem, texto in secoes
    )
    quantidade_formatada = f"{quantidade:,}".replace(",", ".")
    html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Relatório Câmara — {ano}</title><style>
body {{font:16px/1.6 system-ui,sans-serif;background:#f1f5f9;color:#0f172a;margin:0}}
main {{max-width:1100px;margin:auto;padding:32px 20px}} header,section {{background:white;padding:24px;margin-bottom:24px;border-radius:10px}}
h1,h2 {{line-height:1.2}} img {{width:100%;height:auto}} small {{color:#475569}}
</style></head><body><main><header><h1>Despesas e representação parlamentar — {ano}</h1>
<p><strong>{moeda(total)}</strong> de valor líquido em {quantidade_formatada} registros de despesas.</p>
<p>Fonte: dados abertos da Câmara dos Deputados, CSVs versionados neste projeto. Valores mensais por competência.
A quantidade de notas conta registros: uma mesma nota pode estar desdobrada em várias linhas.</p>
<small>Gerado em {escape(dados['gerado_em'])}. Os gráficos refletem apenas os dados disponíveis na base.</small></header>
{conteudo}</main></body></html>"""
    (saida / "relatorio.html").write_text(html, encoding="utf-8")
    (saida / "dados_relatorio.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dados


def main() -> None:
    p = argparse.ArgumentParser(description="Gerar gráficos e relatório HTML da Câmara")
    p.add_argument("--ano", type=int, default=2026)
    p.add_argument("--limite", type=int, default=10)
    p.add_argument("--saida", type=Path, default=PASTA_RELATORIOS)
    args = p.parse_args()
    if not 1 <= args.limite <= 100:
        p.error("O limite deve estar entre 1 e 100")
    dados = gerar_relatorio(get_db(), args.saida, args.ano, args.limite)
    print(f"Relatório gerado em {args.saida / 'relatorio.html'}: {moeda(dados['total_gasto'])}")


if __name__ == "__main__":
    main()
