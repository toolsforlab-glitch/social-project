import re, urllib.request, json
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return str(e), ""
for u in ["https://firjansenai.com.br/", "https://firjansenai.com.br/sitemap.xml", "https://firjansenai.com.br/robots.txt",
          "https://firjansenai.com.br/cursos?gratuito=true", "https://www.firjan.com.br/senai/cursos-gratuitos.htm",
          "https://firjansenai.com.br/cursos-gratuitos", "https://firjansenai.com.br/api/cursos"]:
    s, t = get(u)
    print("=====", u, s, len(t))
    links = sorted(set(re.findall(r'href="([^"]*(?:gratu|edital|bolsa|qualifica|curso)[^"]*)"', t, re.I)))[:40]
    for l in links: print("  ", l)
    if "sitemap" in u or "robots" in u: print(t[:1500])
    m = re.findall(r'(?i)[^<>]{0,80}gratu[^<>]{0,120}', t)[:8]
    for x in m: print("  TXT:", " ".join(x.split()))
    apis = sorted(set(re.findall(r'["\'](https?://[^"\']*(?:api|graphql)[^"\']*)["\']', t)))[:10]
    for a in apis: print("  API:", a)
