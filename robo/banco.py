"""Grava os preços no banco (Supabase).

Usa a chave secreta do arquivo .env (SUPABASE_URL e SUPABASE_SERVICE_KEY).
Sem a chave, o robô continua funcionando e só salva o arquivo em robo/saida/.

Cada vez que um mercado é lido vira uma "coleta". O app mostra sempre a última
coleta que deu certo de cada mercado (a visão precos_atuais).
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
CHAVE = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
LOTE = 500  # quantos preços enviar por vez

# Colunas da tabela "precos" (o resto do Preco não vai para o banco)
COLUNAS = ("mercado_id", "produto", "marca", "quantidade", "unidade", "preco", "preco_normal",
           "preco_por_kg_l", "em_promocao", "observacao", "termo_busca", "origem", "link",
           "coletado_em", "validade_inicio", "validade_fim")


def configurado() -> bool:
    return bool(URL and CHAVE)


def _pedir(metodo: str, caminho: str, dados=None, retornar=False):
    cabecalhos = {"apikey": CHAVE, "Content-Type": "application/json",
                  "Prefer": "return=representation" if retornar else "return=minimal"}
    if CHAVE.startswith("eyJ"):  # chave do formato antigo
        cabecalhos["Authorization"] = f"Bearer {CHAVE}"
    corpo = json.dumps(dados, ensure_ascii=False).encode() if dados is not None else None
    pedido = urllib.request.Request(f"{URL}/rest/v1/{caminho}", data=corpo, method=metodo, headers=cabecalhos)
    try:
        with urllib.request.urlopen(pedido, timeout=60) as resposta:
            texto = resposta.read()
            return json.loads(texto) if texto else None
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Supabase respondeu {e.code}: {e.read().decode(errors='replace')[:300]}") from None


def mercados_resolvidos_hoje() -> set[str]:
    """Mercados que não precisam ser lidos de novo hoje: já deram certo ou já falharam 2 vezes.

    O dia do robô começa às 4h, para não contar uma leitura feita de madrugada com preço de ontem.
    """
    inicio = datetime.now().astimezone().replace(hour=4, minute=0, second=0, microsecond=0)
    desde = urllib.parse.quote(inicio.isoformat())
    coletas = _pedir("GET", f"coletas?select=mercado_id,status&inicio=gte.{desde}") or []
    certos = {c["mercado_id"] for c in coletas if c["status"] == "ok"}
    falhas = [c["mercado_id"] for c in coletas if c["status"] == "erro"]
    return certos | {m for m in falhas if falhas.count(m) >= 2}


def iniciar_coleta(mercado_id: str) -> int:
    return _pedir("POST", "coletas", {"mercado_id": mercado_id}, retornar=True)[0]["id"]


def gravar_precos(coleta_id: int, precos: list[dict]):
    linhas = [{**{c: p.get(c) for c in COLUNAS}, "coleta_id": coleta_id} for p in precos]
    for i in range(0, len(linhas), LOTE):
        _pedir("POST", "precos", linhas[i:i + LOTE])


def finalizar_coleta(coleta_id: int, status: str, qtd: int, erro: str | None):
    _pedir("PATCH", f"coletas?id=eq.{coleta_id}", {
        "status": status, "qtd_precos": qtd, "erro": erro,
        "fim": datetime.now().astimezone().isoformat(timespec="seconds"),
    })


def salvar_mercado(mercado_id: str, precos: list[dict], status: str, erro: str | None):
    """Grava uma coleta inteira. Só marca 'ok' depois que todos os preços entraram."""
    coleta = iniciar_coleta(mercado_id)
    try:
        if precos:
            gravar_precos(coleta, precos)
        finalizar_coleta(coleta, status, len(precos), erro)
    except Exception as e:
        finalizar_coleta(coleta, "erro", 0, f"falha ao gravar: {e}")
        raise
