"""Peças usadas por todos os robôs de mercado.

- Preco: o "formulário" de um preço encontrado.
- ler_reais: transforma "R$ 7,49" em 7.49.
- ler_tamanho: descobre o tamanho no nome ("Arroz 5kg" -> 5 kg).
- preco_por_kg_l: calcula o preço por kg ou litro, para comparar tamanhos.
"""

import random
import re
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class Preco:
    mercado_id: str
    produto: str
    preco: float                      # o que você paga (promoção, se houver)
    preco_normal: float | None = None # preço sem promoção, quando o site mostra
    em_promocao: bool = False
    marca: str | None = None
    quantidade: float | None = None
    unidade: str | None = None        # 'kg', 'l' ou 'un'
    preco_por_kg_l: float | None = None
    observacao: str | None = None     # ex.: "R$ 7,39 no Cartão Tenda"
    origem: str = "site"              # 'site', 'encarte' ou 'enviado'
    link: str | None = None
    termo_busca: str | None = None    # qual item da cesta trouxe este preço
    validade_inicio: str | None = None  # só nos folhetos (ex.: "2026-12-11")
    validade_fim: str | None = None
    coletado_em: str = field(default_factory=lambda: datetime.now().astimezone().isoformat(timespec="seconds"))

    def completar(self):
        """Preenche tamanho e preço por kg/litro a partir do nome do produto."""
        if self.quantidade is None:
            self.quantidade, self.unidade = ler_tamanho(self.produto)
            if self.unidade in ("kg", "l") and self.quantidade > 50:
                self.quantidade = self.unidade = None  # erro de digitação no site ("Patinho 500kg")
        if self.preco_por_kg_l is None:
            self.preco_por_kg_l = preco_por_kg_l(self.preco, self.quantidade, self.unidade)
        if self.preco_normal is not None and self.preco_normal > self.preco:
            self.em_promocao = True
        return self

    def como_dict(self):
        return asdict(self)


def ler_reais(texto: str | None) -> float | None:
    """'R$ 1.234,56' -> 1234.56. Devolve None se não achar preço."""
    if not texto:
        return None
    achado = re.search(r"(\d{1,3}(?:\.\d{3})*|\d+),(\d{2})", texto)
    if not achado:
        return None
    inteiro = achado.group(1).replace(".", "")
    return float(f"{inteiro}.{achado.group(2)}")


_UNIDADES = {
    "kg": ("kg", 1), "kilo": ("kg", 1), "quilo": ("kg", 1),
    "g": ("kg", 0.001), "gr": ("kg", 0.001), "grs": ("kg", 0.001), "gramas": ("kg", 0.001),
    "l": ("l", 1), "lt": ("l", 1), "lts": ("l", 1), "litro": ("l", 1), "litros": ("l", 1),
    "ml": ("l", 0.001),
}
_NUM = r"(\d+(?:[.,]\d+)?)"
_UN = r"(kg|kilo|quilo|gramas|grs|gr|g|litros|litro|lts|lt|l|ml)\b"


def ler_tamanho(nome: str) -> tuple[float | None, str | None]:
    """Descobre o tamanho total no nome. 'Leve 12 Pague 10' é ignorado.

    'Arroz 5kg' -> (5, 'kg'); 'Cerveja Lata 350ml' -> (0.35, 'l');
    'Pack 12x350ml' -> (4.2, 'l'); 'Ovos 30 unidades' -> (30, 'un').
    """
    texto = nome.lower().replace(" ", " ")

    multi = re.search(rf"(\d+)\s*(?:x|un\s*x|unidades\s*x)\s*{_NUM}\s*{_UN}", texto)
    if multi:
        vezes = int(multi.group(1))
        valor = float(multi.group(2).replace(",", "."))
        unidade, fator = _UNIDADES[multi.group(3)]
        return round(vezes * valor * fator, 4), unidade

    simples = re.findall(rf"{_NUM}\s*{_UN}", texto)
    if simples:
        valor, un = simples[-1]
        unidade, fator = _UNIDADES[un]
        return round(float(valor.replace(",", ".")) * fator, 4), unidade

    contagem = re.search(r"(\d+)\s*(unidades|unid|un|rolos|ovos)\b", texto)
    if contagem:
        return float(contagem.group(1)), "un"
    return None, None


def preco_por_kg_l(preco: float | None, quantidade: float | None, unidade: str | None) -> float | None:
    if not preco or not quantidade or unidade not in ("kg", "l"):
        return None
    return round(preco / quantidade, 2)


def sem_acento(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def relevante(termo: str, produto: str) -> bool:
    """Descarta resultados que não têm nada a ver com a busca.

    A primeira palavra da busca precisa aparecer no nome: na busca 'feijao preto 1kg',
    'Chocotrio Nestlé' é descartado e 'Feijão Preto Kicaldo' fica.
    """
    palavras = [p for p in re.findall(r"[a-z]+", sem_acento(termo)) if len(p) > 2]
    return not palavras or palavras[0] in sem_acento(produto)


def limpar_texto(texto: str | None) -> str | None:
    """Arruma espaços: 'No Cartão TendaR$ 7,99 un' -> 'No Cartão Tenda R$ 7,99 un'."""
    if not texto:
        return texto
    texto = re.sub(r"(?<=\S)(R\$)", r" \1", texto)
    texto = re.sub(r"(un|unidades)(?=R\$)", r"\1 ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def pausa_educada(minimo: float = 1.5, maximo: float = 3.5):
    """Espera um pouco entre páginas para não sobrecarregar o site do mercado."""
    time.sleep(random.uniform(minimo, maximo))


def palavras(texto: str) -> list[str]:
    """'Óleo de Soja 900 ml' -> ['oleo', 'de', 'soja', '900ml']"""
    texto = re.sub(r"(\d)\s+(kg|g|ml|l|litros?|unidades|rolos)\b", r"\1\2", sem_acento(texto))
    texto = re.sub(r"(\d)litros?\b", r"\1l", texto)
    texto = re.sub(r"mu[cz]+arela", "mussarela", texto)   # muçarela, muzzarela
    return re.findall(r"[a-z0-9]+(?:,\d+[a-z]*)?", texto)


def escolher(termo: str, catalogo: dict[str, dict], ofertas: set[str]) -> list[dict]:
    """Produtos que têm todas as palavras do termo; primeiro os de mesmo tamanho e os em oferta."""
    todas = palavras(termo)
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
