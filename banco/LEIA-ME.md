# Banco de preços (Supabase)

`esquema.sql` cria as tabelas. Ele é colado uma vez no Supabase (menu SQL Editor > Run).

- **mercados**: cada rede (nome, site, como o robô lê, status da última coleta)
- **coletas**: cada vez que o robô rodou num mercado (hora, quantos preços, erro)
- **precos**: cada preço encontrado (produto, marca, tamanho, preço, preço normal, validade, origem)
- **cesta**: os produtos que a família sempre compra
