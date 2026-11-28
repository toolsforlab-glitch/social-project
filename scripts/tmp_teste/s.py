import re, urllib.request
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
        return r.geturl(), r.headers.get("Content-Type"), r.read()
    except Exception as e:
        return u, "", f"ERRO {type(e).__name__}: {e}".encode()
_, ct, h = get("https://ead.senar.org.br/matriculas-abertas")
h = h.decode("utf-8", "replace")
i = h.find("Baixar lista de cursos")
print(h[i-600:i+400])
j = h.find("Ver todos")
k = h.find("<article"); k = k if k > 0 else h.find("card")
print("\n=== CARTOES", k); print(h[k:k+4000])
print("\n=== HREFS", sorted(set(re.findall(r"""href=['"](/[^'"]+|https://ead\.senar[^'"]+)['"]""", h)))[:80])
print("\n=== APIS", sorted(set(re.findall(r"""['"](/(?:api|wp-json|ajax)[^'"]*)['"]""", h)))[:30])
u, ct, b = get("https://ead.senar.org.br/cursos-pdf")
print("\n=== PDF", u, ct, len(b), b[:200])
