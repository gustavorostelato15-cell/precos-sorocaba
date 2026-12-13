"""Leitura das lojas que usam a plataforma VTEX (Oba e Dom Olívio).

Para cada item da cesta são dois passos, com calma e sem abrir navegador:
1. procurar os produtos na consulta pública do site (preço e preço antigo, se houver);
2. perguntar à loja de Sorocaba quais deles estão disponíveis, porque a busca também
   mostra produtos esgotados.

O que é vendido por kg (frutas, carnes, queijos) fica com o preço do kg, e a observação
diz quanto sai a menor porção.
"""

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

from comum import Preco, pausa_educada, relevante

MAX_POR_BUSCA = 20


@dataclass
class Loja:
    mercado_id: str
    site: str        # endereço das páginas de produto
    consultas: str   # endereço que responde às consultas (às vezes é o mesmo)
    codigo: str      # "seller" da loja de Sorocaba
    cep: str         # CEP da própria loja (público)
    regiao: str      # código que o site dá para essa região


def _pedir(loja: Loja, caminho: str, dados: dict | None = None) -> dict:
    corpo = json.dumps(dados).encode() if dados is not None else None
    pedido = urllib.request.Request(loja.consultas + caminho, data=corpo, headers={
        "User-Agent": "Mozilla/5.0 (robo de precos pessoal)",
        "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return json.load(r)


def _buscar(loja: Loja, termo: str) -> list[dict]:
    parametros = urllib.parse.urlencode({"query": termo, "count": MAX_POR_BUSCA, "page": 1, "regionId": loja.regiao})
    return _pedir(loja, f"/api/io/_v/api/intelligent-search/product_search/trade-policy/1?{parametros}").get("products") or []


def _disponiveis(loja: Loja, produtos: list[dict]) -> dict[str, float]:
    """Devolve {código do item: quanto custa a menor porção} só do que há na loja."""
    itens = [{"id": p["items"][0]["itemId"], "quantity": 1, "seller": loja.codigo} for p in produtos]
    if not itens:
        return {}
    resposta = _pedir(loja, "/api/checkout/pub/orderForms/simulation?sc=1",
                      {"items": itens, "postalCode": loja.cep, "country": "BRA"})
    return {i["id"]: i["sellingPrice"] / 100 for i in resposta["items"]
            if i.get("availability") == "available" and i.get("sellingPrice")}


def _ler_produto(loja: Loja, p: dict, porcao: float, termo: str) -> Preco | None:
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
        mercado_id=loja.mercado_id,
        produto=p["productName"],
        marca=p.get("brand"),
        preco=preco,
        preco_normal=normal if normal and normal > preco else None,
        quantidade=1.0 if por_kg else None,
        unidade="kg" if por_kg else None,
        observacao=obs,
        link=f"{loja.site}/{p['linkText']}/p" if p.get("linkText") else None,
        termo_busca=termo,
    ).completar()


def coletar(loja: Loja, termos: list[str]) -> list[Preco]:
    resultado = []
    for termo in termos:
        achados = []
        for _tentativa in range(2):
            try:
                produtos = [p for p in _buscar(loja, termo) if relevante(termo, p["productName"])]
                na_loja = _disponiveis(loja, produtos)
                achados = [x for p in produtos if (cod := p["items"][0]["itemId"]) in na_loja
                           and (x := _ler_produto(loja, p, na_loja[cod], termo))]
                break
            except Exception:
                pausa_educada(5, 10)
        resultado += achados
        pausa_educada()
    return resultado
