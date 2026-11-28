import re, urllib.request, html, subprocess
def get(u, raw=False):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); b = r.read(8000000); return (r.geturl(), b) if raw else (r.geturl(), b.decode("utf-8", "replace"))
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer|header).*?</\1>", " ", b)))).strip()
B = "https://ingresso.ifc.edu.br/seletivos/processo-seletivo-2027/"
for p in ["subsequentes/cursos/", "subsequentes/editais/", "subsequentes/inscricoes/", "outros-cursos/"]:
    f, b = get(B + p); t = tx(b)
    print("=====", p, len(t)); print(t[:4500])
    print([h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"\.pdf|edital|uploads", h, re.I)][:15])
