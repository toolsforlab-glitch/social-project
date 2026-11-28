import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.geturl(), r.read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b)))).strip()
for u in ["https://www.sistemafiep.org.br/gratuidade/senaicoamo", "https://www.senaipr.org.br/acoesmoveis/"]:
    try:
        f, b = get(u); t = tx(b); print("=====", u, "->", f, len(t)); print(t[:5000])
        print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if not re.search(r"\.(css|js|png|ico)", h)))[:60])
    except Exception as e: print("=====", u, "erro", e)
