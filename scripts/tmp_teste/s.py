import re, urllib.request, json
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Origin": "https://www.senaipr.org.br", "Referer": "https://www.senaipr.org.br/qualifica-parana/"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
js = get("https://www.senaipr.org.br/qualifica-parana/layout/js/cursos.js")
print("JS", len(js)); print(js[:6000])
d = json.loads(get("https://back-projetoseducacionais.azurewebsites.net/courses/details"))
L = d if isinstance(d, list) else (d.get("data") or d.get("courses") or d)
print(type(d), len(L) if hasattr(L, "__len__") else "")
if isinstance(L, list):
    print(json.dumps(L[0], ensure_ascii=False)[:3000])
    ks = {}
    for c in L:
        for k, v in c.items(): ks.setdefault(k, set()).add(str(v)[:40])
    for k, v in ks.items(): print(k, len(v), list(v)[:6])
else:
    print(json.dumps(d, ensure_ascii=False)[:3000])
