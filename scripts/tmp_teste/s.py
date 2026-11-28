import re, urllib.request, html, json
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
    return r.geturl(), r.read(3000000).decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer|header).*?</\1>", " ", b)))).strip()
for u in ["https://vixcursos.vitoria.es.gov.br/", "https://prefeitura.pbh.gov.br/assistencia-social/programa-municipal-de-qualificacao-profissional",
          "https://prefeitura.pbh.gov.br/noticias/pbh-oferece-75-vagas-em-cursos-gratuitos-de-qualificacao-profissional", "https://utramig.mg.gov.br/editais"]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(b)); print(t[:3500])
        links = sorted(set(h for h in re.findall(r'(?:href|src)="([^"]+)"', b) if re.search(r"api|curso|edital|informativo|pdf|\.js", h, re.I)))
        print("LINKS", links[:60])
    except Exception as e:
        print("=====", u, "ERRO", e)
