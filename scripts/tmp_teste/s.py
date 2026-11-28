import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=40); return r.geturl(), r.read(3000000).decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer).*?</\1>", " ", b)))).strip()
for u in ["https://www.sesipr.org.br/eja-gratuidade/para-voce/", "https://sesisc.org.br/educacao", "https://sesisc.org.br/eja", "https://www.sesipr.org.br/nova-eja/", "https://www.sesirs.org.br/eja"]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(t)); print(t[:3500])
        print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"eja|inscri|matricul|edital|seja|transpar", h, re.I)))[:40])
    except Exception as e: print("=====", u, "erro", e)
