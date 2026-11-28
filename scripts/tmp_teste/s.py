import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=40); return r.geturl(), r.read(3000000).decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer).*?</\1>", " ", b)))).strip()
f, b = get("https://ingresso.ifc.edu.br/")
print(sorted(set(re.findall(r'(?:href|data-href|to)="([^"]+)"', b)))[:60])
print(re.findall(r'https://ingresso\.ifc\.edu\.br/[^"\'\s<>]+', b)[:40])
for u in ["https://ingresso.ifc.edu.br/seletivos/processo-seletivo-2027/subsequentes/", "https://ingresso.ifc.edu.br/seletivos/", "https://ingresso.ifc.edu.br/eja/", "https://ingresso.ifc.edu.br/cursos-rapidos/"]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(t)); print(t[:3000])
        print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"seletiv|edital|inscri|fic|eja|rapid", h, re.I)))[:40])
    except Exception as e: print("=====", u, "erro", e)
