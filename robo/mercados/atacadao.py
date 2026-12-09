"""Robô do Atacadão (atacadao.com.br), loja Sorocaba Campolim.

O site do Atacadão busca os produtos numa "consulta" pública (a mesma que a página usa
para mostrar a vitrine). O robô faz a mesma consulta, com calma, um item da cesta por vez,
sem precisar abrir navegador.

A loja é escolhida pelo "seller" da loja de Sorocaba (descoberto pelo CEP no próprio site:
/api/checkout/pub/regions?country=BRA&postalCode=...). Se a loja mudar, troque LOJA e REGIAO.

O que vem de cada produto:
- preço por unidade (e o "de R$ X" quando está em promoção);
- preço de atacado: "R$ 23,79 a partir de 6 unidades" vai para a observação.
"""

import json
import urllib.parse
import urllib.request

from comum import Preco, pausa_educada, relevante

MERCADO_ID = "atacadao"
SITE = "https://www.atacadao.com.br"
LOJA = "atacadaobr657"                         # Sorocaba Campolim
REGIAO = "v2.3C42DC94644B6C32A2DB095A4B26EA2A"  # região da loja acima
MAX_POR_BUSCA = 20


def _buscar(termo: str) -> list[dict]:
    canal = json.dumps({"salesChannel": "1", "regionId": REGIAO, "seller": LOJA})
    variaveis = {
        "first": MAX_POR_BUSCA, "after": "0", "sort": "score_desc", "term": termo,
        "selectedFacets": [
            {"key": "region-id", "value": REGIAO},
            {"key": "channel", "value": canal},
            {"key": "locale", "value": "pt-BR"},
        ],
    }
    url = f"{SITE}/api/graphql?operationName=ProductsQuery&variables={urllib.parse.quote(json.dumps(variaveis))}"
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (robo de precos pessoal)",
                                                  "Accept": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        dados = json.load(r)
    return [e["node"] for e in dados["data"]["search"]["products"]["edges"]]


def _ler_produto(n: dict, termo: str) -> Preco | None:
    ofertas = [o for o in n.get("offers", {}).get("offers", []) if o["seller"]["identifier"] == LOJA]
    if not ofertas:
        return None  # produto não vendido na loja de Sorocaba
    ofertas.sort(key=lambda o: o.get("minQuantity") or 1)
    unidade = ofertas[0]
    if not unidade.get("price"):
        return None

    obs = [f"R$ {o['price']:.2f} a partir de {o['minQuantity']} unidades".replace(".", ",")
           for o in ofertas[1:] if (o.get("minQuantity") or 1) > 1 and o["price"] < unidade["price"]]
    normal = unidade.get("listPrice")
    return Preco(
        mercado_id=MERCADO_ID,
        produto=n["name"],
        marca=(n.get("brand") or {}).get("brandName"),
        preco=unidade["price"],
        preco_normal=normal if normal and normal > unidade["price"] else None,
        observacao="; ".join(obs) or None,
        link=f"{SITE}/{n['slug']}/p" if n.get("slug") else None,
        termo_busca=termo,
    ).completar()


def coletar(navegador, termos: list[str]) -> list[Preco]:
    """navegador não é usado aqui (o Atacadão responde sem abrir página)."""
    resultado = []
    for termo in termos:
        achados = []
        for _tentativa in range(2):
            try:
                achados = [p for n in _buscar(termo) if (p := _ler_produto(n, termo)) and relevante(termo, p.produto)]
                break
            except Exception:
                pausa_educada(5, 10)
        resultado += achados
        pausa_educada()
    return resultado
