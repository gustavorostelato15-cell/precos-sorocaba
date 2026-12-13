-- Estrutura do banco de preços (Supabase / PostgreSQL)
-- Como usar: Supabase > SQL Editor > colar tudo > Run. Rodar uma vez só.

-- Pesquisa sem acento ("feijao" acha "Feijão")
create extension if not exists unaccent with schema extensions;
create extension if not exists pg_trgm with schema extensions;

-- Função "sem acento" que o índice de pesquisa consegue usar
create or replace function sem_acento(texto text) returns text
language sql immutable parallel safe as
$$ select lower(extensions.unaccent('extensions.unaccent'::regdictionary, coalesce(texto, ''))) $$;

-- Cada rede de supermercado
create table if not exists mercados (
  id            text primary key,          -- ex.: 'carrefour', 'tenda'
  nome          text not null,             -- ex.: 'Carrefour'
  site          text,
  forma_leitura text not null,             -- 'site', 'encarte_imagem' ou 'manual'
  ativo         boolean not null default true
);

-- Cada vez que o robô rodou em um mercado
create table if not exists coletas (
  id           bigint generated always as identity primary key,
  mercado_id   text not null references mercados(id),
  inicio       timestamptz not null default now(),
  fim          timestamptz,
  status       text not null default 'rodando',  -- 'rodando', 'ok' ou 'erro'
  qtd_precos   integer not null default 0,
  erro         text
);

-- Cada preço encontrado
create table if not exists precos (
  id              bigint generated always as identity primary key,
  coleta_id       bigint not null references coletas(id) on delete cascade,
  mercado_id      text not null references mercados(id),
  produto         text not null,            -- nome como o mercado escreve
  marca           text,
  quantidade      numeric,                  -- ex.: 5
  unidade         text,                     -- 'kg', 'g', 'l', 'ml', 'un'
  preco           numeric(10,2) not null,   -- preço que você paga (promoção, se houver)
  preco_normal    numeric(10,2),            -- preço sem promoção, quando o site mostra
  preco_por_kg_l  numeric(10,2),            -- preço por kg ou litro, para comparar tamanhos
  em_promocao     boolean not null default false,
  validade_inicio date,
  validade_fim    date,
  observacao      text,                     -- ex.: 'R$ 7,39 com o Cartão Tenda'
  termo_busca     text,                     -- item da cesta que trouxe este preço
  origem          text not null,            -- 'site', 'encarte' ou 'enviado'
  link            text,                     -- página do produto ou imagem do encarte
  coletado_em     timestamptz not null default now()
);

create index if not exists precos_busca_idx
  on precos using gin (sem_acento(produto || ' ' || coalesce(marca, '')) extensions.gin_trgm_ops);
create index if not exists precos_mercado_data_idx on precos (mercado_id, coletado_em desc);

-- Produtos que a família sempre compra (o robô pesquisa esses todo dia)
create table if not exists cesta (
  id        bigint generated always as identity primary key,
  termo     text not null unique,  -- o que o robô digita na busca, ex.: 'arroz 5kg'
  categoria text
);

-- Visão usada pelo app: só os preços da coleta mais recente de cada mercado
create or replace view precos_atuais as
select p.*
from precos p
join (
  select distinct on (mercado_id) id, mercado_id
  from coletas
  where status = 'ok'
  order by mercado_id, inicio desc
) ultima on ultima.id = p.coleta_id;

-- Segurança: o app (público) só pode LER; quem grava é o robô, com a chave secreta.
alter table mercados enable row level security;
alter table coletas  enable row level security;
alter table precos   enable row level security;
alter table cesta    enable row level security;

create policy "leitura publica" on mercados for select using (true);
create policy "leitura publica" on coletas  for select using (true);
create policy "leitura publica" on precos   for select using (true);
create policy "leitura publica" on cesta    for select using (true);

-- Mercados já mapeados no levantamento
insert into mercados (id, nome, site, forma_leitura) values
  ('carrefour',     'Carrefour',          'https://mercado.carrefour.com.br',          'site'),
  ('tenda',         'Tenda Atacado',      'https://www.tendaatacado.com.br',           'site'),
  ('atacadao',      'Atacadão',           'https://new.atacadao.com.br',               'site'),
  ('paodeacucar',   'Pão de Açúcar',      'https://www.paodeacucar.com',               'site'),
  ('covabra',       'Covabra',            'https://www.covabra.com.br',                'site'),
  ('barbosa',       'Barbosa',            'https://www.barbosasupermercados.com.br',   'site'),
  ('oba',           'Oba Hortifruti',     'https://www.obahortifruti.com.br',          'site'),
  ('assai',         'Assaí Atacadista',   'https://www.assai.com.br/ofertas',          'encarte_imagem'),
  ('bomlugar',      'Rede Bom Lugar',     'https://www.redebomlugar.com.br/ofertas',   'encarte_imagem'),
  ('tauste',        'Tauste',             'https://institucional.tauste.com.br/ofertas','encarte_imagem'),
  ('confianca',     'Confiança',          'https://www.confianca.com.br/sorocaba',     'site'),
  ('domolivio',     'Dom Olívio',         'https://www.domolivio.com.br',              'site'),
  ('higa',          'Higa Atacado',       'https://www.higa.com.br/folheto-de-ofertas','encarte_imagem')
on conflict (id) do nothing;
