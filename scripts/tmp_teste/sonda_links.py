import re, urllib.request, ssl, json, http.cookiejar
ctx = ssl.create_default_context()
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), urllib.request.HTTPSHandler(context=ctx))
pg = op.open(urllib.request.Request("https://mg.senac.br/web/guest/buscar-cursos", headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode("utf-8","replace")
tok = re.search(r"Liferay\.authToken = '([^']+)'", pg)
tok = tok.group(1) if tok else ""
print("TOKEN", bool(tok), "COOKIES", len(cj))
B = "https://mg.senac.br/o/curso-aggregator-headless/v1.0/listar-cursos-inscricoes-abertas-v2"
for q, h in [("?pageSize=12&page=1", {}), ("?pageSize=12&page=1&tipoDeGratuidade=2", {}), ("?pageSize=12&page=1&tipoDeGratuidade=2", {"x-csrf-token": tok}), ("?pageSize=12&page=1", {"x-csrf-token": tok})]:
    try:
        r = op.open(urllib.request.Request(B + q, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json", **h}), timeout=40)
        t = r.read().decode("utf-8", "replace")
        print("==", r.status, len(t), q, bool(h), re.sub(r"\s+", " ", t[:1200]))
    except Exception as e:
        print("== ERRO", q, type(e).__name__, str(e)[:200])
