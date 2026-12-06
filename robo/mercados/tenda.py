"""Robô do Tenda Atacado (tendaatacado.com.br).

Faz duas coisas:
1. Lê a página "Promoções e Ofertas" (todas as páginas dela).
2. Pesquisa cada item da cesta da família.

O Tenda mostra: preço normal, preço "Descontou" (promoção), preço no Cartão Tenda
e preço de atacado ("a partir de N unidades"). O que não é o preço principal vai
para a observação.
"""

from urllib.parse import quote

from comum import Preco, ler_reais, limpar_texto, pausa_educada, relevante

MERCADO_ID = "tenda"
SITE = "https://www.tendaatacado.com.br"
MAX_POR_BUSCA = 20
# PENDENTE: a página de ofertas tem 40 páginas (790 produtos), mas o endereço "?page=N"
# sempre devolve a página 1 — as outras carregam por dentro do site. Por enquanto o robô
# lê só a 1ª página de ofertas; os itens da cesta são pesquisados um a um.
MAX_PAGINAS_OFERTAS = 1

_LER_CARTOES = """
() => [...document.querySelectorAll('a.showcase-card-content')].map(card => {
  const texto = sel => card.querySelector(sel)?.textContent?.replace(/\\s+/g, ' ').trim() || null;
  const desc = card.querySelector('.DescontouComponent');
  const atacado = card.querySelector('.PriceQtdComponent');
  return {
    nome: texto('h3'),
    preco_simples: texto('.SimplePriceComponent'),
    preco_descontou: desc ? desc.querySelector(':scope > .price')?.textContent : null,
    preco_cartao_descontou: desc ? desc.querySelector('.DescontouPLus .price')?.textContent : null,
    cartao: atacado ? atacado.querySelector('.top-message')?.textContent?.replace(/\\s+/g, ' ').trim() : null,
    atacado: atacado ? atacado.querySelector('.bottom-message')?.textContent?.replace(/\\s+/g, ' ').trim() : null,
    valor_kg: texto('.WeightInfoComponent'),
    link: card.getAttribute('href'),
  };
})
"""


def _ler_pagina(pagina, termo: str | None) -> list[Preco]:
    try:
        pagina.wait_for_selector("a.showcase-card-content", timeout=20000)
    except Exception:
        return []
    precos = []
    for c in pagina.evaluate(_LER_CARTOES):
        normal = ler_reais(c["preco_simples"])
        descontou = ler_reais(c["preco_descontou"])
        valor = descontou or normal
        if not c["nome"] or valor is None:
            continue
        obs = []
        if c["preco_cartao_descontou"]:
            obs.append(f"{c['preco_cartao_descontou'].strip()} com o Cartão Tenda")
        if c["cartao"]:
            obs.append(limpar_texto(c["cartao"]))
        if c["atacado"]:
            obs.append(limpar_texto(c["atacado"]))
        p = Preco(
            mercado_id=MERCADO_ID,
            produto=c["nome"],
            preco=valor,
            preco_normal=normal if descontou and normal else None,
            em_promocao=bool(descontou),
            observacao="; ".join(obs) or None,
            link=SITE + c["link"] if c["link"] else None,
            termo_busca=termo,
        )
        # Itens vendidos por peso: o site já informa o valor do kg
        if c["valor_kg"] and "kg" in c["valor_kg"].lower():
            p.preco_por_kg_l = ler_reais(c["valor_kg"].split("Valor do kg")[-1])
            p.observacao = "; ".join(filter(None, [p.observacao, limpar_texto(c["valor_kg"])]))
        precos.append(p.completar())
    return precos


def _ofertas(pagina) -> list[Preco]:
    resultado, vistos = [], set()
    for n in range(1, MAX_PAGINAS_OFERTAS + 1):
        pagina.goto(f"{SITE}/promocoes-e-ofertas?page={n}", wait_until="domcontentloaded", timeout=60000)
        novos = [p for p in _ler_pagina(pagina, None) if p.link not in vistos]
        if not novos:
            break  # acabaram as páginas
        for p in novos:
            p.em_promocao = True
            vistos.add(p.link)
        resultado += novos
        pausa_educada()
    return resultado


def coletar(navegador, termos: list[str], com_ofertas: bool = True) -> list[Preco]:
    pagina = navegador.new_page()
    resultado = _ofertas(pagina) if com_ofertas else []
    for termo in termos:
        achados = []
        for _tentativa in range(2):  # se a página demorar, tenta mais uma vez
            pagina.goto(f"{SITE}/busca?q={quote(termo)}", wait_until="domcontentloaded", timeout=60000)
            achados = [p for p in _ler_pagina(pagina, termo) if relevante(termo, p.produto)]
            if achados:
                break
            pausa_educada()
        resultado += achados[:MAX_POR_BUSCA]
        pausa_educada()
    pagina.close()
    return resultado
