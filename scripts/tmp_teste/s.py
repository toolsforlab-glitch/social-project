import re, urllib.request
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40).read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
def txt(p):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p)))
h = get("https://www.vitoria.es.gov.br/noticias?q=vix+cursos")
links = re.findall(r"""href=['"](/noticia/[^'"]+)['"][^>]*>([^<]+)</a>""", h)
print("TOTAL", len(links))
q = [(u, t) for u, t in links if re.search(r"qualificavix|vix-cursos|cursos?-gratuit|qualifica", u, re.I)]
for u, t in q:
    print("LINK", u, "|", t.strip())
for u, t in q[:4]:
    p = txt(get("https://www.vitoria.es.gov.br" + u))
    j = p.rfind(t.strip()[:40])
    print("\n=== NOTICIA", u)
    print(p[j:j+3000])
