"""
Reclamações do Consumidor.gov.br: quais setores e empresas resolvem melhor
e quanto tempo levam para responder.

O que faz:
1. Lê os 12 arquivos mensais (zip com CSV) da pasta dados/ em pedaços,
   confere cada um e guarda só as colunas usadas num banco SQLite
   (dados/reclamacoes.sqlite, recriado a cada execução).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Gera os gráficos em graficos/.
4. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html.

Como rodar:  python -I analise.py
"""
import html
import json
import sqlite3
import sys
import textwrap
import unicodedata
import zipfile
from pathlib import Path
from string import Template

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"
BANCO = DADOS / "reclamacoes.sqlite"

# 12 meses completos mais recentes publicados (data de finalização)
MESES_ARQUIVOS = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
                  "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]

# coluna no CSV -> coluna no banco. A partir de out/2026 o arquivo mudou de
# layout (cabeçalho em minúsculas sem acento, data dd/mm/aaaa e "Sim"/"Não");
# por isso os nomes são comparados depois de normalizados.
COLUNAS = {
    "uf": "uf",
    "faixa_etaria": "faixa_etaria",
    "data_finalizacao": "data_finalizacao",
    "tempo_resposta": "tempo_resposta",
    "nome_fantasia": "empresa",
    "segmento_de_mercado": "segmento",
    "grupo_problema": "grupo_problema",
    "problema": "problema",
    "respondida": "respondida",
    "avaliacao_reclamacao": "avaliacao",
    "nota_do_consumidor": "nota",
}
SIM_NAO = {"Sim": "S", "Não": "N"}
# mesmo segmento escrito de dois jeitos nos dois layouts
SEGMENTOS = {"Agua e Saneamento": "Água e Saneamento"}
# empresas renomeadas no meio do período; o nome novo cita o antigo
EMPRESAS = {
    # Cartões Itaú: o próprio nome diz que hoje é o Banco Itaú Unibanco; junta nos dois
    "Cartões Itaú": "Banco Itaú Unibanco",
    "Cartões Itaú (atual Itaú Unibanco Holding S.A)": "Banco Itaú Unibanco",
    "Cartões Itaú (atual Banco Itaú Unibanco)": "Banco Itaú Unibanco",
    "Parati Financeira": "meutudo (Antiga Parati Financeira)",
    "Hipercard": "Hipercard (desativada - atual Banco Itaú Unibanco)",
    "Hipercard (desativada - atual Itaú Unibanco Holding S.A)":
        "Hipercard (desativada - atual Banco Itaú Unibanco)",
}


def limpar_texto(serie):
    """Padroniza o travessão: no layout antigo ele virou '?', no novo é '–'.
    Também tira espaços invisíveis (zero-width)."""
    return (serie.str.replace("​", "", regex=False)
                 .str.replace("–", "-", regex=False)
                 .str.replace(" ? ", " - ", regex=False)
                 .str.replace(r"\s{2,}", " ", regex=True))


