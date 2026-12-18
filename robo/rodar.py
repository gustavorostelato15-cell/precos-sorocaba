"""Roda o robô de preços.

Uso (dentro da pasta robo):
    .venv\\Scripts\\python rodar.py                  # todos os mercados, cesta inteira
    .venv\\Scripts\\python rodar.py --limite 3       # teste rápido: só 3 itens da cesta
    .venv\\Scripts\\python rodar.py --mercados tenda --sem-ofertas

Resultado: robo/saida/precos-AAAA-MM-DD.json e um resumo na tela.
Se o .env tiver a chave do Supabase, os preços também vão para o banco
(use --sem-banco para não gravar).
"""

import argparse
import csv
import json
import time
import traceback
from datetime import date, datetime
from pathlib import Path

from contextlib import nullcontext

from playwright.sync_api import sync_playwright

import banco
from mercados import atacadao, carrefour, confianca, domolivio, higa, oba, paodeacucar, tenda

PASTA = Path(__file__).parent
CESTA = PASTA.parent / "cesta-da-familia.csv"
SAIDA = PASTA / "saida"

MERCADOS = {"carrefour": carrefour, "tenda": tenda, "atacadao": atacadao, "paodeacucar": paodeacucar, "oba": oba, "confianca": confianca, "higa": higa, "domolivio": domolivio}
# O Carrefour mostra uma tela de verificação anti-robô ("Um momento…") para navegadores
# automáticos. O projeto respeita esse bloqueio: o Carrefour não roda por padrão e vai
# entrar pelo encarte/envio manual. Só roda se pedir: --mercados carrefour
PADRAO = ["tenda", "atacadao", "paodeacucar", "oba", "confianca", "higa", "domolivio"]


def ler_cesta() -> list[str]:
    with open(CESTA, encoding="utf-8") as f:
        return [linha["termo"].strip() for linha in csv.DictReader(f) if linha["termo"].strip()]


def main():
    args = argparse.ArgumentParser(description="Robô de preços de Sorocaba")
    args.add_argument("--mercados", nargs="*", default=PADRAO, choices=list(MERCADOS), help="quais mercados rodar")
    args.add_argument("--limite", type=int, help="usar só os N primeiros itens da cesta (teste)")
    args.add_argument("--sem-ofertas", action="store_true", help="pular páginas de ofertas")
    args.add_argument("--ver", action="store_true", help="mostrar o navegador na tela")
    args.add_argument("--sem-banco", action="store_true", help="não gravar no Supabase (só no arquivo)")
    args.add_argument("--so-o-que-falta", action="store_true",
                      help="ler só os mercados ainda não lidos hoje (usado na rotina do GitHub)")
    opcoes = args.parse_args()
    usar_banco = banco.configurado() and not opcoes.sem_banco
    if not usar_banco:
        print("Aviso: não vou gravar no banco (sem chave no .env ou --sem-banco).")

    if opcoes.so_o_que_falta and usar_banco:
        agora = datetime.now()
        if agora.hour < 1:   # espera a 1h em vez de desistir: o GitHub pode não chamar de novo no dia
            print("Esperando dar 1h, quando os preços do dia novo já estão no ar.")
            time.sleep((60 - agora.minute) * 60)
        resolvidos = banco.mercados_resolvidos_hoje()
        opcoes.mercados = [m for m in opcoes.mercados if m not in resolvidos]
        print("Falta ler hoje:", ", ".join(opcoes.mercados) or "nada")
        if not opcoes.mercados:
            return

    termos = ler_cesta()[: opcoes.limite] if opcoes.limite else ler_cesta()
    SAIDA.mkdir(exist_ok=True)
    todos, relatorio = [], []

    # Só o Carrefour precisa de navegador; os outros robôs leem direto, sem abrir página.
    # (Assim a rotina não quebra se o navegador do Playwright sumir numa atualização.)
    precisa_navegador = "carrefour" in opcoes.mercados
    with (sync_playwright() if precisa_navegador else nullcontext()) as pw:
        navegador = pw.chromium.launch(headless=not opcoes.ver) if pw else None
        contexto = navegador.new_context(locale="pt-BR", viewport={"width": 1366, "height": 900}) if navegador else None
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
            dicts = [p.como_dict() for p in precos]
            todos += dicts
            no_banco = "não"
            if usar_banco:
                try:
                    banco.salvar_mercado(nome, dicts, status, erro)
                    no_banco = "sim"
                except Exception as e:
                    no_banco = f"falhou ({e})"
            relatorio.append({
                "banco": no_banco,
                "mercado": nome, "status": status, "precos": len(precos),
                "promocoes": sum(p.em_promocao for p in precos),
                "segundos": round(time.time() - inicio), "erro": erro,
            })
        if navegador:
            navegador.close()

    arquivo = SAIDA / f"precos-{date.today().isoformat()}.json"
    arquivo.write_text(json.dumps({"relatorio": relatorio, "precos": todos},
                                  ensure_ascii=False, indent=1), encoding="utf-8")

    print("\nRESUMO")
    for r in relatorio:
        print(f"  {r['mercado']:10} {r['status']:5} {r['precos']:5} preços "
              f"({r['promocoes']} em promoção) em {r['segundos']} s"
              + f"  | banco: {r['banco']}"
              + (f"  ERRO: {r['erro']}" if r["erro"] else ""))
    print(f"Arquivo: {arquivo}")

    # Se algum mercado falhou, termina com erro para o GitHub avisar por e-mail
    if any(r["status"] != "ok" or r["banco"].startswith("falhou") for r in relatorio):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
