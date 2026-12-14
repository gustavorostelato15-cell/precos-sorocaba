# Robô de preços

Programa em Python que abre o site de cada mercado com um navegador automático (Playwright),
copia produto, preço, preço normal e validade, e (em breve) grava no banco de preços.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `rodar.py` | Liga o robô: lê a cesta, roda cada mercado, salva o resultado e mostra um resumo |
| `comum.py` | Peças comuns: ler "R$ 7,49", descobrir o tamanho ("5kg"), calcular preço por kg/litro |
| `banco.py` | Grava os preços no Supabase (usa a chave secreta do `.env`; sem ela, só salva o arquivo) |
| `mercados/tenda.py` | Robô do Tenda Atacado: todas as ofertas e as categorias, só o que tem estoque em Sorocaba |
| `mercados/atacadao.py` | Robô do Atacadão, loja Sorocaba Campolim (funcionando; não precisa de navegador) |
| `mercados/paodeacucar.py` | Robô do Pão de Açúcar, loja 0660 Campolim (funcionando; não precisa de navegador) |
| `mercados/vtex.py` | Parte comum das lojas na plataforma VTEX |
| `mercados/oba.py` | Robô do Oba Hortifruti, loja Campolim (funcionando; usa o vtex.py) |
| `mercados/domolivio.py` | Robô do Dom Olívio, loja Sorocaba (funcionando; usa o vtex.py) |
| `mercados/confianca.py` | Robô do Confiança, preços de Sorocaba (funcionando; usa as categorias, porque o site pede para robôs não usarem a busca) |
| `mercados/higa.py` | Leitor dos folhetos em PDF do Higa (funcionando; só entram ofertas que valem no dia) |
| `mercados/carrefour.py` | Robô do Carrefour (pronto, mas o site bloqueia robôs; não roda por padrão) |
| `saida/` | Resultado de cada dia em `precos-AAAA-MM-DD.json` (não vai para o GitHub) |

## Como rodar no seu computador

Abra o PowerShell na pasta `robo` e rode:

```
.venv\Scripts\python rodar.py --limite 5
```

`--limite 5` usa só os 5 primeiros itens da cesta (teste rápido). Sem ele, usa a cesta inteira.
Os preços vão para o banco automaticamente; `--sem-banco` grava só no arquivo.

## Pendências

- Rodar sozinho uma vez por dia: GitHub Actions e, neste computador, a tarefa do Windows
  "Precos Sorocaba - robo diario" (6h30, `rotina_windows.py`, anota em `saida/rotina.log`).
