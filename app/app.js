// Tela de pesquisa: baixa os preços atuais do banco uma vez e pesquisa no próprio celular.
// (Rápido, funciona sem internet depois da primeira vez e ignora acentos.)

const { SUPABASE_URL, SUPABASE_CHAVE_PUBLICA } = window.CONFIG;
const COLUNAS = "mercado_id,produto,marca,preco,preco_normal,preco_por_kg_l,unidade,em_promocao,observacao,link,origem,termo_busca,coletado_em,validade_fim";
const GUARDADO = "precos-sorocaba-v1";
const MAX_MOSTRAR = 60;

const $ = (id) => document.getElementById(id);
const estado = { precos: [], mercados: {}, soPromo: false, porKg: false, cesta: [] };

const semAcento = (t) => (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase()
  .replace(/mu[cz]+arela/g, "mussarela");   // muçarela, muzzarela e mussarela são a mesma busca
const reais = (v) => v == null ? "" : v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

async function pedir(caminho, inicio = 0, fim = 999) {
  const resposta = await fetch(`${SUPABASE_URL}/rest/v1/${caminho}`, {
    headers: { apikey: SUPABASE_CHAVE_PUBLICA, Range: `${inicio}-${fim}` },
  });
  if (!resposta.ok) throw new Error(`banco respondeu ${resposta.status}`);
  return resposta.json();
}

async function baixarTudo() {
  // O banco entrega até 1000 preços por vez. Pedimos vários lotes ao mesmo tempo, porque
  // um depois do outro a primeira abertura ficava lenta.
  const lote = (n) => pedir(`precos_atuais?select=${COLUNAS}&order=id`, n * 1000, n * 1000 + 999);
  const [mercados, ...lotes] = await Promise.all([pedir("mercados?select=id,nome"), ...[0, 1, 2, 3].map(lote)]);
  while (lotes[lotes.length - 1].length === 1000) lotes.push(await lote(lotes.length));
  const precos = lotes.flat();
  return { mercados: Object.fromEntries(mercados.map((m) => [m.id, m.nome])), precos, baixadoEm: Date.now() };
}

function prepararDados(dados) {
  // Oferta de folheto vencida não aparece (a data de hoje no formato 2026-12-31, no horário do celular)
  const hoje = new Date().toLocaleDateString("sv-SE");
  dados = { ...dados, precos: dados.precos.filter((p) => !p.validade_fim || p.validade_fim >= hoje) };
  estado.mercados = dados.mercados;
  estado.precos = dados.precos.map((p) => ({ ...p, _busca: semAcento(`${p.produto} ${p.marca || ""}`) }));
  estado.cesta = [...new Set(dados.precos.map((p) => p.termo_busca).filter(Boolean))].sort();

  const ultima = dados.precos.reduce((m, p) => (p.coletado_em > m ? p.coletado_em : m), "");
  const lojas = new Set(dados.precos.map((p) => p.mercado_id)).size;
  $("atualizado").textContent = ultima
    ? `${dados.precos.length} preços de ${lojas} mercado${lojas > 1 ? "s" : ""} · atualizado ${new Date(ultima).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })}`
    : "Nenhum preço no banco ainda.";
}

async function carregar() {
  const guardado = localStorage.getItem(GUARDADO);
  if (guardado) {
    prepararDados(JSON.parse(guardado));
    mostrar();
  } else {
    $("atualizado").textContent = "Baixando os preços…";
  }
  try {
    const dados = await baixarTudo();
    try { localStorage.setItem(GUARDADO, JSON.stringify(dados)); } catch { /* sem espaço: segue sem guardar */ }
    prepararDados(dados);
    $("aviso").hidden = true;
  } catch (e) {
    $("aviso").hidden = false;
    $("aviso").textContent = guardado
      ? "Sem conexão com o banco agora. Mostrando os últimos preços baixados."
      : `Não consegui baixar os preços (${e.message}). Verifique a internet e abra de novo.`;
  }
  mostrar();
}

function pesquisar(texto) {
  const palavras = semAcento(texto).split(/\s+/).filter(Boolean);
  if (!palavras.length) return [];
  let achados = estado.precos.filter((p) => palavras.every((w) => p._busca.includes(w)));
  if (estado.soPromo) achados = achados.filter((p) => p.em_promocao);

  const chave = (p) => (estado.porKg ? p.preco_por_kg_l ?? Infinity : p.preco);
  achados.sort((a, b) => chave(a) - chave(b) || a.preco - b.preco);

  // Mesmo produto achado por duas buscas da cesta: mostra uma vez só
  const vistos = new Set();
  return achados.filter((p) => {
    const id = `${p.mercado_id}|${p.produto}|${p.preco}|${p.origem}`;
    return !vistos.has(id) && vistos.add(id);
  });
}

function cartao(p, i) {
  const li = document.createElement("li");
  li.className = "item" + (i === 0 ? " melhor" : "");
  // O cartão inteiro é clicável (ver .produto a::after no estilo): preço de site abre a página
  // do produto; preço de folheto abre o folheto original do mercado.
  const folheto = p.origem === "encarte";
  const temLink = /^https:\/\//.test(p.link || "");
  const nome = temLink ? `<a href="${esc(p.link)}" target="_blank" rel="noopener">${esc(p.produto)}</a>` : esc(p.produto);
  const un = p.unidade === "l" ? "litro" : "kg";
  li.innerHTML = `
    <div><span class="mercado">${esc(estado.mercados[p.mercado_id] || p.mercado_id)}</span>
      <span class="origem${folheto ? " folheto" : ""}">${folheto ? "Folheto" : "Site"}</span></div>
    <div class="produto">${nome}</div>
    <div class="precos">
      <span class="preco">${reais(p.preco)}</span>
      ${p.preco_normal ? `<span class="normal">${reais(p.preco_normal)}</span>` : ""}
      ${p.preco_por_kg_l ? `<span class="porkg">${reais(p.preco_por_kg_l)}/${un}</span>` : ""}
    </div>
    <div class="detalhes">
      ${i === 0 ? `<span class="selo top">${estado.porKg ? "Melhor preço por " + un : "Mais barato"}</span>` : ""}
      ${p.em_promocao ? `<span class="selo promo">Promoção</span>` : ""}
      ${p.observacao ? `<span>${esc(p.observacao)}</span>` : ""}
      ${temLink ? `<span class="abrir" aria-hidden="true">${folheto ? "Abrir folheto" : "Ver no site"} ›</span>` : ""}
    </div>`;
  return li;
}

function esc(t) {
  return String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

function mostrar() {
  const texto = $("campo").value.trim();
  const lista = $("resultados");
  lista.replaceChildren();
  $("sugestoes").replaceChildren();
  $("contagem").textContent = "";

  if (!texto) {
    if (!estado.cesta.length) return;
    const titulo = document.createElement("h2");
    titulo.textContent = "Itens da cesta da família";
    $("sugestoes").append(titulo);
    for (const termo of estado.cesta) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip";
      b.textContent = termo;
      b.onclick = () => { $("campo").value = termo; mostrar(); };
      $("sugestoes").append(b);
    }
    return;
  }

  if (!estado.precos.length) {
    $("contagem").textContent = $("aviso").hidden ? "Baixando os preços, só um instante…" : "";
    return;
  }

  const achados = pesquisar(texto);
  achados.slice(0, MAX_MOSTRAR).forEach((p, i) => lista.append(cartao(p, i)));
  $("contagem").textContent = !achados.length
    ? `Nada encontrado para "${texto}"${estado.soPromo ? " em promoção" : ""}.`
    : achados.length > MAX_MOSTRAR
      ? `Mostrando ${MAX_MOSTRAR} de ${achados.length}. Escreva mais detalhes para filtrar (ex.: "5kg", a marca).`
      : `${achados.length} resultado${achados.length > 1 ? "s" : ""}.`;
}

$("campo").addEventListener("input", mostrar);
$("form-busca").addEventListener("submit", (e) => { e.preventDefault(); $("campo").blur(); });
$("so-promo").addEventListener("click", (e) => {
  estado.soPromo = !estado.soPromo;
  e.currentTarget.setAttribute("aria-pressed", estado.soPromo);
  mostrar();
});
$("ordem").addEventListener("click", (e) => {
  estado.porKg = !estado.porKg;
  e.currentTarget.setAttribute("aria-pressed", estado.porKg);
  e.currentTarget.textContent = estado.porKg ? "Ordenar: preço por kg/litro" : "Ordenar: menor preço";
  mostrar();
});

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
carregar();
