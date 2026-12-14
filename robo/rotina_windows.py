"""Rotina diária no computador da família (Agendador de Tarefas do Windows).

A tarefa "Precos Sorocaba - robo diario" chama este arquivo com pythonw.exe, que não abre
janela. Ele lê só os mercados que ainda não foram lidos hoje (pelo GitHub, por exemplo) e
anota o que aconteceu em robo/saida/rotina.log.
"""

import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).parent
os.chdir(PASTA)
(PASTA / "saida").mkdir(exist_ok=True)
log = PASTA / "saida" / "rotina.log"
if log.exists() and log.stat().st_size > 500_000:   # não deixa o arquivo crescer para sempre
    log.unlink()

with open(log, "a", encoding="utf-8", buffering=1) as saida:
    sys.stdout = sys.stderr = saida
    print(f"\n===== {datetime.now():%d/%m/%Y %H:%M} =====")
    try:
        import rodar
        sys.argv = ["rodar.py", "--so-o-que-falta"]
        rodar.main()
    except SystemExit:
        print("Terminou com aviso: algum mercado falhou (veja acima).")
        raise
    except Exception:
        traceback.print_exc()
        raise
