"""Robô do Higa Atacado: lê os folhetos de ofertas em PDF (higa.com.br/folheto-de-ofertas).

O folheto vale para Campinas, Santa Bárbara d'Oeste e Sorocaba. Os principais trazem o
texto dentro do PDF, então dá para ler sem inteligência artificial: o robô acha cada preço
(número grande no quadro vermelho) e o nome do produto que está ao lado ou logo acima.

Cuidados:
- só entram ofertas que valem hoje (a "Super Terça", por exemplo, vale um dia só);
- "nesta embalagem o quilo sai por..." não é o preço do produto e é ignorado;
- folhetos que são só imagem (vinhos, bebidas) não têm texto e são pulados.
"""

import io
import re
import urllib.request
from datetime import date

import pdfplumber

from comum import Preco, pausa_educada

MERCADO_ID = "higa"
PAGINA = "https://www.higa.com.br/folheto-de-ofertas"


def _baixar(url: str) -> bytes:
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (robo de precos pessoal)"})
    with urllib.request.urlopen(pedido, timeout=90) as r:
        return r.read()


def _folhetos() -> list[str]:
    html = _baixar(PAGINA).decode("utf-8", "replace")
    return sorted({u.split("?")[0] for u in re.findall(r'href="(https://[^"]+\.pdf[^"]*)"', html)})


def _validade(url: str) -> tuple[date, date] | None:
    """As datas estão no nome do arquivo: ...-20261208-20261214-....pdf"""
    m = re.search(r"-(\d{4})(\d\d)(\d\d)-(\d{4})(\d\d)(\d\d)", url)
    if not m:
        return None
    a = [int(x) for x in m.groups()]
    return date(*a[:3]), date(*a[3:])


def _blocos(palavras: list[dict]) -> list[dict]:
    """Junta as palavras pequenas em blocos: cada bloco é o nome de um produto."""
    linhas = []
    for w in sorted(palavras, key=lambda w: w["x0"]):
        for ln in linhas:
            if abs(ln["bottom"] - w["bottom"]) <= 3 and -2 <= w["x0"] - ln["x1"] <= 8:
                ln["texto"] += " " + w["text"]
                ln["x1"] = w["x1"]
                break
        else:
            linhas.append({"texto": w["text"], "x0": w["x0"], "x1": w["x1"], "top": w["top"], "bottom": w["bottom"]})
    blocos = []
    for ln in sorted(linhas, key=lambda ln: ln["top"]):
        for b in blocos:
            if abs(b["x0"] - ln["x0"]) <= 4 and 0 <= ln["top"] - b["bottom"] + 4 <= 8:
                b["texto"] += " " + ln["texto"]
                b["x1"], b["bottom"] = max(b["x1"], ln["x1"]), ln["bottom"]
                break
        else:
            blocos.append(dict(ln))
    return [b for b in blocos if not b["texto"].upper().startswith("NESTA EMBALAGEM")]


def _avisos_de_dia(palavras: list[dict]) -> list[tuple[float, float, date, date]]:
    """Trechos da página que valem só em certos dias: [(do topo, até, primeiro dia, último dia)].

    "*SUPER TERÇA: OFERTAS VÁLIDAS APENAS DIA 08/12/26": vale para tudo acima da faixa
    "OFERTAS VÁLIDAS DE..." que vem logo abaixo do aviso.
    "OFERTAS VÁLIDAS DIAS 08/12 E 09/12/26" (Hortifruti): vale para a fileira do aviso.
    """
    faixas = [w["top"] for w, b, c in zip(palavras, palavras[1:], palavras[2:])
              if (w["text"], b["text"], c["text"]) == ("OFERTAS", "VÁLIDAS", "DE")]
    avisos = []
    for k, w in enumerate(palavras):
        if w["text"] not in ("DIA", "DIAS"):
            continue
        dias = re.findall(r"(\d\d)/(\d\d)", " ".join(p["text"] for p in palavras[k + 1:k + 6]))
        ano = re.search(r"\d\d/\d\d/(?:20)?(\d\d)", " ".join(p["text"] for p in palavras[k + 1:k + 6]))
        if not dias or not ano:
            continue
        datas = sorted(date(2000 + int(ano[1]), int(m), int(d)) for d, m in dias)
        faixa = min((t for t in faixas if 0 < t - w["top"] < 250), default=None)
        de, ate = (0, faixa) if faixa else (w["top"] - 70, w["top"] + 70)
        avisos.append((de, ate, datas[0], datas[-1]))
    return avisos


