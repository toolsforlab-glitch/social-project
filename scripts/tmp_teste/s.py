import re, urllib.request, zlib
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
        return r.geturl(), r.read()
    except Exception as e:
        return u, f"ERRO {type(e).__name__}: {e}".encode()
_, pdf = get("https://ead.senar.org.br/cursos-pdf")
uris = re.findall(rb"/URI\s*\(([^)]+)\)", pdf)
print("URIS", len(uris)); print([u.decode() for u in uris[:12]])
def txt(p):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p)))
alvo = [u.decode() for u in uris if b"ead.senar" in u][:3]
for u in alvo:
    f, b = get(u); h = b.decode("utf-8", "replace")
    print("\n=== CURSO", u, "->", f, len(h))
    t = txt(h); i = t.find("Carga")
    print(t[max(0, i-1500):i+2500])
    for m in re.finditer(r".{0,120}(gratuit|certificad|p[úu]blico|pr[ée]-requisito|turma|inscri).{0,160}", t, re.I):
        print("  >>", m.group(0))
    print("  JSONLD", re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', h)[:2])
_, b = get("https://ead.senar.org.br/matriculas-abertas"); h = b.decode("utf-8", "replace")
print("\n=== SCRIPTS", sorted(set(re.findall(r'src="([^"]+\.js[^"]*)"', h))))
print("=== DATA-ATTRS", sorted(set(re.findall(r'data-(?:url|endpoint|api|src)="([^"]+)"', h)))[:20])
print("=== fetch/axios", re.findall(r"(?:fetch|axios\.\w+|\$\.(?:get|post|ajax))\(\s*['\"]([^'\"]+)", h)[:20])
