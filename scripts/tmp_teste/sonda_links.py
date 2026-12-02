import re, urllib.request, ssl, json
ctx = ssl.create_default_context()
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}), timeout=40, context=ctx)
    return r.status, r.read().decode("utf-8", "replace")
c = urllib.request.urlopen(urllib.request.Request("https://mg.senac.br/o/busca-de-cursos/js/main.9-qluitO.js", headers={"User-Agent": "Mozilla/5.0"}), timeout=40, context=ctx).read().decode("utf-8","replace")
i = c.find("function xp(")
print("XP:", re.sub(r"\s+"," ", c[i:i+700]))
for k in ["NumPagina", "tipoDeGratuidade", "TamanhoPagina", "w.set(", "new URLSearchParams"]:
    for mm in list(re.finditer(re.escape(k), c))[:4]:
        print(f"[{k}] " + re.sub(r"\s+", " ", c[max(0, mm.start()-200):mm.start()+200]))
B = "https://mg.senac.br/o/curso-aggregator-headless/v1.0/listar-cursos-inscricoes-abertas-v2"
for q in ["", "?tipoDeGratuidade=2", "?tipoDeGratuidade=2&NumPagina=1", "?tipoDeGratuidade=1"]:
    try:
        s, t = get(B + q)
        print("==", s, len(t), q, t[:1500])
    except Exception as e:
        print("== ERRO", q, type(e).__name__, str(e)[:200])
