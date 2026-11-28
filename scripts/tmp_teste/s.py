import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.geturl(), r.read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b)))).strip()
for u in ["https://www.sistemafiep.org.br/gratuidade/cursostecnicos/", "https://www.sistemafiep.org.br/gratuidade/", "https://www.senaipr.org.br/editais-1-229-390519.shtml"]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(t)); print(t[:3500])
        print("LINKS:", sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"edital|pdf|documents|inscri|curso", h, re.I)))[:50])
    except Exception as e:
        print("=====", u, "erro", e)
