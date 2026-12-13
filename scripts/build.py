#!/usr/bin/env python3
"""
Build estático do alexarnoni.com. Sem dependências, só biblioteca padrão.

Rode depois de editar partials/*.html, styles.css, main.js ou o <head> de qualquer página:

    python scripts/build.py          # aplica
    python scripts/build.py --check  # só verifica (sai com código 1 se algo estiver desatualizado)

O que faz em cada página .html:
  1. Injeta partials/header.html e partials/footer.html direto no HTML
     (antes isso era feito no navegador por fetch).
  2. Marca o link ativo da navegação (aria-current) e ajusta o idioma PT/EN.
  3. Carimba ?v=<hash> em /styles.css e /main.js, para o cache longo do _headers
     ser seguro: o arquivo mudou, a URL muda.
  4. Garante canonical, hreflang (PT <-> EN, mais x-default), twitter:card
     e og:image em PNG.
"""
import hashlib
import pathlib
import re
import sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://alexarnoni.com"
EN_PAGES = ["apuracao", "encore", "acervo", "astraea", "olheiro", "bot", "about"]


def read(p):
    s = pathlib.Path(p).read_text(encoding="utf-8")
    return s.replace("\r\n", "\n")


def file_hash(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:8]


def page_path(html_file):
    rel = html_file.relative_to(ROOT).as_posix()
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def counterpart(path, is_en):
    """Caminho da outra versão do idioma, se existir; senão None."""
    if is_en:
        other = "/" if path == "/en/" else path.replace("/en/", "/", 1)
    else:
        other = "/en/" if path == "/" else "/en" + path
    target = ROOT / other.lstrip("/") / "index.html" if other != "/" else ROOT / "index.html"
    return other if target.exists() else None


def render_header(tpl, path, is_en):
    html = tpl
    other = counterpart(path, is_en)
    if is_en:
        # texto e links em inglês
        html = html.replace('<strong>Luro</strong>', '<strong>Luro (PT only)</strong>')
        html = html.replace('aria-label="Abrir menu"', 'aria-label="Open menu"')
        html = re.sub(
            r'(<(\w+)[^>]*\sdata-en="([^"]*)"[^>]*>)[^<]*(</\2>)',
            lambda m: m.group(1) + m.group(3) + m.group(4),
            html,
        )

        def fix_href(m):
            href = m.group(2).replace("/#projetos", "/#projects")
            if href == "/en" or href.startswith("/en/"):
                return m.group(0)
            seg = re.split(r"[/#]", href.lstrip("/"))[0]
            if href == "/" or seg in EN_PAGES or href.startswith("/#"):
                return m.group(1) + "/en" + href + m.group(3)
            return m.group(0)

        html = re.sub(r'(<a\b[^>]*\shref=")(/[^"]*)(")', fix_href, html)
        lang_label, lang_href = "PT", other or "/"
    else:
        lang_label, lang_href = "EN", other or "/en/"

    # botões de idioma (desktop e mobile)
    def fix_lang(m):
        tag = m.group(0)
        tag = re.sub(r'href="[^"]*"', f'href="{lang_href}"', tag, count=1)
        tag = tag.replace(">EN<", f">{lang_label}<").replace(">PT<", f">{lang_label}<")
        return tag.replace('class="lang-link', 'data-static class="lang-link', 1)

    html = re.sub(r'<a\b[^>]*class="lang-link[^"]*"[^>]*>[^<]*</a>', fix_lang, html)

    # aria-current no menu principal
    here = path.rstrip("/") or "/"

    def mark(m):
        href = m.group(2)
        norm = href.rstrip("/") or "/"
        if norm == here or (norm != "/" and here.startswith(norm)):
            return m.group(1) + href + '" aria-current="page' + m.group(3)
        return m.group(0)

    ul = re.search(r'<ul class="nav-list">.*?</ul>', html, re.S)
    if ul:
        marked = re.sub(r'(<a\b[^>]*\shref=")(/[^"#]*)(")', mark, ul.group(0))
        html = html.replace(ul.group(0), marked, 1)
    return html.strip("\n")


