import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.geturl(), r.read().decode("utf-8", "replace")
for u in ["https://sc.senai.br/busca?keys=Liderando+Equipes", "https://sc.senai.br/cursos?search_api_fulltext=Liderando+Equipes", "https://sc.senai.br/cursos?keys=Liderando", "https://sc.senai.br/cursos", "https://sc.senai.br/lab365", "https://sc.senai.br/ead"]:
    try:
        f, b = get(u)
        ls = sorted(set(h for h in re.findall(r'href="([^"#]+)"', b) if re.search(r"lider|curso/|ead|lab", h, re.I)))
        print("==", u, "->", f, len(b)); print(ls[:60])
    except Exception as e:
        print("==", u, "erro", e)
