"""Robô do Tenda Atacado (tendaatacado.com.br).

O aviso do site para robôs (robots.txt) pede para não usar a busca. Por isso o robô lê,
sem abrir navegador, as mesmas listas que o site mostra ao navegar:
1. todas as páginas de "Promoções e Ofertas";
2. as categorias onde estão os itens da cesta da família.

O site informa o estoque de cada loja: só entra o que tem na loja de Sorocaba.

O Tenda mostra: preço normal, preço "Descontou" (promoção), preço no Cartão Tenda
e preço de atacado ("a partir de N unidades"). O que não é o preço principal vai
para a observação.
"""

import json
import urllib.request

from comum import Preco, escolher, palavras, pausa_educada

MERCADO_ID = "tenda"
SITE = "https://www.tendaatacado.com.br"
API = "https://api.tendaatacado.com.br/api/public/store/category"
LOJA = "53"                # Sorocaba, Av. Itavuvu, 2182 (no site: código CT53)
OFERTAS = ("promocoes-e-ofertas", 4244)
CATEGORIAS = {
    "arroz": 128, "feijao": 138, "acucar-e-adocantes": 126, "cafe": 132, "oleos": 142,
    "massas-e-molhos": 141, "farinhas": 137, "temperos-e-condimentos": 145, "leites": 86,
    "lacteos": 85, "doces-e-sobremesas": 136, "margarinas-e-manteigas": 87, "queijos": 91,
    "frios-e-embutidos": 84, "ovos": 119, "paes-de-forma": 150,
    "biscoitos-torradas-e-salgadinhos": 131, "aves": 57, "carne-bovina": 485, "linguicas": 61,
    "frutas": 115, "legumes": 118, "alhos": 114, "papel-higienico": 107,
    "limpeza-de-cozinha": 123, "limpeza-de-roupas": 124, "limpeza-de-casa": 122,
    "limpeza-de-banheiro": 121, "higiene-bucal": 103, "sabonetes": 111, "cabelo": 96,
    "refrigerantes": 45, "cervejas": 37,
}
MAX_PAGINAS = 60
MAX_POR_BUSCA = 20


def _pagina(link: str, numero: int, pagina: int) -> list[dict]:
    pedido = urllib.request.Request(
        f"{API}/{numero}/products?query[link]={link}&page={pagina}&order=relevance&save=false",
        headers={"User-Agent": "Mozilla/5.0 (robo de precos pessoal)", "Accept": "application/json"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(pedido, timeout=60) as r:
                return json.load(r).get("products") or []
        except Exception:
            if tentativa == 2:
                raise
            pausa_educada(4, 8)


def _tem_em_sorocaba(p: dict) -> bool:
    return p.get("availability") == "in_stock" and any(
        str(i.get("branchId")) == LOJA and (i.get("totalAvailable") or 0) > 0 for i in p.get("inventory") or [])


def _categoria(link: str, numero: int) -> list[dict]:
    """As últimas páginas vêm vazias (são os produtos sem estoque), então para na primeira vazia."""
    produtos = []
    for n in range(1, MAX_PAGINAS + 1):
        lista = _pagina(link, numero, n)
        if not lista:
            break
        produtos += [p for p in lista if _tem_em_sorocaba(p) and p.get("name") and p.get("price")]
        pausa_educada(0.5, 1.2)
    return produtos


def _reais(valor: float) -> str:
    return f"R$ {valor:.2f}".replace(".", ",")


def _para_preco(p: dict, termo: str | None, em_oferta: bool) -> Preco:
    preco, normal, obs = round(p["price"], 2), None, []
    especiais = {q.get("template"): q.get("price") for q in p.get("promotions") or []}
    if especiais.get("DESCONTOU"):
        normal, preco = preco, especiais["DESCONTOU"]
    if especiais.get("DESCONTOU_PLUS"):
        obs.append(f"{_reais(especiais['DESCONTOU_PLUS'])} com o Cartão Tenda")

    promocao = p.get("promotion") or {}
    if promocao.get("price"):
        if promocao.get("type") == "Desconto Percentual X":
            normal, preco = normal or preco, promocao["price"]
        elif promocao.get("type") == "X% Off na Y unidade":
            obs.append(f"{promocao['x']:.0f}% de desconto na {promocao['y']:.0f}ª unidade "
                       f"(sai {_reais(promocao['price'])} cada)")

    no_cartao = any(r.startswith("No cartão Tenda") for r in p.get("rules") or [])
    for faixa in p.get("wholesalePrices") or []:
        obs.append(f"{_reais(faixa['price'])} a partir de {faixa['minQuantity']} unidades"
                   + (" ou no Cartão Tenda" if no_cartao else ""))
    if p.get("priceKg"):
        obs.append(f"Peso médio {p['weight']:g} kg".replace(".", ","))
    return Preco(
        mercado_id=MERCADO_ID,
        produto=p["name"],
        marca=p.get("brand"),
        preco=preco,
        preco_normal=normal if normal and normal > preco else None,
        em_promocao=em_oferta or bool(normal and normal > preco),
        preco_por_kg_l=p.get("priceKg"),
        observacao="; ".join(obs) or None,
        link=f"{SITE}/produto/{p['token']}" if p.get("token") else None,
        termo_busca=termo,
    ).completar()


def coletar(navegador, termos: list[str], com_ofertas: bool = True) -> list[Preco]:
    """navegador não é usado aqui (o Tenda responde sem abrir página)."""
    ofertas = {p["id"]: p for p in _categoria(*OFERTAS)} if com_ofertas else {}
    catalogo = dict(ofertas)
    for link, numero in CATEGORIAS.items():
        try:
            catalogo.update({p["id"]: p for p in _categoria(link, numero)})
        except Exception:
            pausa_educada(5, 10)   # esta categoria falhou; segue para a próxima
    for p in catalogo.values():
        p["_palavras"] = palavras(p["name"])

    resultado, usados = [], set()
    for termo in termos:
        for p in escolher(termo, catalogo, set(ofertas))[:MAX_POR_BUSCA]:
            usados.add(p["id"])
            resultado.append(_para_preco(p, termo, p["id"] in ofertas))
    resultado += [_para_preco(p, None, True) for i, p in ofertas.items() if i not in usados]
    return resultado
