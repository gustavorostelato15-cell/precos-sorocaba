"""Roda o robô de preços.

Uso (dentro da pasta robo):
    .venv\\Scripts\\python rodar.py                  # todos os mercados, cesta inteira
    .venv\\Scripts\\python rodar.py --limite 3       # teste rápido: só 3 itens da cesta
    .venv\\Scripts\\python rodar.py --mercados tenda --sem-ofertas

Resultado: robo/saida/precos-AAAA-MM-DD.json e um resumo na tela.
(Na fase 1, quando o Supabase estiver pronto, os preços também vão para o banco.)
"""

import argparse
import csv
import json
import time
import traceback
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

from mercados import carrefour, tenda

PASTA = Path(__file__).parent
CESTA = PASTA.parent / "cesta-da-familia.csv"
SAIDA = PASTA / "saida"

MERCADOS = {"carrefour": carrefour, "tenda": tenda}
# O Carrefour mostra uma tela de verificação anti-robô ("Um momento…") para navegadores
# automáticos. O projeto respeita esse bloqueio: o Carrefour não roda por padrão e vai
# entrar pelo encarte/envio manual. Só roda se pedir: --mercados carrefour
PADRAO = ["tenda"]


def ler_cesta() -> list[str]:
    with open(CESTA, encoding="utf-8") as f:
        return [linha["termo"].strip() for linha in csv.DictReader(f) if linha["termo"].strip()]


def main():
    args = argparse.ArgumentParser(description="Robô de preços de Sorocaba")
    args.add_argument("--mercados", nargs="*", default=PADRAO, choices=list(MERCADOS), help="quais mercados rodar")
    args.add_argument("--limite", type=int, help="usar só os N primeiros itens da cesta (teste)")
    args.add_argument("--sem-ofertas", action="store_true", help="pular páginas de ofertas")
    args.add_argument("--ver", action="store_true", help="mostrar o navegador na tela")
    opcoes = args.parse_args()

    termos = ler_cesta()[: opcoes.limite] if opcoes.limite else ler_cesta()
    SAIDA.mkdir(exist_ok=True)
    todos, relatorio = [], []

    with sync_playwright() as pw:
        navegador = pw.chromium.launch(headless=not opcoes.ver)
        contexto = navegador.new_context(locale="pt-BR", viewport={"width": 1366, "height": 900})
        for nome in opcoes.mercados:
            modulo = MERCADOS[nome]
            inicio = time.time()
            try:
                if nome == "tenda":
                    precos = modulo.coletar(contexto, termos, com_ofertas=not opcoes.sem_ofertas)
                else:
                    precos = modulo.coletar(contexto, termos)
                status, erro = ("ok" if precos else "erro"), (None if precos else "nenhum preço encontrado")
            except Exception as e:
                precos, status, erro = [], "erro", f"{type(e).__name__}: {e}"
                traceback.print_exc()
            todos += [p.como_dict() for p in precos]
            relatorio.append({
                "mercado": nome, "status": status, "precos": len(precos),
                "promocoes": sum(p.em_promocao for p in precos),
                "segundos": round(time.time() - inicio), "erro": erro,
            })
        navegador.close()

    arquivo = SAIDA / f"precos-{date.today().isoformat()}.json"
    arquivo.write_text(json.dumps({"relatorio": relatorio, "precos": todos},
                                  ensure_ascii=False, indent=1), encoding="utf-8")

    print("\nRESUMO")
    for r in relatorio:
        print(f"  {r['mercado']:10} {r['status']:5} {r['precos']:5} preços "
              f"({r['promocoes']} em promoção) em {r['segundos']} s"
              + (f"  ERRO: {r['erro']}" if r["erro"] else ""))
    print(f"Arquivo: {arquivo}")


if __name__ == "__main__":
    main()
