"""Robô do Dom Olívio (domolivio.com.br), loja Sorocaba (Av. Antônio Carlos Comitre, 245). O trabalho é feito em vtex.py.

Para achar a loja: https://secure.domolivio.com.br/api/checkout/pub/regions?country=BRA&postalCode=...
"""

from mercados import vtex

LOJA = vtex.Loja(
    mercado_id="domolivio",
    site="https://www.domolivio.com.br",
    consultas="https://secure.domolivio.com.br",
    codigo="domolivio024",
    cep="18047620",
    regiao="v2.863FFAD1A349D408D693E28404558F9B",
)


def coletar(navegador, termos):
    """navegador não é usado aqui (o site responde sem abrir página)."""
    return vtex.coletar(LOJA, termos)
