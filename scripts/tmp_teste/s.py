import re, ssl, urllib.request, html, json
ctx = ssl.create_default_context()
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "pt-BR",
     "X-Requested-With": "XMLHttpRequest"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60, context=ctx) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", type(e).__name__), ""
for q in ["?pagina=2", "?q=&pagina=3", "?pagina=95", "?pagina=96"]:
    st, r = get("https://www.sistemafaemg.org.br/requisitar-cursos" + q)
    try:
        d = json.loads(r); print(q, d["total"], len(d["items"]), [ (i["Item2"]["TarefaNomePopular"], i["Item2"]["DataInicio"]) for i in d["items"][:3]])
    except Exception: print(q, st, r[:200])
st, r = get("https://www.sistemafaemg.org.br/senar/cursos/agenda?q=Pedreiro")
m = re.search(r'id="results"[^>]*data-results="([^"]*)"', r)
print("AGENDA?q=Pedreiro total:", json.loads(html.unescape(m.group(1)))["total"] if m else None)
for u in ["https://www.sistemafaemg.org.br/senar/cursos/formacao-profissional-rural"]:
    st, t = get(u)
    links = sorted(set(re.findall(r'href="(/senar/cursos/[^"#?]+)"', t)))
    print("CATALOGO", st, len(links), links[:40])
    if len(links) > 5:
        st, c = get("https://www.sistemafaemg.org.br" + links[5])
        txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", c))))
        i = txt.find("CURSOS >"); print("CURSO", links[5], txt[i:i+2500])