def normalizar(nome):
    """'Avaliação Reclamação' -> 'avaliacao_reclamacao'."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return "_".join(sem_acento.strip().lower().split())


AVALIACOES = {"Resolvida", "Não Resolvida", "Não Avaliada"}

AZUL = "#257de0"
AZUL_ESCURO = "#1757ac"
CINZA = "#9aa5b1"
TEXTO = "#222222"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b0b8c1",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
    "text.color": TEXTO,
    "axes.labelcolor": "#444444",
    "xtick.color": "#444444",
    "ytick.color": "#444444",
})


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def inteiro(valor):
    return br(int(valor), 0)


def milhares(valor):
    if valor >= 1e6:
        return br(valor / 1e6, 2) + " mi"
    return br(valor / 1e3, 0) + " mil"


def rotulo_mes(mes):
    ano, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]}/{ano[2:]}"


def quebrar(texto, largura=34):
    return "\n".join(textwrap.wrap(texto, largura))


def curto(texto, limite=48):
    return texto if len(texto) <= limite else texto[:limite - 1].rstrip(" ,/(") + "…"


# ---------- 1. dados ----------

def abrir_csv(mes):
    """Abre o CSV do mês: solto em dados/ ou dentro do zip publicado.
    (O zip de maio/2026 traz um .7z dentro; esse mês precisa ser extraído antes.)"""
    solto = DADOS / f"finalizadas_{mes}.csv"
    if solto.exists():
        return open(solto, "rb")
    compactado = DADOS / f"finalizadas_{mes}.zip"
    if compactado.exists():
        arquivo = zipfile.ZipFile(compactado)
        csvs = [n for n in arquivo.namelist() if n.lower().endswith(".csv")]
        if csvs:
            return arquivo.open(csvs[0])
    raise SystemExit(f"Não achei o CSV de {mes} em dados/ (nem solto, nem dentro do zip).\n"
                     "Veja a parte 'Como rodar' do README.")


def carregar_banco():
    BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(BANCO)
    print("Conferência dos dados (um arquivo por mês)")
    for mes in MESES_ARQUIVOS:
        linhas = fora_do_mes = resp_sem_tempo = avaliada_sem_nota = avaliacao_fora = tempo_negativo = 0
        with abrir_csv(mes) as f:
            pedacos = pd.read_csv(f, sep=";", encoding="utf-8-sig", dtype=str,
                                  keep_default_na=False, usecols=lambda c: normalizar(c) in COLUNAS,
                                  chunksize=200_000)
            for df in pedacos:
                df = df.rename(columns=lambda c: COLUNAS[normalizar(c)])
                for col in df.columns:
                    df[col] = df[col].str.strip()
                df["respondida"] = df["respondida"].replace(SIM_NAO)
                for col in ("segmento", "empresa", "problema"):
                    df[col] = limpar_texto(df[col])
                # "C?obrança ... obra? para": o "?" no meio da palavra era espaço invisível
                df["problema"] = df["problema"].str.replace("?", "", regex=False)
                df["segmento"] = df["segmento"].replace(SEGMENTOS)
                df["empresa"] = df["empresa"].replace(EMPRESAS)
                barra = df["data_finalizacao"].str.contains("/")
                df.loc[barra, "data_finalizacao"] = pd.to_datetime(
                    df.loc[barra, "data_finalizacao"], format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
                df["tempo_resposta"] = pd.to_numeric(df["tempo_resposta"], errors="coerce").astype("Int64")
                negativos = df["tempo_resposta"] < 0
                tempo_negativo += int(negativos.sum())
                df.loc[negativos, "tempo_resposta"] = pd.NA  # tempo negativo é erro de registro
                df["nota"] = pd.to_numeric(df["nota"], errors="coerce").astype("Int64")
                df["mes"] = df["data_finalizacao"].str[:7]

                linhas += len(df)
                fora_do_mes += int((df["mes"] != mes).sum())
                resp_sem_tempo += int(((df["respondida"] == "S") & df["tempo_resposta"].isna()).sum())
                avaliada_sem_nota += int(((df["avaliacao"] != "Não Avaliada") & df["nota"].isna()).sum())
                avaliacao_fora += int((~df["avaliacao"].isin(AVALIACOES)).sum())
                df.to_sql("reclamacoes", con, index=False, if_exists="append")
        print(f"  {mes}: {inteiro(linhas)} linhas, {fora_do_mes} fora do mês, "
              f"{resp_sem_tempo} respondidas sem tempo, {avaliada_sem_nota} avaliadas sem nota, "
              f"{avaliacao_fora} sem marcação de resolvida/não resolvida/não avaliada, "
              f"{tempo_negativo} com tempo negativo (descartado)")

    # conferências na base inteira
    cur = con.cursor()
    tempo_min, tempo_max = cur.execute(
        "SELECT MIN(tempo_resposta), MAX(tempo_resposta) FROM reclamacoes").fetchone()
    nota_fora = cur.execute(
        "SELECT COUNT(*) FROM reclamacoes WHERE nota NOT BETWEEN 1 AND 5").fetchone()[0]
    nao_resp_com_tempo = cur.execute(
        "SELECT COUNT(*) FROM reclamacoes WHERE respondida = 'N' AND tempo_resposta IS NOT NULL"
    ).fetchone()[0]
    print(f"  Tempo de resposta entre {tempo_min} e {tempo_max} dias; "
          f"{nota_fora} notas fora de 1 a 5; "
          f"{nao_resp_com_tempo} não respondidas com tempo preenchido")
    con.commit()
    return con


def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    resultados = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        resultados[arquivo.stem] = df
        if arquivo.stem != "09_empresas_por_segmento":
            print(f"\n{arquivo.name}\n{df.to_string(index=False)}")
    return resultados


# ---------- 2. gráficos ----------

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def barras_horizontais(ax, nomes, valores, rotulos, cor=AZUL, limite_x=None):
    ax.barh(range(len(valores)), valores, color=cor, height=0.66)
    ax.set_yticks(range(len(valores)))
    ax.set_yticklabels(nomes)
    ax.invert_yaxis()
    for y, (valor, rotulo) in enumerate(zip(valores, rotulos)):
        # fundo branco no rótulo para a linha de média não passar por cima do texto
        ax.text(valor, y, "  " + rotulo, va="center", fontsize=9.5,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    ax.set_xlim(0, limite_x or max(valores) * 1.35)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def grafico_solucao_segmentos(seg, geral):
    """Taxa de solução (entre avaliadas) dos 12 segmentos com mais reclamações."""
    df = seg.head(12).sort_values("pct_resolvida_entre_avaliadas", ascending=False)
    fig, ax = plt.subplots(figsize=(10, 6))
    media = geral["pct_resolvida_entre_avaliadas"]
    cores = [AZUL if v >= media else CINZA for v in df["pct_resolvida_entre_avaliadas"]]
    rotulos = [f"{br(p)}%   nota {br(n, 2)}   ({milhares(r)} recl.)"
               for p, n, r in zip(df["pct_resolvida_entre_avaliadas"], df["nota_media"],
                                  df["reclamacoes"])]
    fig.set_size_inches(10, 7.5)
    barras_horizontais(ax, [quebrar(s, 38) for s in df["segmento"]],
                       df["pct_resolvida_entre_avaliadas"], rotulos, cor=cores, limite_x=100)
    ax.axvline(media, color=TEXTO, linewidth=1, linestyle=(0, (3, 3)), zorder=0)
    ax.text(media, len(df) - 0.35, f" média geral {br(media)}%", fontsize=9.5, va="top")
    ax.set_title("Reclamações resolvidas, entre as avaliadas pelo consumidor\n"
                 "12 segmentos com mais reclamações", loc="left")
    salvar(fig, "solucao_por_segmento.png")


def grafico_volume_segmentos(seg):
    df = seg.head(10)
    fig, ax = plt.subplots(figsize=(9, 5))
    rotulos = [f"{milhares(r)} ({br(p)}%)" for r, p in zip(df["reclamacoes"], df["participacao_pct"])]
    barras_horizontais(ax, [quebrar(s, 38) for s in df["segmento"]], df["reclamacoes"], rotulos)
    ax.set_title("10 segmentos com mais reclamações")
    salvar(fig, "volume_por_segmento.png")


def grafico_tempo(tempo):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(range(len(tempo)), tempo["pct"], color=AZUL, width=0.7)
    for x, pct in enumerate(tempo["pct"]):
        ax.text(x, pct + 0.3, br(pct), ha="center", fontsize=9)
    ax.set_xticks(range(len(tempo)))
    ax.set_xticklabels([r.replace(" ou ", "\nou ") for r in tempo["rotulo"]])
    ax.set_xlabel("Dias até a empresa responder")
    ax.set_ylabel("% das reclamações respondidas")
    ax.set_ylim(0, tempo["pct"].max() * 1.18)
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title("Em quantos dias as empresas respondem")
    salvar(fig, "tempo_resposta.png")


def grafico_empresas(emp, seg):
    segmentos = list(dict.fromkeys(emp["segmento"]))
    medias = seg.set_index("segmento")["pct_resolvida_entre_avaliadas"]
    fig, eixos = plt.subplots(1, len(segmentos), figsize=(15, 5.6))
    for ax, segmento in zip(eixos, segmentos):
        df = emp[emp["segmento"] == segmento].head(8)
        rotulos = [f"{br(p)}%  ({milhares(r)})" for p, r in
                   zip(df["pct_resolvida_entre_avaliadas"], df["reclamacoes"])]
        barras_horizontais(ax, [curto(e, 26) for e in df["empresa"]],
                           df["pct_resolvida_entre_avaliadas"], rotulos, limite_x=100)
        ax.set_ylim(7.6, -0.6)  # mesma altura de barra mesmo com menos empresas
        media = medias[segmento]
        ax.axvline(media, color=TEXTO, linewidth=1, linestyle=(0, (3, 3)), zorder=0)
        ax.text(media, 7.55, f" média do segmento {br(media)}%", fontsize=9, va="bottom")
        ax.set_title(quebrar(segmento, 40), fontsize=11.5)
    fig.suptitle("Resolvidas entre as avaliadas, nas empresas com mais reclamações de cada um "
                 "dos 3 maiores segmentos\n(entre parênteses: total de reclamações)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    salvar(fig, "empresas_top3_segmentos.png")


def grafico_problemas(prob):
    fig, ax = plt.subplots(figsize=(10, 7.2))
    rotulos = [f"{milhares(r)} ({br(p)}%)  resolvidas {br(s)}%" for r, p, s in
               zip(prob["reclamacoes"], prob["participacao_pct"], prob["pct_resolvida_entre_avaliadas"])]
    barras_horizontais(ax, [quebrar(p, 44) for p in prob["problema"]], prob["reclamacoes"], rotulos,
                       limite_x=prob["reclamacoes"].max() * 1.7)
    ax.set_title("10 problemas mais citados\n(\"resolvidas\" = entre as reclamações avaliadas)")
    salvar(fig, "problemas.png")


def grafico_idade(idade):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(range(len(idade)), idade["pct_resolvida_entre_avaliadas"], color=AZUL, width=0.6)
    for x, (pct, nota) in enumerate(zip(idade["pct_resolvida_entre_avaliadas"], idade["nota_media"])):
        ax.text(x, pct + 1, f"{br(pct)}%\nnota {br(nota, 2)}", ha="center", fontsize=9)
    ax.set_xticks(range(len(idade)))
    ax.set_xticklabels([f.replace("entre ", "").replace(" a ", " a\n") for f in idade["faixa_etaria"]],
                       fontsize=9.5)
    ax.set_ylim(0, idade["pct_resolvida_entre_avaliadas"].max() * 1.3)
    ax.set_ylabel("% resolvidas (entre avaliadas)")
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title("Resolvidas entre as avaliadas, por faixa etária")
    salvar(fig, "faixa_etaria.png")


def grafico_mensal(mensal):
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = list(range(len(mensal)))
    ax.plot(x, mensal["reclamacoes"], color=AZUL, linewidth=2, marker="o", markersize=5)
    ax.fill_between(x, mensal["reclamacoes"], color=AZUL, alpha=0.08)
    ax.set_xticks(x)
    ax.set_xticklabels([rotulo_mes(m) for m in mensal["mes"]])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: milhares(v)))
    ax.set_ylim(0, mensal["reclamacoes"].max() * 1.15)
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title("Reclamações finalizadas por mês")
    salvar(fig, "mensal.png")


# ---------- 3. números e conclusões ----------

def calcular_numeros(r):
    g = r["00_visao_geral"].iloc[0]
    vol = r["01_volume_por_segmento"]
    seg = r["02_indicadores_por_segmento"]
    tempo = r["03_tempo_resposta"]
    emp = r["04_empresas_top3_setores"]
    prob = r["05_problemas"]
    idade = r["06_faixa_etaria"]
    uf = r["07_uf"]
    mensal = r["08_mensal"]

    # comparação de solução só entre segmentos grandes (>= 10 mil reclamações)
    grandes = seg[seg["reclamacoes"] >= 10_000].sort_values("pct_resolvida_entre_avaliadas")
    pior, melhor = grandes.iloc[0], grandes.iloc[-1]
    # empates no tempo médio (já arredondado a 1 casa) entram todos, juntos por " e "
    tempo_min = grandes["tempo_medio_dias"].min()
    tempo_max = grandes["tempo_medio_dias"].max()
    segs_rapidos = grandes.loc[grandes["tempo_medio_dias"] == tempo_min, "segmento"].tolist()
    segs_lentos = grandes.loc[grandes["tempo_medio_dias"] == tempo_max, "segmento"].tolist()
    ate5 = tempo.loc[tempo["dias"] == 5, "pct_acumulado"].iloc[0]
    top3 = list(dict.fromkeys(emp["segmento"]))
    lider = vol.iloc[0]

    # amplitude entre empresas no maior segmento (empresas listadas em 04)
    emp_lider = emp[emp["segmento"] == lider["segmento"]]
    emp_min = emp_lider.loc[emp_lider["pct_resolvida_entre_avaliadas"].idxmin()]
    emp_max = emp_lider.loc[emp_lider["pct_resolvida_entre_avaliadas"].idxmax()]

    idade_min = idade.loc[idade["pct_resolvida_entre_avaliadas"].idxmin()]
    outras_idades = idade.drop(idade_min.name)["pct_resolvida_entre_avaliadas"]
    grupos = (r["05_problemas"].groupby("grupo_problema")["reclamacoes"].sum()
              .sort_values(ascending=False))
    uf_max_pct = uf["pct_resolvida_entre_avaliadas"].max()
    uf_min_pct = uf["pct_resolvida_entre_avaliadas"].min()
    ufs_max = uf[uf["pct_resolvida_entre_avaliadas"] == uf_max_pct]["uf"].tolist()
    ufs_min = uf[uf["pct_resolvida_entre_avaliadas"] == uf_min_pct]["uf"].tolist()

    t = {
        "periodo": f"{rotulo_mes(MESES_ARQUIVOS[0])} a {rotulo_mes(MESES_ARQUIVOS[-1])}",
        "reclamacoes": inteiro(g["reclamacoes"]),
        "reclamacoes_curto": milhares(g["reclamacoes"]),
        "empresas": inteiro(g["empresas"]),
        "segmentos": inteiro(g["segmentos"]),
        "pct_respondidas": br(g["pct_respondidas"]),
        "pct_avaliadas": br(g["pct_avaliadas"]),
        "indice_oficial": br(g["indice_solucao_oficial"]),
        "pct_resolvida": br(g["pct_resolvida_entre_avaliadas"]),
        "pct_marcou_resolvida": br(g["pct_marcou_resolvida"]),
        "pct_marcou_nao_resolvida": br(g["pct_marcou_nao_resolvida"]),
        "pct_nao_avaliada": br(g["pct_nao_avaliada"]),
        "nota_media": br(g["nota_media"], 2),
        "pct_nota_1": br(g["pct_nota_1"]),
        "tempo_medio": br(g["tempo_medio_dias"]),
        "pct_ate5": br(ate5),
        "seg_lider": lider["segmento"],
        "seg_lider_pct": br(lider["participacao_pct"]),
        "top3_pct": br(vol["reclamacoes"].head(3).sum() / g["reclamacoes"] * 100),
        "top3_segmentos": "; ".join(top3),
        "melhor_seg": melhor["segmento"],
        "melhor_seg_pct": br(melhor["pct_resolvida_entre_avaliadas"]),
        "melhor_seg_nota": br(melhor["nota_media"], 2),
        "pior_seg": pior["segmento"],
        "pior_seg_pct": br(pior["pct_resolvida_entre_avaliadas"]),
        "pior_seg_nota": br(pior["nota_media"], 2),
        "rapido_seg": " e ".join(segs_rapidos),
        "rapido_dias": br(tempo_min),
        "lento_seg": " e ".join(segs_lentos),
        "lento_dias": br(tempo_max),
        "emp_min": emp_min["empresa"],
        "emp_min_pct": br(emp_min["pct_resolvida_entre_avaliadas"]),
        "emp_max": emp_max["empresa"],
        "emp_max_pct": br(emp_max["pct_resolvida_entre_avaliadas"]),
        "problema_top": prob.iloc[0]["problema"],
        "problema_top_pct": br(prob.iloc[0]["participacao_pct"]),
        "problema_top_resolvida": br(prob.iloc[0]["pct_resolvida_entre_avaliadas"]),
        "grupo_top": grupos.index[0],
        "idade_min_faixa": idade_min["faixa_etaria"],
        "idade_min_pct": br(idade_min["pct_resolvida_entre_avaliadas"]),
        "idade_outras_min": br(outras_idades.min()),
        "idade_outras_max": br(outras_idades.max()),
        "uf_max": " e ".join(ufs_max),
        "uf_max_pct": br(uf_max_pct),
        "uf_min": " e ".join(ufs_min),
        "uf_min_pct": br(uf_min_pct),
        "mes_primeiro": rotulo_mes(mensal["mes"].iloc[0]),
        "mes_primeiro_qtd": milhares(mensal["reclamacoes"].iloc[0]),
        "mes_ultimo": rotulo_mes(mensal["mes"].iloc[-1]),
        "mes_ultimo_qtd": milhares(mensal["reclamacoes"].iloc[-1]),
        "mes_max": rotulo_mes(mensal.loc[mensal["reclamacoes"].idxmax(), "mes"]),
        "mes_max_qtd": milhares(mensal["reclamacoes"].max()),
        "mes_min": rotulo_mes(mensal.loc[mensal["reclamacoes"].idxmin(), "mes"]),
        "mes_min_qtd": milhares(mensal["reclamacoes"].min()),
    }

    conclusoes = [
        f"Volume: foram {t['reclamacoes']} reclamações finalizadas de {t['periodo']}, envolvendo "
        f"{t['empresas']} empresas. O segmento {t['seg_lider']} sozinho tem {t['seg_lider_pct']}% "
        f"delas, e os 3 maiores segmentos somam {t['top3_pct']}%. O volume mensal passou de "
        f"{t['mes_primeiro_qtd']} em {t['mes_primeiro']} para {t['mes_ultimo_qtd']} em {t['mes_ultimo']}, "
        f"com pico de {t['mes_max_qtd']} em {t['mes_max']}.",
        f"Solução: pelo índice no método oficial, recalculado aqui (quem não avalia conta como "
        f"resolvida), {t['indice_oficial']}% foram resolvidas. Só {t['pct_avaliadas']}% dos consumidores avaliaram, "
        f"e entre eles {t['pct_resolvida']}% disseram que o problema foi resolvido. A nota média foi "
        f"{t['nota_media']} (de 1 a 5) e {t['pct_nota_1']}% das notas foram 1.",
        f"Diferença entre segmentos (com 10 mil reclamações ou mais): {t['melhor_seg']} tem a maior "
        f"taxa de resolvidas entre as avaliadas, {t['melhor_seg_pct']}% (nota {t['melhor_seg_nota']}); "
        f"{t['pior_seg']} tem a menor, {t['pior_seg_pct']}% (nota {t['pior_seg_nota']}).",
        f"Tempo: as empresas responderam {t['pct_respondidas']}% das reclamações, em média em "
        f"{t['tempo_medio']} dias, e {t['pct_ate5']}% das respostas saíram em até 5 dias. Por segmento, "
        f"a média vai de {t['rapido_dias']} dias ({t['rapido_seg']}) a {t['lento_dias']} dias "
        f"({t['lento_seg']}).",
        f"Dentro de {t['seg_lider']}, entre as 10 empresas com mais reclamações no período, a parte "
        f"de reclamações marcadas como resolvidas por quem avaliou vai de {t['emp_min_pct']}% "
        f"({t['emp_min']}) a {t['emp_max_pct']}% ({t['emp_max']}). Avaliar é opcional e quem avalia "
        f"pode não representar todos os clientes; o número descreve esta base e não mede a "
        f"qualidade geral do atendimento de cada empresa.",
        f"Problema mais citado: \"{t['problema_top']}\", com {t['problema_top_pct']}% das reclamações "
        f"e {t['problema_top_resolvida']}% de resolvidas entre as avaliadas. Por idade, a menor taxa é a "
        f"da faixa {t['idade_min_faixa']} ({t['idade_min_pct']}%); as outras faixas ficam entre "
        f"{t['idade_outras_min']}% e {t['idade_outras_max']}%. Por UF, a taxa vai de {t['uf_min_pct']}% "
        f"({t['uf_min']}) a {t['uf_max_pct']}% ({t['uf_max']}).",
    ]
    return t, conclusoes


# ---------- 4. painel ----------

def gerar_painel(t, conclusoes, r):
    seg = r["02_indicadores_por_segmento"]
    emp = r["09_empresas_por_segmento"]
    geral = r["00_visao_geral"].iloc[0]
    dados = {
        "geral": {
            "resolvida": float(geral["pct_resolvida_entre_avaliadas"]),
            "oficial": float(geral["indice_solucao_oficial"]),
            "nota": float(geral["nota_media"]),
            "tempo": float(geral["tempo_medio_dias"]),
            "respondidas": float(geral["pct_respondidas"]),
            "avaliadas": float(geral["pct_avaliadas"]),
            "marcou_resolvida": float(geral["pct_marcou_resolvida"]),
            "marcou_nao_resolvida": float(geral["pct_marcou_nao_resolvida"]),
            "nao_avaliada": float(geral["pct_nao_avaliada"]),
        },
        # tabelas pequenas, já agregadas pelo SQL, para os gráficos interativos
        "tempo": r["03_tempo_resposta"][["rotulo", "reclamacoes", "pct", "pct_acumulado"]]
            .astype({"rotulo": str}).to_dict("records"),
        "problemas": r["05_problemas"].to_dict("records"),
        "idade": r["06_faixa_etaria"].drop(columns="ordem").to_dict("records"),
        "uf": r["07_uf"].to_dict("records"),
        "mensal": r["08_mensal"].to_dict("records"),
        "segmentos": [
            {"nome": s.segmento, "reclamacoes": int(s.reclamacoes),
             "respondidas": float(s.pct_respondidas), "avaliadas": float(s.pct_avaliadas),
             "oficial": float(s.indice_solucao_oficial),
             "resolvida": float(s.pct_resolvida_entre_avaliadas), "nota": float(s.nota_media),
             "tempo": float(s.tempo_medio_dias), "mediana": float(s.tempo_mediano_dias)}
            for s in seg.itertuples()
        ],
        "empresas": [
            {"segmento": e.segmento, "nome": e.empresa, "reclamacoes": int(e.reclamacoes),
             "avaliadas": int(e.avaliadas), "respondidas": float(e.pct_respondidas),
             "oficial": float(e.indice_solucao_oficial),
             "resolvida": None if pd.isna(e.pct_resolvida_entre_avaliadas) else float(e.pct_resolvida_entre_avaliadas),
             "nota": None if pd.isna(e.nota_media) else float(e.nota_media),
             "tempo": None if pd.isna(e.tempo_medio_dias) else float(e.tempo_medio_dias)}
            for e in emp.itertuples()
        ],
    }
    valores = {chave: html.escape(str(valor)) for chave, valor in t.items()}
    # larguras da faixa "de cada 100" (CSS pede ponto decimal)
    for coluna in ("pct_marcou_resolvida", "pct_marcou_nao_resolvida", "pct_nao_avaliada"):
        valores[coluna + "_css"] = str(float(geral[coluna]))
    for n, c in enumerate(conclusoes, start=1):
        valores[f"achado{n}"] = html.escape(c)
    # "</" escapado para o JSON não fechar a tag <script> por engano
    valores["dados_json"] = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    modelo = Template((PASTA / "painel_modelo.html").read_text(encoding="utf-8"))
    (PASTA / "painel.html").write_text(modelo.substitute(valores), encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    con = carregar_banco()
    r = rodar_consultas(con)
    con.close()

    geral = r["00_visao_geral"].iloc[0]
    grafico_solucao_segmentos(r["02_indicadores_por_segmento"], geral)
    grafico_volume_segmentos(r["01_volume_por_segmento"])
    grafico_tempo(r["03_tempo_resposta"])
    grafico_empresas(r["04_empresas_top3_setores"], r["02_indicadores_por_segmento"])
    grafico_problemas(r["05_problemas"])
    grafico_idade(r["06_faixa_etaria"])
    grafico_mensal(r["08_mensal"])

    t, conclusoes = calcular_numeros(r)
    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "conclusoes": conclusoes}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)) + "\n",
        encoding="utf-8")
    gerar_painel(t, conclusoes, r)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
