import re, ssl, urllib.request, html, json
ctx = ssl.create_default_context()
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "pt-BR",
     "X-Requested-With": "XMLHttpRequest", "Accept": "application/json, text/javascript, */*"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60, context=ctx) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", type(e).__name__), ""
st, t = get("https://www.sistemafaemg.org.br/senar/cursos/agenda")
m = re.search(r'id="results"[^>]*data-results="([^"]*)"', t) or re.search(r"data-results='([^']*)'", t)
if m:
    d = json.loads(html.unescape(m.group(1)))
    print("EMBUTIDO total", d.get("total"), "chaves", list(d.keys()))
    for it in d["items"][:3]: print(json.dumps(it, ensure_ascii=False)[:1500])
i = t.find("form id=") ; f = re.search(r'<form action="/requisitar-cursos".*?</form>', t, re.S)
if f: print("CAMPOS:", re.findall(r'name="([^"]+)"[^>]*?(?:value="([^"]*)")?', f.group(0)))
for q in ["?q=&page=1", "?q=&area=&tarefacbo=&regiao=&municipio=&data_inicio=&data_fim=&page=2"]:
    st, r = get("https://www.sistemafaemg.org.br/requisitar-cursos" + q)
    print("=== API", q, st, len(r))
    try:
        d = json.loads(r); print("total", d.get("total"), "n", len(d.get("items", [])), list(d.keys()))
        for it in d["items"][:2]: print(json.dumps(it, ensure_ascii=False)[:1500])
    except Exception as e: print(r[:500])
# createItemHtml para saber os campos mostrados
st, c = get("https://www.sistemafaemg.org.br/Content/dist/all.js?version=15.1.12")
k = c.find("var coursesScheduleSearch"); j = c.rfind("createItemHtml", 0, k)
print("RENDER:", re.sub(r"\s+", " ", c[max(0, k-4000):k])[:4000])
