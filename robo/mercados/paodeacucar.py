"""Robô do Pão de Açúcar (paodeacucar.com), loja 0660 - Campolim (Sorocaba).

O site do Pão de Açúcar busca os produtos numa "consulta" pública (a mesma que a página
usa). O robô faz a mesma consulta, com calma, um item da cesta por vez, sem abrir navegador.

A loja foi descoberta pelo CEP no próprio site:
https://api.vendas.gpa.digital/pa/delivery/options?zipCode=...  -> "storeid" da loja.
Se a loja mudar, troque LOJA.

Promoções que o site mostra:
- "De R$ 14,49 por R$ 12,32" (preço antigo ou desconto em %): vira preço de promoção;
- "Leve 3, pague 2" e "2ª unidade com 40% de desconto": vão para a observação,
  porque só valem levando mais de uma unidade.
Produtos sem estoque na loja são ignorados.
"""

import json
import urllib.request

from comum import Preco, pausa_educada, relevante

MERCADO_ID = "paodeacucar"
API = "https://api.vendas.gpa.digital/pa/search/search"
LOJA = 2491            # 0660 - Campolim (Sorocaba)
MAX_POR_BUSCA = 20


def _reais(valor: float) -> str:
    return f"R$ {valor:.2f}".replace(".", ",")


def _buscar(termo: str) -> list[dict]:
    corpo = json.dumps({
        "terms": termo, "page": 1, "sortBy": "relevance", "resultsPerPage": MAX_POR_BUSCA,
        "allowRedirect": False, "storeId": LOJA, "department": "ecom",
        "customerPlus": True, "partner": "linx",
    }).encode()
    pedido = urllib.request.Request(API, data=corpo, headers={
        "User-Agent": "Mozilla/5.0 (robo de precos pessoal)",
        "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return json.load(r).get("products") or []


def _ler_produto(p: dict, termo: str) -> Preco | None:
    if not p.get("stock") or not p.get("price"):
        return None
    preco, normal, obs = p["price"], p.get("priceFrom"), []

    promo = p.get("productPromotion") or {}
    unitario = promo.get("unitPrice")
    leve, pague = promo.get("promotionQuantityBuy"), promo.get("promotionQuantityPayFor")
    na_unidade, pct = promo.get("promotionPercentOffOnUnity"), promo.get("promotionPercentOff")

    if leve and pague and unitario:
        obs.append(f"Leve {leve}, pague {pague}: sai {_reais(unitario)} cada")
    elif na_unidade and na_unidade > 1 and pct and unitario:
        obs.append(f"{na_unidade}ª unidade com {pct}% de desconto: sai {_reais(unitario)} cada levando {na_unidade}")
    elif not normal and unitario and unitario < preco:
        normal, preco = preco, unitario          # desconto em % direto no produto
    if promo.get("appExclusive"):
        obs.append("promoção só no app")

    return Preco(
        mercado_id=MERCADO_ID,
        produto=p["name"],
        marca=p.get("brand"),
        preco=preco,
        preco_normal=normal if normal and normal > preco else None,
        observacao="; ".join(obs) or None,
        link=p.get("urlDetails"),
        termo_busca=termo,
    ).completar()


def coletar(navegador, termos: list[str]) -> list[Preco]:
    """navegador não é usado aqui (o Pão de Açúcar responde sem abrir página)."""
    resultado = []
    for termo in termos:
        achados = []
        for _tentativa in range(2):
            try:
                achados = [x for p in _buscar(termo) if (x := _ler_produto(p, termo)) and relevante(termo, x.produto)]
                break
            except Exception:
                pausa_educada(5, 10)
        resultado += achados
        pausa_educada()
    return resultado
