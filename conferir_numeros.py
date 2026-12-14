"""Confere se cada número dos textos (README.md, README.en.md, painel.html e,
se existir, linkedin.txt) aparece em algum arquivo de resultados/.

Números de método (limiares das consultas, anos, escala da nota) ficam numa
lista à parte. Blocos de código, links e datas são ignorados.

Como rodar:  python conferir_numeros.py
"""
import csv
import json
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
RESULTADOS = PASTA / "resultados"

# parâmetros de método, não resultados: limiares das consultas, anos, prazos e escala
METODO = {"0", "1", "2", "3", "5", "7", "10", "11", "12", "50", "95", "100", "200", "300",
          "504", "1.000", "1,000", "10.000", "10,000", "2016", "2025", "2026", "8.777",
          "8,777", "3.9", "3,9",
          "0,001", "0.001",                              # corte de exibição do p-valor
          "01", "02", "03", "04", "05", "06", "07"}      # numeração das seções do painel

NUMERO = re.compile(r"\d+(?:[.,]\d+)*")


def variantes(valor):
    """Formas em que um número de resultado pode aparecer no texto."""
    saida = {valor}
    try:
        x = float(valor.replace(",", ""))
    except ValueError:
        return saida
    for casas in (0, 1, 2):
        en = f"{x:,.{casas}f}"
        saida.add(en)
        saida.add(en.replace(",", "_").replace(".", ",").replace("_", "."))
    return saida


def permitidos():
    nums = set(METODO)
    dados = json.loads((RESULTADOS / "numeros.json").read_text(encoding="utf-8"))
    textos = list(dados["texto"].values()) + list(dados["en"].values()) + dados["conclusoes"]
    for t in textos:
        for n in NUMERO.findall(str(t)):
            # o mesmo número escrito no formato inglês (4,28 -> 4.28)
            nums.update({n, n.replace(".", "_").replace(",", ".").replace("_", ",")})
    for v in dados["estatistica"].values():
        nums.update(variantes(str(v)))
    for arquivo in RESULTADOS.glob("*.csv"):
        with open(arquivo, encoding="utf-8-sig") as f:
            for linha in csv.reader(f):
                for celula in linha:
                    if re.fullmatch(r"-?\d+(\.\d+)?", celula.strip()):
                        nums.update(variantes(celula.strip().lstrip("-")))
    return nums


def texto_visivel(caminho):
    t = caminho.read_text(encoding="utf-8")
    if caminho.suffix == ".html":
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S)
        t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"```.*?```", " ", t, flags=re.S)          # blocos de código
    t = re.sub(r"`[^`]*`", " ", t)                        # código em linha
    t = re.sub(r"\]\([^)]*\)", "]", t)                    # destino dos links
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"\b\d{2}/\d{2}/\d{4}\b", " ", t)          # datas
    t = re.sub(r"\b[a-zç]{3,4}/\d{2,4}\b", " ", t, flags=re.I)  # dez/25, out/2026
    t = re.sub(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b", " ", t)
    return t


def main():
    ok = permitidos()
    falhas = 0
    for nome in ("README.md", "README.en.md", "painel.html", "linkedin.txt"):
        caminho = PASTA / nome
        if not caminho.exists():
            continue
        achados = [n.rstrip(".,") for n in NUMERO.findall(texto_visivel(caminho))]
        fora = sorted({n for n in achados if n and n not in ok})
        falhas += len(fora)
        print(f"{nome}: {len(achados)} números, {len(fora)} sem origem em resultados/"
              + (f" -> {fora}" if fora else ""))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
