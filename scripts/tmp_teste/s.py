import re, urllib.request
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40)
        return r.geturl(), r.read().decode("utf-8", "replace")
    except Exception as e:
        return u, f"ERRO {type(e).__name__}: {e}"
def txt(p):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p)))
for u in ["https://ead.senar.org.br/matriculas-abertas", "https://ead.senar.org.br/senar-play",
          "https://sistemafaesc.com.br/senar/agenda-de-treinamentos/", "https://senar-ma.org.br/", "https://senar-pe.com.br/",
          "https://www.senar-es.org.br/", "https://cnabrasil.org.br/senar/atuacao/formacao-profissional"]:
    final, h = get(u)
    t = txt(h)
    print("\n=== ", u, "->", final, len(h))
    print(t[:1200])
    for m in re.finditer(r".{0,150}(gratuit|qualquer pessoa|agenda|inscri[çc]).{0,150}", t, re.I):
        print("  >>", m.group(0)[:300])
        if m.start() > 60000: break
    links = sorted(set(re.findall(r"""href=['"]([^'"]*(?:curso|agenda|treinament|matricul|inscri)[^'"]*)['"]""", h, re.I)))
    print("  LINKS", len(links), links[:40])
