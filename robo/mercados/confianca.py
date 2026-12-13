"""Robô do Confiança (confianca.com.br/sorocaba), loja online de Sorocaba.

O aviso do site para robôs (robots.txt) libera as categorias e pede para não usar a
busca. Por isso o robô funciona assim, sem abrir navegador:
1. baixa a lista de produtos das categorias de alimentação, limpeza e higiene;
2. escolhe, no próprio computador, os que combinam com cada item da cesta;
3. pergunta quais estão em estoque e o preço de cada um, com calma.

O cabeçalho "x-ccsite: ConfiancaSorocaba" é o que faz o site responder com os preços de
Sorocaba (Bauru, Marília, Jaú e Botucatu têm preços diferentes).
"""

import json
import re
import urllib.request

from comum import Preco, pausa_educada, sem_acento

MERCADO_ID = "confianca"
SITE = "https://www.confianca.com.br"
LOJA = "ConfiancaSorocaba"
CATEGORIAS = ["s_mercearia", "s_matinais", "s_frios_e_embutidos", "s_acougue", "s_hortifruti",
              "s_bebidas", "s_padaria", "s_congelados", "s_limpeza", "s_higiene_e_beleza"]
POR_PAGINA = 250
MAX_POR_BUSCA = 12     # cada preço é uma consulta separada, então pegamos menos por item


def _pedir(caminho: str) -> dict:
    pedido = urllib.request.Request(SITE + "/ccstore/v1/" + caminho, headers={
        "User-Agent": "Mozilla/5.0 (robo de precos pessoal)",
        "Accept": "application/json", "x-ccsite": LOJA})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(pedido, timeout=60) as r:
                return json.load(r)
        except Exception:
            if tentativa == 2:
                raise
            pausa_educada(4, 8)


def _categoria(cat: str) -> list[dict]:
    produtos, inicio = [], 0
    while True:
        d = _pedir(f"products?categoryId={cat}&includeChildren=true&limit={POR_PAGINA}&offset={inicio}"
                   "&fields=items.id,items.displayName,items.brand,items.route,items.active,totalResults")
        produtos += d.get("items") or []
        inicio += POR_PAGINA
        pausa_educada(0.5, 1.2)
        if not d.get("items") or inicio >= (d.get("totalResults") or 0):
            return produtos


def _palavras(texto: str) -> list[str]:
    texto = re.sub(r"(\d)\s+(kg|g|ml|l|litros?|unidades|rolos)\b", r"\1\2", sem_acento(texto))
    texto = re.sub(r"(\d)litros?\b", r"\1l", texto)
    return re.findall(r"[a-z0-9]+(?:,\d+[a-z]*)?", texto)


def _escolher(termo: str, catalogo: dict[str, dict], ofertas: set[str]) -> list[dict]:
    """Produtos que têm todas as palavras do termo; primeiro os de mesmo tamanho e os em oferta."""
    todas = _palavras(termo)
    nomes = [w for w in todas if len(w) > 2 and not w[0].isdigit() and w not in ("unidades", "rolos")]
    tamanhos = [w for w in todas if w[0].isdigit()]
    achados = []
    for p in catalogo.values():
        tem = p["_palavras"]
        if all(w in tem or w + "s" in tem or w.rstrip("s") in tem for w in nomes):
            certo = all(t in tem for t in tamanhos)
            comeca = bool(tem) and tem[0].rstrip("s") == nomes[0].rstrip("s")
            achados.append(((not comeca, not certo, p["id"] not in ofertas), p))
    achados.sort(key=lambda x: x[0])
    return [p for _, p in achados]


def _em_estoque(produtos: list[dict]) -> list[dict]:
    if not produtos:
        return []
    d = _pedir("stockStatus?products=" + ",".join(p["id"] for p in produtos))
    ha = {cod for i in d.get("items") or [] if i.get("stockStatus") == "IN_STOCK"
          for cod in (i.get("productSkuInventoryStatus") or {})}
    return [p for p in produtos if p["id"] in ha]


def coletar(navegador, termos: list[str]) -> list[Preco]:
    """navegador não é usado aqui (o Confiança responde sem abrir página)."""
    ofertas = {p["id"] for p in _categoria("l-ofertas")}
    catalogo = {p["id"]: p for cat in CATEGORIAS for p in _categoria(cat) if p.get("active") and p.get("displayName")}
    for p in catalogo.values():
        p["_palavras"] = _palavras(p["displayName"])

    resultado, precos = [], {}
    for termo in termos:
        try:
            escolhidos = _em_estoque(_escolher(termo, catalogo, ofertas)[:40])[:MAX_POR_BUSCA]
            for p in escolhidos:
                if p["id"] not in precos:
                    precos[p["id"]] = _pedir(f"prices/{p['id']}").get("skuPrices") or {}
                    pausa_educada(0.3, 0.8)
                lista, oferta = precos[p["id"]].get("listPrice"), precos[p["id"]].get("salePrice")
                preco = oferta or lista
                if not preco:
                    continue
                resultado.append(Preco(
                    mercado_id=MERCADO_ID,
                    produto=p["displayName"],
                    marca=p.get("brand"),
                    preco=preco,
                    preco_normal=lista if lista and lista > preco else None,
                    link=f"{SITE}/sorocaba{p['route']}" if p.get("route") else None,
                    termo_busca=termo,
                ).completar())
        except Exception:
            pausa_educada(5, 10)   # este item falhou; segue para o próximo
    return resultado
