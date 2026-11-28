import re, html, urllib.request
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.read().decode("utf-8", "replace"), r.geturl()
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", "", b, flags=re.S))))
for u in ["https://www.senaipr.org.br/", "https://sc.senai.br/", "https://sc.senai.br/cursos-gratuitos", "https://www.senaipr.org.br/cursos-gratuitos/"]:
    try:
        b, f = get(u); t = tx(b)
        print("=====", u, "->", f, len(b))
        links = sorted(set(l for l in re.findall(r'href="([^"]+)"', b) if re.search(r"gratu|psg|gratuidade|edita|bolsa", l, re.I)))
        print("LINKS", links[:40])
        for m in list(re.finditer(r"gratuit", t, re.I))[:6]: print("  ctx:", t[max(0, m.start()-150):m.start()+150])
    except Exception as e:
        print("=====", u, "erro", e)
