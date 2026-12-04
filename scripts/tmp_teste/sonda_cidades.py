import sys, re, json, urllib.parse, html as H
sys.path.insert(0, "scripts")
from comum import baixar
F = r"curso|qualifica|capacita|inscri|oficina|vagas|profissionaliz"
def ver(u):
    try:
        b = baixar(u, timeout=30).decode("utf-8", "replace")
    except Exception as e:
        print("ERRO", u, type(e).__name__, str(e)[:120]); return
    if b.lstrip().startswith("[") or b.lstrip().startswith("{"):
        try:
            j = json.loads(b); print("JSON", u, len(j), [ (p.get("date","")[:10], H.unescape((p.get("title") or {}).get("rendered",""))[:70]) for p in j[:4]] if isinstance(j,list) else str(j)[:150])
        except Exception as e: print("JSONERR", u, str(e)[:80], b[:120])
        return
    if "<rss" in b[:500] or "<feed" in b[:500]:
        its = re.findall(r"<item>(.*?)</item>", b, re.S)
        tt = [re.sub(r"<!\[CDATA\[|\]\]>","",(re.search(r"<title>(.*?)</title>", i, re.S) or [None,""])[1])[:70] for i in its[:5]]
        ds = [ (re.search(r"<pubDate>(.*?)</pubDate>", i) or [None,""])[1][:16] for i in its[:2]]
        print("RSS", u, len(its), ds, tt); return
    net = urllib.parse.urlparse(u).netloc.lower()
    links = {}
    for h, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', b, re.S):
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()
        if len(t) < 25: continue
        l = urllib.parse.urljoin(u, H.unescape(h))
        if urllib.parse.urlparse(l).netloc.split(":")[0].lower() != net: continue
        links[l] = t
    rel = [(l, t) for l, t in links.items() if re.search(F, t, re.I)]
    print("HTML", u, len(b), re.findall(r"<title>([^<]{0,60})", b)[:1], "links25:", len(links), "relevantes:", len(rel))
    for l, t in list(links.items())[:3]: print("     ex:", t[:70], "|", l[:90])
    for l, t in rel[:5]: print("     REL:", t[:80], "|", l[:90])
U = """https://www2.recife.pe.gov.br/noticias
https://www2.recife.pe.gov.br/feed
https://www.cuiaba.mt.gov.br/noticias
https://www.cuiaba.mt.gov.br/feed
https://www.serra.es.gov.br/noticias
https://olinda.pe.gov.br/noticias
https://olinda.pe.gov.br/feed/
https://www.feiradesantana.ba.gov.br/
https://www.feiradesantana.ba.gov.br/secom/contagem.asp?idsomar=67
https://prefeituradebelfordroxo.rj.gov.br/feed/
https://prefeituradebelfordroxo.rj.gov.br/wp-json/wp/v2/posts?per_page=3&_fields=date,link,title
https://www.ananindeua.pa.gov.br/noticias
https://www.ananindeua.pa.gov.br/feed/
https://jundiai.sp.gov.br/noticias/
https://jundiai.sp.gov.br/feed/
https://jundiai.sp.gov.br/wp-json/wp/v2/posts?per_page=3&_fields=date,link,title
https://www.carapicuiba.sp.gov.br/noticias
https://www.itaquaquecetuba.sp.gov.br/noticias
https://www.itaquaquecetuba.sp.gov.br/feed/
https://www.blumenau.sc.gov.br/noticias
https://www.franca.sp.gov.br/noticias
https://www.franca.sp.gov.br/feed/
https://www.ribeiraodasneves.mg.gov.br/noticias
https://www.ribeiraodasneves.mg.gov.br/feed/
https://portal.barueri.sp.gov.br/noticias
https://www.limeira.sp.gov.br/sitenovo/noticias.php
https://www.limeira.sp.gov.br/
https://www.guaruja.sp.gov.br/feed/
https://www.guaruja.sp.gov.br/noticias/
https://www.sumare.sp.gov.br/
https://www.vilavelha.es.gov.br/noticias
https://caxias.rs.gov.br/noticias
https://www.juazeirodonorte.ce.gov.br/noticias
https://www.caucaia.ce.gov.br/noticias
https://www.cariacica.es.gov.br/noticias
https://www.cariacica.es.gov.br/feed/
https://www.pmfi.pr.gov.br/noticias
https://petrolina.pe.gov.br/noticias
https://petrolina.pe.gov.br/feed/
https://caruaru.pe.gov.br/noticias
https://caruaru.pe.gov.br/feed/
https://www.pmvc.ba.gov.br/feed/
https://www.pmvc.ba.gov.br/noticias/
https://www.camacari.ba.gov.br/feed/
https://www.teresina.pi.gov.br/feed/
https://www.teresina.pi.gov.br/wp-json/wp/v2/posts?search=cursos&per_page=3&_fields=date,link,title
https://www.saoluis.ma.gov.br/noticias
https://www.aracaju.se.gov.br/noticias
https://www.guarulhos.sp.gov.br/index.php/todas-noticias
https://www.guarulhos.sp.gov.br/rss.xml
https://portal.diadema.sp.gov.br/feed/
https://www.pjf.mg.gov.br/noticias/
https://www.saobernardo.sp.gov.br/noticias""".split()
for u in U: ver(u)
