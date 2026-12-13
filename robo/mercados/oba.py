"""Robô do Oba Hortifruti (obahortifruti.com.br), loja Campolim, em Sorocaba (há outra na cidade: obasorocaba3, Além Ponte). O trabalho é feito em vtex.py.

Para achar a loja: https://www.obahortifruti.com.br/api/checkout/pub/regions?country=BRA&postalCode=...
"""

from mercados import vtex

LOJA = vtex.Loja(
    mercado_id="oba",
    site="https://www.obahortifruti.com.br",
    consultas="https://www.obahortifruti.com.br",
    codigo="obasorocaba2",
    cep="18047620",
    regiao="v2.B85727ABFB9F5BC593E3D90C7AD93C71",
)


def coletar(navegador, termos):
    """navegador não é usado aqui (o site responde sem abrir página)."""
    return vtex.coletar(LOJA, termos)
