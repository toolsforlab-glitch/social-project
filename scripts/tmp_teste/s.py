import re, urllib.request
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40).read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
h = get("https://www.vitoria.es.gov.br/noticias?q=vix+cursos")
for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([^<]*QualificaVix[^<]*|[^<]*[Cc]ursos? gratuit[^<]*)</a>', h):
    print("LINK", m.group(1), "|", m.group(2).strip())
i = h.find("QualificaVix tem vagas")
print("CONTEXTO", h[max(0,i-700):i+200])
links = re.findall(r'href="([^"]*noticia[^"]*)"', h)
print("NOTICIA-LINKS", len(links), links[:15])
for u in [l for l in links if "qualificavix" in l.lower()][:3]:
    u = u if u.startswith("http") else "https://www.vitoria.es.gov.br" + u
    p = get(u)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p)))
    j = t.find("QualificaVix")
    print("\n=== NOTICIA", u, len(p))
    print(t[j-200:j+2500])
