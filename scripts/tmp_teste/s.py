import re, html, urllib.request
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.read().decode("utf-8", "replace"), r.geturl()
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", "", b, flags=re.S))))
for u in ["https://sc.senai.br/editais-gratuidade-senai", "https://www.sistemafiep.org.br/gratuidade/", "https://www.senaipr.org.br/editais-1-229-390519.shtml"]:
    try:
        b, f = get(u); t = tx(b)
        print("=====", u, "->", f, len(b))
        i = t.find("Gratuidade"); print(t[:200]); print(t[i:i+3500] if i >= 0 else t[2000:5500])
        links = sorted(set(l for l in re.findall(r'href="([^"]+)"', b) if re.search(r"\.pdf|edital|gratu", l, re.I)))
        print("LINKS", links[:60])
    except Exception as e:
        print("=====", u, "erro", e)
