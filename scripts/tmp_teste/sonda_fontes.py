"""Sonda temporária (regra T8): testa a partir do GitHub as fontes candidatas de 29/11/2026. Apagar depois do uso."""
import json, re, sys, urllib.parse, html as _html
sys.path.insert(0, "..")
from comum import baixar
from noticias_oficiais import INCLUIR, EXCLUIR, limpar_titulo

def itens(url, tipo, pesquisas):
    achadas = {}
    if "{q}" in url:
        for q in (pesquisas or ["cursos"])[:2]:
            raw = baixar(url.format(q=urllib.parse.quote(q)), timeout=30).decode("utf-8-sig", "replace")
            for p in json.loads(raw):
                t = p.get("title"); t = t.get("rendered", "") if isinstance(t, dict) else (t or "")
                achadas[p.get("link", "")] = (str(p.get("date", ""))[:10], limpar_titulo(t))
        return achadas, "api"
    raw = baixar(url, timeout=30).decode("utf-8", "replace")
    if "<rss" in raw[:500] or "<feed" in raw[:500]:
        for it in re.findall(r"<item>(.*?)</item>|<entry>(.*?)</entry>", raw, flags=re.S):
            it = it[0] or it[1]
            t = re.search(r"<title[^>]*>(.*?)</title>", it, re.S); l = re.search(r"<link[^>]*>(.*?)</link>|<link[^>]*href=\"([^\"]+)\"", it, re.S)
            d = re.search(r"<pubDate>(.*?)</pubDate>|<updated>(.*?)</updated>", it, re.S)
            if t and l:
                tt = re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1))
                achadas[(l.group(1) or l.group(2) or "").strip()] = ((d.group(1) or d.group(2) or "")[:25] if d else "", limpar_titulo(tt))
        return achadas, "rss"
    host = urllib.parse.urlparse(url).netloc.lower()
    for href, texto in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', raw, flags=re.S):
        titulo = limpar_titulo(texto)
        if len(titulo) < 25: continue
        link = urllib.parse.urljoin(url, _html.unescape(href))
        if urllib.parse.urlparse(link).netloc.lower() != host: continue
        achadas[link] = ("", titulo)
    return achadas, "pagina"

res = []
for f in json.load(open("candidatas.json")):
    r = {"uf": f["uf"], "entidade": f["entidade"], "url": f["url"]}
    try:
        a, modo = itens(f["url"], f["tipo"], f.get("pesquisas"))
        rel = [(d, t) for l, (d, t) in a.items() if INCLUIR.search(t) and not EXCLUIR.search(t)]
        r.update(ok=True, modo=modo, n=len(a), n_rel=len(rel), exemplos=[f"{d} {t}"[:110] for d, t in (rel or list(a.values()))[:3]])
    except Exception as e:  # noqa
        r.update(ok=False, erro=f"{type(e).__name__}: {str(e)[:80]}")
    res.append(r)
    print(("OK " if r.get("ok") else "FALHA ") + f["uf"] + " | " + f["entidade"][:60] + " | " + (f"{r.get('modo')} n={r.get('n')} rel={r.get('n_rel')}" if r.get("ok") else r["erro"]), flush=True)
print("RESULTADO_JSON " + json.dumps(res, ensure_ascii=False))
