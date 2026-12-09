// Guarda os arquivos do app no celular para abrir rápido e sem internet.
// Os preços em si ficam guardados pelo app.js; aqui é só a "casca" do app.
const VERSAO = "casca-v1";
const ARQUIVOS = ["./", "index.html", "estilo.css", "app.js", "config.js", "icone.svg", "manifest.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSAO).then((c) => c.addAll(ARQUIVOS)));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSAO).map((k) => caches.delete(k)))));
  self.clients.claim();
});

// Arquivos do app: tenta a versão nova da internet; sem internet, usa a guardada.
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (url.origin !== location.origin || e.request.method !== "GET") return;
  e.respondWith(
    fetch(e.request)
      .then((r) => { const copia = r.clone(); caches.open(VERSAO).then((c) => c.put(e.request, copia)); return r; })
      .catch(() => caches.match(e.request))
  );
});