def _ler_pagina(pagina, validade: tuple[date, date], hoje: date) -> list[dict]:
    palavras = pagina.dedupe_chars(tolerance=1).extract_words(extra_attrs=["fontname", "size"], x_tolerance=1.5)
    palavras = list({(w["text"], round(w["x0"]), round(w["top"])): w for w in palavras}.values())  # sem repetidas
    texto = [w for w in palavras if "Condensed" in w["fontname"] and "Black" not in w["fontname"] and 8 <= w["size"] <= 11]
    numeros = [w for w in palavras if "Black" in w["fontname"]]
    blocos = _blocos(texto)

    avisos = _avisos_de_dia(palavras)

    pares = []
    precos = [w for w in numeros if re.fullmatch(r"\d{1,3},", w["text"]) and w["size"] >= 26]
    for i, n in enumerate(precos):
        centavos = [c for c in numeros if re.fullmatch(r"\d\d", c["text"]) and abs(c["top"] - n["top"]) < 8
                    and -16 <= c["x0"] - n["x1"] <= 16]
        if not centavos:
            continue
        c = min(centavos, key=lambda c: abs(c["x0"] - n["x1"]))
        perto = [u["text"].strip(".").lower() for u in numeros if u["size"] < 14 and u["text"][0].isalpha()
                 and abs(u["x0"] - c["x0"]) < 25 and 0 < u["top"] - n["top"] < n["size"]]
        valor = float(n["text"][:-1] + "." + c["text"])
        for j, b in enumerate(blocos):
            meio = (n["top"] + n["bottom"]) / 2
            ao_lado = b["x1"] <= n["x0"] + 6 and b["top"] - 14 <= meio <= b["bottom"] + 14
            acima = b["x0"] - 25 <= n["x0"] <= b["x1"] + 10 and 0 <= n["top"] - b["bottom"] + 4 <= 45
            if ao_lado or acima:
                distancia = n["x0"] - b["x1"] if ao_lado else 5 + n["top"] - b["bottom"]
                if distancia <= 60:
                    pares.append((distancia, i, j, valor, perto[0] if perto else "", n["top"]))

    # cada preço fica com o nome mais próximo, e cada nome com um preço só
    usados_i, usados_j, itens = set(), set(), []
    for _, i, j, valor, unidade, topo in sorted(pares):
        if i in usados_i or j in usados_j:
            continue
        usados_i.add(i)
        usados_j.add(j)
        inicio, fim = validade
        for de, ate, dia_ini, dia_fim in avisos:
            if de <= topo <= ate:
                inicio, fim = dia_ini, dia_fim
        nome_ok = len(re.findall(r"[A-Za-zÀ-ú]{3,}", blocos[j]["texto"])) >= 2   # nome cortado: melhor não mostrar
        if nome_ok and inicio <= hoje <= fim:
            itens.append({"nome": blocos[j]["texto"], "preco": valor, "unidade": unidade, "inicio": inicio, "fim": fim})
    return itens


def ler_folheto(pdf: bytes, url: str, hoje: date | None = None) -> list[Preco]:
    validade = _validade(url)
    hoje = hoje or date.today()
    if not validade or not validade[0] <= hoje <= validade[1]:
        return []
    resultado = []
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        for pagina in doc.pages:
            for it in _ler_pagina(pagina, validade, hoje):
                por_kg = it["unidade"] == "kg"
                obs = f"Folheto válido até {it['fim']:%d/%m}, página {pagina.page_number}"
                resultado.append(Preco(
                    mercado_id=MERCADO_ID,
                    produto=it["nome"],
                    preco=it["preco"],
                    em_promocao=True,
                    quantidade=1.0 if por_kg else None,
                    unidade="kg" if por_kg else None,
                    observacao=("Preço por kg; " if por_kg else "") + obs,
                    origem="encarte",
                    link=f"{url}#page={pagina.page_number}",   # abre o PDF original já na página certa
                    validade_inicio=it["inicio"].isoformat(),
                    validade_fim=it["fim"].isoformat(),
                ).completar())
    return resultado


def coletar(navegador, termos: list[str]) -> list[Preco]:
    """navegador e termos não são usados: o folheto inteiro interessa."""
    resultado = []
    for url in _folhetos():
        resultado += ler_folheto(_baixar(url), url)
        pausa_educada()
    return resultado
