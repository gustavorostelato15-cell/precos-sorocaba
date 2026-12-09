# App do celular

Página web instalável (PWA), em HTML + JavaScript simples (sem etapa de "build").
Publicada no GitHub Pages: https://gustavorostelato15-cell.github.io/precos-sorocaba/

No Android: abrir o link no Chrome, menu ⋮ e "Adicionar à tela inicial" (ou "Instalar app").

| Arquivo | O que faz |
|---|---|
| `index.html` | A tela |
| `estilo.css` | Cores e tamanhos (tem modo escuro automático) |
| `app.js` | Baixa os preços atuais do banco e pesquisa no próprio celular, sem acento |
| `config.js` | Endereço do banco e chave **pública** (só leitura) |
| `sw.js`, `manifest.webmanifest`, `icone.svg` | Deixam o app instalável e abrindo sem internet |

Toda mudança na pasta `app/` enviada ao GitHub é publicada sozinha (`.github/workflows/publicar-app.yml`).

Próximas telas: Ofertas do dia, Mercados, Enviar encarte, Minha lista.
