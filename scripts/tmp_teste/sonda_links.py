import re, urllib.request, ssl, html
URLS = ["https://fundec.rj.gov.br/", "https://www.fundec.rj.gov.br/editais", "https://www.faetec.rj.gov.br/", "https://www.faetec.rj.gov.br/inicial-faetec/publicacoes/",
"https://www.saobernardo.sp.gov.br/web/sdect/bora-aprender-2.0", "https://prefeitura.poa.br/smtq/noticias", "https://www.curitiba.pr.gov.br/noticias",
"https://sistemas.maua.sp.gov.br/qualificamaua", "https://www.guarulhos.sp.gov.br/noticias", "https://www.maua.sp.gov.br/noticias",
"https://www.diadema.sp.gov.br/noticias", "https://www.belfordroxo.rj.gov.br/", "https://meriti.rj.gov.br/", "https://www.caxias.rs.gov.br/noticias",
"https://www.pelotas.com.br/noticias", "https://www.pmf.sc.gov.br/noticias/", "https://www.blumenau.sc.gov.br/noticias", "https://portal.contagem.mg.gov.br/portal/noticias",
"https://www.uberlandia.mg.gov.br/noticias/", "https://www.pjf.mg.gov.br/noticias/", "https://www.mg.senac.br/", "https://www.pr.senac.br/cursos/", "https://www.senairs.org.br/cursos"]
ctx = ssl.create_default_context()
for u in URLS:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25, context=ctx)
        t = r.read().decode("utf-8", "replace")
        links = re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, flags=re.S)
        sel = [(h, re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()) for h, x in links]
        sel = [(h, x) for h, x in sel if re.search(r"curso|edital|qualifica|inscri|capacita", x + h, re.I)]
        print(f"== {r.status} {len(t)} {u} | {len(links)} links, {len(sel)} relevantes")
        for h, x in sel[:12]:
            print(f"   {x[:90]} -> {h[:120]}")
    except Exception as e:
        print(f"== ERRO {u} {type(e).__name__} {str(e)[:80]}")
