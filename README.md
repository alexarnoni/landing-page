# alexarnoni.com — Portfólio pessoal

Site pessoal hospedado no Cloudflare Pages.

## Estrutura

```
index.html              — página principal (hub de projetos)
styles.css              — estilos globais
main.js                 — scripts globais (cursor, scroll reveal, nav overflow)
scripts/build.py        — build estático (injeta header/footer, hashes, meta tags)
404.html                — página de erro
robots.txt
sitemap.xml
_headers                — headers HTTP (CSP, cache)
_redirects              — redirecionamentos Cloudflare Pages
partials/header.html    — fonte do header (injetado no HTML pelo build)
        footer.html
about/index.html        — página sobre
apuracao/index.html      — Apuração ao vivo — eleições 2026 (TSE) e midterms EUA
astraea/index.html      — Astraea — pipeline NASA + ML
olheiro/index.html      — Olheiro — scouting do Brasileirão
finance/index.html      — Luro Finance
bot/index.html          — EV+ Sports Analyzer
aenvar/                 — Crônicas de Aenvar
```

## Projetos

| Projeto       | URL interna         | URL externa                        |
|---------------|---------------------|-------------------------------------|
| Apuração ao vivo | /apuracao/       | https://apuracao.alexarnoni.com    |
| Astraea       | /astraea/           | https://astraea.alexarnoni.com     |
| Olheiro       | /olheiro/           | https://scout.alexarnoni.com       |
| Luro Finance  | /finance/           | —                                  |
| EV+ Analyzer  | /bot/               | —                                  |
| Crônicas      | /aenvar/            | https://medium.com/@alexarnoni     |

## Build (obrigatório depois de editar certos arquivos)

Header e footer não são mais carregados por fetch: o `scripts/build.py` injeta
os dois direto em cada página, marca o link ativo, gera canonical/hreflang/twitter
e carimba `?v=<hash>` em `styles.css` e `main.js`. O cache dos dois arquivos é de
um ano, então o hash é o que faz uma mudança chegar ao visitante.

```
python scripts/build.py          # aplica
python scripts/build.py --check  # só confere (código 1 se faltar rodar)
```

Rode depois de editar `partials/*`, `styles.css`, `main.js` ou o `<head>` de qualquer página.

## Visualizar localmente

```
python -m http.server 8000
```

Acesse http://localhost:8000

## Deploy — Cloudflare Pages

1. Conecte o repositório no Cloudflare Pages
2. Build command: em branco
3. Output directory: /
4. Associe o domínio alexarnoni.com

## Responsividade — checklist de QA

- [ ] 360px, 390px, 414px, 768px, 1024px, 1280px, 1440px
- [ ] Nav hamburguer só aparece quando itens não cabem (checkNavOverflow)
- [ ] Navegação por teclado com foco visível
- [ ] Contraste AA em todas as páginas
- [ ] Áreas de toque ≥ 44px
