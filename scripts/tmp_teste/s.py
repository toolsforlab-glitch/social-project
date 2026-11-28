import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=40); return r.geturl(), r.read(3000000).decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer).*?</\1>", " ", b)))).strip()
f, b = get("https://sesisc.org.br/educacao")
ac = [h for h in re.findall(r'href="([^"]+)"', b)]
print([h for h in ac if "eja" in h.lower() or "jovens" in h.lower()])
for u in ["https://materiais.sesisc.org.br/matriculas-eja"] + [("https://sesisc.org.br" + h if h.startswith("/") else h) for h in ac if re.search(r"eja|jovens-e-adultos", h, re.I)][:3]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(t)); print(t[:3500])
        print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"eja|inscri|matricul|edital|seja|form", h, re.I)))[:30])
    except Exception as e: print("=====", u, "erro", e)