def inject(s, name, content):
    block = f"<!--include:{name}-->\n{content}\n<!--/include:{name}-->"
    s, n = re.subn(
        rf'<!--include:{name}-->.*?<!--/include:{name}-->',
        lambda m: block, s, flags=re.S,
    )
    if n == 0:
        s, n = re.subn(rf'<div data-include="{name}"></div>', lambda m: block, s)
    return s, n


def build_head(s, path, is_en, is_404):
    # og:image em PNG
    s = re.sub(
        r'(<meta property="og:image" content="[^"]*?)\.svg(")', r"\1.png\2", s
    )
    # remove o que vamos regenerar
    s = re.sub(r'\n?<link rel="canonical"[^>]*>', "", s)
    s = re.sub(r'\n?<link rel="alternate" hreflang="[^"]*"[^>]*>', "", s)
    s = re.sub(r'\n?<meta name="twitter:card"[^>]*>', "", s)
    s = re.sub(r'\n?<meta property="og:image:(?:width|height)"[^>]*>', "", s)

    extra = []
    if not is_404:
        extra.append(f'<link rel="canonical" href="{SITE}{path}">')
        other = counterpart(path, is_en)
        if other:
            pt, en = (other, path) if is_en else (path, other)
            extra += [
                f'<link rel="alternate" hreflang="pt" href="{SITE}{pt}">',
                f'<link rel="alternate" hreflang="en" href="{SITE}{en}">',
                f'<link rel="alternate" hreflang="x-default" href="{SITE}{pt}">',
            ]
    extra.append('<meta name="twitter:card" content="summary_large_image">')
    if 'property="og:image"' in s:
        extra.insert(0, '<meta property="og:image:width" content="1200">')
        extra.insert(1, '<meta property="og:image:height" content="630">')
    anchor = re.search(r'<meta property="og:image" content="[^"]*">', s)
    if anchor:
        s = s.replace(anchor.group(0), anchor.group(0) + "\n" + "\n".join(extra), 1)
    else:
        s = s.replace('<link rel="icon"', "\n".join(extra) + '\n<link rel="icon"', 1)
    return s


def build_page(f, header_tpl, footer_html, hashes):
    s = read(f)
    path = page_path(f)
    is_en = path == "/en/" or path.startswith("/en/")
    is_404 = f.name == "404.html"

    s, n = inject(s, "header", render_header(header_tpl, path, is_en))
    assert n == 1, f"{f}: header não encontrado"
    footer = footer_html.replace('<span class="js-year"></span>', f'<span class="js-year">{date.today().year}</span>')
    s, n = inject(s, "footer", footer.strip("\n"))
    assert n == 1, f"{f}: footer não encontrado"

    s = re.sub(r'\n?<script src="/include-partials\.js[^"]*"></script>', "", s)
    for asset, h in hashes.items():
        s = re.sub(rf'(/{re.escape(asset)})\?v=[\w]+', rf'\1?v={h}', s)

    s = build_head(s, path, is_en, is_404)
    return s


def main():
    check = "--check" in sys.argv
    header_tpl = read(ROOT / "partials/header.html")
    footer_html = read(ROOT / "partials/footer.html")
    hashes = {"styles.css": file_hash("styles.css"), "main.js": file_hash("main.js")}

    pages = [p for p in ROOT.rglob("*.html")
             if not any(part in {".git", ".kiro", "partials", "node_modules"} for part in p.relative_to(ROOT).parts)]
    stale = []
    for f in sorted(pages):
        new = build_page(f, header_tpl, footer_html, hashes)
        old = read(f)
        if new != old:
            stale.append(f.relative_to(ROOT).as_posix())
            if not check:
                with open(f, encoding="utf-8", newline="") as fh:
                    nl = "\r\n" if "\r\n" in fh.read() else "\n"
                with open(f, "w", encoding="utf-8", newline="") as fh:
                    fh.write(new.replace("\n", nl))
    if check:
        if stale:
            print("Desatualizado (rode python scripts/build.py):", *stale, sep="\n  ")
            sys.exit(1)
        print("OK, tudo em dia.")
    else:
        print(f"{len(pages)} páginas processadas, {len(stale)} alteradas. styles.css?v={hashes['styles.css']} main.js?v={hashes['main.js']}")


if __name__ == "__main__":
    main()
