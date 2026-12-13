"""Robô do Oba Hortifruti (obahortifruti.com.br), loja Campolim - Sorocaba.

O site do Oba busca os produtos numa "consulta" pública (a mesma que a página usa).
O robô faz a mesma consulta, com calma, um item da cesta por vez, sem abrir navegador.

Para cada busca são dois passos:
1. procurar os produtos (preço e preço antigo, quando há promoção);
2. perguntar à loja Campolim quais deles estão disponíveis, porque a busca também
   mostra produtos esgotados.

A loja foi descoberta no próprio site:
/api/checkout/pub/regions?country=BRA&postalCode=...  (CEP_LOJA é o CEP da loja, público).
A outra loja de Sorocaba é a "obasorocaba3" (Além Ponte, CEP 18013280).

Frutas, carnes e queijos são vendidos por kg: o preço guardado é o do kg, e a observação
diz quanto sai a menor porção.
"""

import json
import urllib.parse
import urllib.request

from comum import Preco, pausa_educada, relevante

MERCADO_ID = "oba"
SITE = "https://www.obahortifruti.com.br"
LOJA = "obasorocaba2"                          # Campolim (Av. Antônio Carlos Comitre, 1147)
CEP_LOJA = "18047620"
REGIAO = "v2.B85727ABFB9F5BC593E3D90C7AD93C71"  # região da loja acima
MAX_POR_BUSCA = 20


def _pedir(caminho: str, dados: dict | None = None) -> dict:
    corpo = json.dumps(dados).encode() if dados is not None else None
    pedido = urllib.request.Request(SITE + caminho, data=corpo, headers={
        "User-Agent": "Mozilla/5.0 (robo de precos pessoal)",
        "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return json.load(r)


def _buscar(termo: str) -> list[dict]:
    parametros = urllib.parse.urlencode({"query": termo, "count": MAX_POR_BUSCA, "page": 1, "regionId": REGIAO})
    return _pedir(f"/api/io/_v/api/intelligent-search/product_search/trade-policy/1?{parametros}").get("products") or []


def _disponiveis(produtos: list[dict]) -> dict[str, float]:
    """Devolve {código do item: quanto custa a menor porção} só do que há na loja Campolim."""
    itens = [{"id": p["items"][0]["itemId"], "quantity": 1, "seller": LOJA} for p in produtos]
    if not itens:
        return {}
    resposta = _pedir("/api/checkout/pub/orderForms/simulation?sc=1",
                      {"items": itens, "postalCode": CEP_LOJA, "country": "BRA"})
    return {i["id"]: i["sellingPrice"] / 100 for i in resposta["items"]
            if i.get("availability") == "available" and i.get("sellingPrice")}


def _ler_produto(p: dict, porcao: float, termo: str) -> Preco | None:
    item = p["items"][0]
    oferta = item["sellers"][0]["commertialOffer"]
    preco, normal = oferta.get("Price"), oferta.get("ListPrice")
    if not preco:
        return None

    por_kg = item.get("measurementUnit") == "kg"
    fator = item.get("unitMultiplier") or 1
    obs = None
    if por_kg:
        obs = "Preço por kg"
        if fator != 1:
            peso = f"{fator * 1000:.0f} g" if fator < 1 else f"{fator:g} kg".replace(".", ",")
            obs += f" (cerca de {peso} sai R$ {porcao:.2f})".replace(".", ",")

    return Preco(
        mercado_id=MERCADO_ID,
        produto=p["productName"],
        marca=p.get("brand"),
        preco=preco,
        preco_normal=normal if normal and normal > preco else None,
        quantidade=1.0 if por_kg else None,
        unidade="kg" if por_kg else None,
        observacao=obs,
        link=f"{SITE}/{p['linkText']}/p" if p.get("linkText") else None,
        termo_busca=termo,
    ).completar()


def coletar(navegador, termos: list[str]) -> list[Preco]:
    """navegador não é usado aqui (o Oba responde sem abrir página)."""
    resultado = []
    for termo in termos:
        achados = []
        for _tentativa in range(2):
            try:
                produtos = [p for p in _buscar(termo) if relevante(termo, p["productName"])]
                na_loja = _disponiveis(produtos)
                achados = [x for p in produtos if (cod := p["items"][0]["itemId"]) in na_loja
                           and (x := _ler_produto(p, na_loja[cod], termo))]
                break
            except Exception:
                pausa_educada(5, 10)
        resultado += achados
        pausa_educada()
    return resultado
