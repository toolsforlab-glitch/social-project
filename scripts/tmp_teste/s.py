import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.read().decode("utf-8", "replace")
b = get("https://cursos.sesisenai.org.br/")
for n in ["Liderando Equipes", "Ferramentas Lean", "Higiene do Manipulador"]:
    for m in list(re.finditer(re.escape(n), b))[:3]:
        print("==", n, m.start()); print(b[max(0, m.start()-700):m.start()+900].replace("\n", " ")); print()
print(sorted(set(re.findall(r'https?://cursos\.sesisenai\.org\.br/[a-z0-9\-/]+', b)))[:40])
