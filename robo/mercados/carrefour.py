"""Robô do Carrefour (mercado.carrefour.com.br).

Para cada item da cesta, abre a busca do site e lê os cartões de produto:
preço atual, preço antigo riscado (quando está em promoção) e preço de atacado.
"""

from urllib.parse import quote

from comum import Preco, ler_reais, pausa_educada

MERCADO_ID = "carrefour"
SITE = "https://mercado.carrefour.com.br"
MAX_POR_BUSCA = 20

# Código que roda dentro da página e devolve os dados de cada cartão de produto.
_LER_CARTOES = """
() => [...document.querySelectorAll('[data-testid="search-product-card"]')].map(card => {
  const texto = sel => card.querySelector(sel)?.textContent?.trim() || null;
  const tudo = card.innerText;
  const atacado = tudo.match(/A partir de (\\d+) unidades[\\s\\S]*?(R\\$\\s*[\\d.,]+)/i);
  const selo = [...card.querySelectorAll('span.block.truncate')].map(e => e.textContent.trim()).join(' | ');
  return {
    nome: texto('h2'),
    preco: texto('span.text-price-default'),
    preco_antigo: texto('span.line-through'),
    atacado_qtd: atacado ? atacado[1] : null,
    atacado_preco: atacado ? atacado[2] : null,
    selo: selo || null,
    link: card.getAttribute('href'),
  };
})
"""


def _buscar(pagina, termo: str) -> list[Preco]:
    pagina.goto(f"{SITE}/busca/{quote(termo)}", wait_until="domcontentloaded", timeout=60000)
    try:
        pagina.wait_for_selector('[data-testid="search-product-card"]', timeout=20000)
    except Exception:
        return []  # busca sem resultado
    precos = []
    for c in pagina.evaluate(_LER_CARTOES)[:MAX_POR_BUSCA]:
        valor = ler_reais(c["preco"])
        if not c["nome"] or valor is None:
            continue
        obs = []
        if c["atacado_qtd"] and c["atacado_preco"]:
            obs.append(f"{c['atacado_preco']} cada a partir de {c['atacado_qtd']} unidades")
        if c["selo"]:
            obs.append(c["selo"])
        precos.append(Preco(
            mercado_id=MERCADO_ID,
            produto=c["nome"],
            preco=valor,
            preco_normal=ler_reais(c["preco_antigo"]),
            observacao="; ".join(obs) or None,
            link=SITE + c["link"] if c["link"] else None,
            termo_busca=termo,
        ).completar())
    return precos


def coletar(navegador, termos: list[str]) -> list[Preco]:
    pagina = navegador.new_page()
    resultado = []
    for termo in termos:
        resultado += _buscar(pagina, termo)
        pausa_educada()
    pagina.close()
    return resultado
