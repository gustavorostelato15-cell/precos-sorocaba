# App de preços de supermercado (Sorocaba)

Pesquisa o preço de um produto em todos os mercados de Sorocaba, com as promoções do dia.

## O que tem em cada pasta

| Pasta / arquivo | O que é |
|---|---|
| `plano-do-projeto.md` | O plano aprovado: telas, peças, fases e custos |
| `levantamento-mercados.md` | Como cada mercado publica as ofertas |
| `cesta-da-familia.csv` | Produtos que a família sempre compra (o robô pesquisa esses todo dia) |
| `robo/` | O robô que visita os sites dos mercados e coleta os preços (Python) |
| `banco/` | A estrutura do banco de preços (Supabase) |
| `app/` | O app do celular (página instalável, React) |

## Em que fase estamos

- [x] Fase 0: preparação (pasta organizada; faltam as contas GitHub e Supabase)
- [ ] Fase 1: primeira versão (Carrefour e Tenda + pesquisa no celular)
- [ ] Fase 2: mais lojas online
- [ ] Fase 3: encartes em imagem com IA
- [ ] Fase 4: mercados que faltam confirmar
- [ ] Fase 5: lista de compras, histórico e alertas

## Regras do projeto

- Senhas e chaves **nunca** ficam escritas nos arquivos: ficam no arquivo `.env`
  (que não vai para o GitHub) ou nos "segredos" do GitHub/Supabase.
- O robô visita cada site no máximo uma vez por dia, sem login.
