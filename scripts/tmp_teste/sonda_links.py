import re, urllib.request, ssl, html
ctx = ssl.create_default_context()
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30, context=ctx)
    return r.read().decode("utf-8", "replace")
t = get("https://mg.senac.br/web/guest/buscar-cursos")
js = sorted(set(re.findall(r'["\'](/o/busca-de-cursos/[^"\']+\.js[^"\']*)', t)))
print("JS:", js)
for j in js[:3]:
    c = get("https://mg.senac.br" + j)
    print("==", j, len(c))
    for m in sorted(set(re.findall(r'["`\'](/(?:o|api)/[A-Za-z0-9_\-/{}.$]+)', c)))[:60]:
        print("   path", m)
    for m in sorted(set(re.findall(r'https?://[A-Za-z0-9.\-]+/[A-Za-z0-9_\-/{}.$]*', c)))[:40]:
        print("   url", m)
    for k in ["gratuit", "psg", "PSG", "fetch(", "graphql", "headless"]:
        for mm in list(re.finditer(re.escape(k), c))[:3]:
            print(f"   [{k}] " + re.sub(r"\s+", " ", c[max(0, mm.start()-150):mm.start()+150]))
p = get("https://mg.senac.br/web/guest/psg")
txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", p)))
i = txt.find("Gratuidade")
print("PSG:", txt[i:i+2500])
