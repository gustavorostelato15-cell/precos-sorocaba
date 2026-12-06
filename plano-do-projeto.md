# Plano do projeto: app de preços de supermercado em Sorocaba

Versão 1 do plano, de 06/12/2026, para aprovação.
Base: [levantamento-mercados.md](levantamento-mercados.md).

## 1. A ideia em uma frase

Todo dia de manhã, um robô junta os preços e as promoções dos mercados de Sorocaba num banco de dados.
No celular, você digita o produto e vê, do mais barato para o mais caro, quanto custa em cada mercado.

## 2. As peças (e onde cada uma fica)

```
 [Sites e encartes dos mercados]
            |
            v
 (1) ROBÔ DIÁRIO ----> (2) IA lê encartes em imagem
            |                    |
            v                    v
        (3) BANCO DE PREÇOS (na internet)
            |
            v
        (4) APP NO CELULAR (pesquisa, ofertas, mercados)
```

| Peça | O que faz | Tecnologia | Onde roda | Custo |
|---|---|---|---|---|
| 1. Robô diário | Abre o site de cada mercado (com CEP de Sorocaba), copia produto, preço, preço normal e validade | Python + Playwright (navegador automático) | GitHub Actions: roda sozinho todo dia às 6h, mesmo com seu PC desligado | Grátis |
| 2. Leitor de encartes | Transforma a imagem do encarte (Assaí, Bom Lugar, Tauste) numa tabela de preços | IA com visão (Gemini Flash, a mesma conta que você já usa; Claude como alternativa) | Junto com o robô | Grátis a poucos reais por mês |
| 3. Banco de preços | Guarda tudo com data e hora, e também o histórico | Supabase (banco de dados na nuvem) | Internet | Grátis no plano inicial |
| 4. App | Telas do celular; instala pelo navegador como um app (PWA) | React (páginas web modernas) | Hospedagem gratuita (Cloudflare Pages ou Vercel) | Grátis |

**Custo total esperado: de R$ 0 a uns R$ 20 por mês** (só se a IA dos encartes passar da cota gratuita).

## 3. Telas do app

1. **Pesquisa (tela inicial).** Uma barra grande: "o que você quer comprar?". O resultado mostra um cartão por mercado:
   - nome do produto e marca;
   - **preço da promoção** em destaque e o preço normal riscado, quando houver;
   - **preço por kg ou litro**, para comparar tamanhos diferentes;
   - validade da oferta e origem (site ou encarte);
   - "atualizado hoje às 6h10".

   Filtros: só promoções, por mercado, e ordenar por preço total ou por preço por kg.
2. **Ofertas do dia.** As maiores promoções de hoje, separadas por categoria (carnes, mercearia, limpeza, hortifrúti...).
3. **Mercados.** A lista de mercados, cada um com o selo "atualizado hoje", "atrasado" ou "com erro". Assim você sabe em que pode confiar.
4. **Enviar encarte** (fase 3). Você tira foto ou manda o print de um encarte (Instagram, WhatsApp, papel), e a IA cadastra os preços.
5. **Minha lista** (fase 5). Você cola a lista de compras e o app diz o mercado mais barato para a lista inteira. Também mostra a melhor divisão entre dois mercados.

## 4. O que o robô coleta de cada mercado

As lojas online têm milhares de produtos. Copiar tudo todo dia seria lento e pesado para os sites. Então o robô coleta duas coisas:

- **Todas as ofertas** de cada mercado (páginas de promoção e encartes).
- **A "cesta da família"**: uma lista com cerca de 100 a 150 produtos que vocês compram sempre (arroz, feijão, café, leite, carne...). O robô pesquisa esses itens todo dia em cada mercado. É assim que entra o **preço normal**, mesmo quando o produto não está em promoção.

O desafio mais difícil é que cada mercado escreve o mesmo produto de um jeito ("Arroz Camil T1 5kg" ou "Arroz Branco Camil Tipo 1 Pacote 5 Kg"). A solução:

- a pesquisa ignora acento, maiúscula e ordem das palavras;
- o robô separa marca, tamanho e unidade e calcula o preço por kg ou litro;
- com o tempo, a IA agrupa as versões do mesmo produto.

## 5. Fases de construção

Cada fase termina com algo que você já consegue usar.

| Fase | Entrega | Mercados |
|---|---|---|
| **0. Preparação** | Contas criadas (GitHub e Supabase), pasta do projeto organizada | — |
| **1. Primeira versão** | Robô + banco + app com a **pesquisa** funcionando no seu celular | Carrefour e Tenda (já testados) |
| **2. Mais mercados** | Robôs para as outras lojas online + tela "Mercados" com status | Atacadão, Pão de Açúcar, Covabra, Barbosa, Oba |
| **3. Encartes** | IA lendo encartes em imagem + botão "enviar encarte" + tela "Ofertas do dia" | Assaí, Bom Lugar, Tauste + qualquer encarte enviado |
| **4. Os que faltam** | Confirmar sites e lojas em Sorocaba e incluir os que forem possíveis | Santo, Boa, Higa, Enxuto, Sonda, Confiança, Lopes |
| **5. Extras** | Lista de compras, histórico ("é promoção mesmo?"), alertas de preço | Todos |

## 6. Como você acompanha

- Toda a programação fica comigo. A cada fase, eu explico em português simples o que foi feito e mostro o app funcionando.
- O código fica no GitHub, que guarda cada versão e permite voltar atrás se algo quebrar.
- Cada pasta do projeto vai ter um arquivo "LEIA-ME" curto explicando o que tem dentro.
- O robô gera um relatório diário (quais mercados deram certo e quais falharam). Se um site mudar e o robô quebrar, o app mostra "com erro" naquele mercado, e eu conserto.

## 7. Cuidados

- **Uso pessoal e com educação:** o robô visita cada site uma vez por dia, devagar, sem login e sem passar por bloqueios. Se um site bloquear o acesso automático, o mercado entra pelo encarte ou pelo envio manual.
- **Preço do site pode não valer na loja:** muitos mercados avisam que o preço vale para a compra online e só no dia. O app sempre mostra a origem e a hora da coleta.
- **Chaves e senhas:** chaves da IA e do banco ficam guardadas como "segredos" no GitHub e no Supabase, nunca escritas no código.

## 8. O que eu preciso de você antes de começar

1. **Criar duas contas gratuitas** (eu guio passo a passo; senha e código de verificação ficam com você):
   - GitHub (github.com);
   - Supabase (supabase.com).
2. **Um CEP de Sorocaba** para os preços. Pode ser o da sua casa ou só o do seu bairro.
3. **A cesta da família**: os produtos que vocês sempre compram. Pode ser uma lista simples, uma foto de nota fiscal ou um print de uma lista antiga. Se preferir, eu monto uma lista inicial e você corta ou acrescenta.
