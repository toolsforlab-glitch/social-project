import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}
def get(u, data=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=H), timeout=40)
        return r.read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
corpo = urllib.parse.urlencode({"modalidade": "", "formulario": "idade=&categoria=&modalidade=&local=", "local": ""}).encode()
t = get("https://vixcursos.vitoria.es.gov.br/search.json?start=0&length=100", corpo)
print("=== SEARCH", t[:200])
try:
    d = json.loads(t)
    print("recordsTotal", d.get("recordsTotal"), "recordsFiltered", d.get("recordsFiltered"), "chaves", list(d))
    for x in d.get("data", []):
        print(json.dumps(x, ensure_ascii=False, indent=1)[:6000])
except Exception as e:
    print("json falhou", e)
for u in ["https://vixcursos.vitoria.es.gov.br/", "https://vixcursos.vitoria.es.gov.br/sobre",
          "https://www.vitoria.es.gov.br/qualificavix", "https://www.vitoria.es.gov.br/noticias?q=vix+cursos",
          "https://www.vitoria.es.gov.br/cidadao/qualificacao-profissional"]:
    h = get(u)
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
    print("\n=== PAGINA", u, len(h), txt[:300])
    for m in re.finditer(r".{0,160}gratuit.{0,160}", txt, re.I):
        print("  GRAT:", m.group(0))
    for m in set(re.findall(r'href="([^"]*(?:noticia|qualifica)[^"]*)"', h, re.I)):
        print("  LINK:", m)
