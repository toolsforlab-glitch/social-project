import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=40); return r.geturl(), r.read(3000000).decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer).*?</\1>", " ", b)))).strip()
for u in ["https://ingresso.ifc.edu.br/", "https://ingresso.ifc.edu.br/category/fic/", "https://www.iffar.edu.br/editais", "https://www.iffarroupilha.edu.br/processos-seletivos", "https://www.ifsul.edu.br/cursos-fic", "https://ifpr.edu.br/cursos/fic/"]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(t)); print(t[:2500])
        print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"fic|subsequente|edital|inscri", h, re.I)))[:30])
    except Exception as e: print("=====", u, "erro", e)
