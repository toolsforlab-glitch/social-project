import re, urllib.request, ssl, html
ctx = ssl.create_default_context()
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30, context=ctx)
    return r.read().decode("utf-8", "replace")
for u in ["https://mg.senac.br/web/guest/buscar-cursos", "https://mg.senac.br/web/guest/buscar-cursos?classificacaoTipoCurso=5"]:
    t = get(u)
    print("==", len(t), u)
    for k in ["gratuit", "PSG", "Gratuidade", "api/", "/o/", "fetch(", "ajax", "classificacaoTipoCurso", "resource", "json"]:
        idx = [m.start() for m in re.finditer(re.escape(k), t)][:3]
        for i in idx:
            print(f"   [{k}] " + re.sub(r"\s+", " ", t[max(0, i-120):i+160]))
    links = re.findall(r'href="([^"]*(?:curso|turma)[^"]*)"', t, flags=re.I)
    print("   links:", len(links)); [print("     ", l[:150]) for l in links[:25]]
