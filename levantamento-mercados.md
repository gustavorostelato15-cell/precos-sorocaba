# Levantamento dos mercados de Sorocaba (06/12/2026)

Como cada rede publica as ofertas hoje e como o robô do app vai ler cada uma.

Legenda da coluna "Etapa":
- **1**: leitura automática fácil (preços em texto no site, aberto num navegador automático)
- **2**: encarte em imagem/PDF (o robô baixa e a IA lê os preços)
- **3**: falta confirmar o site ou as lojas em Sorocaba
- **Manual**: sem site com ofertas; entra pelo botão "enviar encarte" (foto/print)

| Mercado | Onde ficam as ofertas | Formato | Preço normal? | Loja em Sorocaba | Etapa |
|---|---|---|---|---|---|
| Carrefour | mercado.carrefour.com.br (busca) | Texto no site, mas **bloqueia robôs** (tela "Um momento…" para navegador automático, testado em 06/12). O projeto respeita o bloqueio | Sim, catálogo completo | Sim (Campolim e Av. Ipanema) | Manual / encarte |
| Tenda Atacado | tendaatacado.com.br/promocoes-e-ofertas | Texto no site (790 produtos em oferta, preços aparecem no navegador) | Sim, loja online | A confirmar | 1 |
| Atacadão | atacadao.com.br (busca) | Loja online, loja escolhida por CEP. **Robô pronto (09/12)**, lê a consulta pública do site | Sim, + preço de atacado (a partir de N unid.) | Sim (Sorocaba Campolim) | 1 ✅ |
| Pão de Açúcar | paodeacucar.com | Loja online, loja escolhida por CEP. **Robô pronto (09/12)**, lê a consulta pública do site | Sim, + "leve 3 pague 2" e "2ª unidade com desconto" | Sim (0660 Campolim) | 1 ✅ |
| Covabra | covabra.com.br + /jornal-de-ofertas | Loja online com % de desconto + jornal de ofertas | Sim | **Não** (conferido 09/12: sem loja em Sorocaba, site não entrega nem tem retirada no CEP) | fora |
| Barbosa | barbosasupermercados.com.br/tabloides | Loja online (preços da Loja Taboão, Guarulhos; busca criptografada) + tabloides | Sim | Tem 2 lojas em Sorocaba (Av. Itavuvu e Av. Dom Aguirre), mas o site não deixou escolher loja por CEP (conferido 09/12) | pendente |
| Oba Hortifruti | obahortifruti.com.br | Loja online por CEP. **Robô pronto (12/12)**, lê a consulta pública do site e descarta o que está esgotado | Sim, "de/por" | Sim (Campolim, usada pelo robô, e Além Ponte) | 1 ✅ |
| Assaí Atacadista | assai.com.br/ofertas (já abre na loja Sorocaba Santa Rosália) | **Imagens do jornal** (3 páginas), com validade escrita (ex.: 04/12 a 06/12/2026) | Não | Sim, várias lojas | 2 |
| Rede Bom Lugar | redebomlugar.com.br/ofertas | **Imagens** "Ofertas da semana"; também tem mercadoonline.redebomlugar.com.br | Talvez (loja online, a verificar) | Sim (centro de distribuição em Sorocaba, ~50 lojas na região) | 2 |
| Tauste | institucional.tauste.com.br/ofertas | **Revista digital (Flipsnack)** | Loja online é da unidade de Marília | A confirmar | 2 |
| Santo Supermercados | site bloqueou o acesso automático | A confirmar | A confirmar | Sim (rede da região) | 3 |
| Boa Supermercados | boasupermercados.com.br (não carregou conteúdo) | A confirmar | A confirmar | Sim (encartes no Tiendeo) | 3 |
| Higa Atacado | site não encontrado | A confirmar | A confirmar | Sim (loja na Av. Juvenal de Campos, dado de 2022) | 3 |
| Enxuto | site recusou conexão | A confirmar | A confirmar | A confirmar | 3 |
| Confiança, Lopes | site não encontrado / certificado vencido | A confirmar | A confirmar | Aparecem em listas de lojas 24 h | 3 / Manual |
| Sonda | sondadelivery.com.br (ofertas em texto, com datas) | Texto | Sim | Loja na Av. Itavuvu (dado antigo); Sorocaba não aparece na lista de lojas do delivery | 3 |
| Makro | site fora do ar | — | — | Provavelmente fechou | Fora |
| Coop | coop.com.br é outra empresa (comércio exterior) | — | — | — | Fora |

## O que isso significa para o app

1. **Quase todos os sites só mostram preços dentro de um navegador de verdade.** O robô vai usar
   um navegador automático (abre o site como uma pessoa, sem ninguém olhando), não uma leitura simples.
2. **Vários sites pedem CEP ou loja.** O robô vai usar um CEP de Sorocaba para ver o preço local.
3. **Assaí, Bom Lugar e Tauste publicam encarte em imagem**: o robô baixa as imagens e a IA transforma
   em tabela. Isso custa um pouco por encarte (centavos), e o Assaí já traz a validade escrita.
4. **Avisos dos sites**: muitos dizem que os preços do site valem "só para compra online, hoje".
   O app vai mostrar de onde veio cada preço (site/encarte) para não enganar na loja física.
5. Fontes antigas (2022) citavam Coop e Makro; hoje não servem.
