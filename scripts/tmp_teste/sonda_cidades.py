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
    nt = sorted({urllib.parse.urljoin(u, H.unescape(h)) for h in re.findall(r'href="([^"#]*not[ií]c[^"#]*)"', b, re.I)})[:8]
    if nt: print("     NOTICIAS:", nt)
U = """https://www.carapicuiba.sp.gov.br/
https://www.carapicuiba.sp.gov.br/wp-json/wp/v2/posts?per_page=2&_fields=date,link,title
https://www.blumenau.sc.gov.br/
https://www.ribeiraodasneves.mg.gov.br/
https://www.ribeiraodasneves.mg.gov.br/wp-json/wp/v2/posts?per_page=2&_fields=date,link,title
https://portal.barueri.sp.gov.br/
https://www.juazeirodonorte.ce.gov.br/
https://www.caucaia.ce.gov.br/
https://caruaru.pe.gov.br/
https://caruaru.pe.gov.br/wp-json/wp/v2/posts?per_page=2&_fields=date,link,title
https://www.ananindeua.pa.gov.br/
https://petrolina.pe.gov.br/wp-json/wp/v2/posts?per_page=2&_fields=date,link,title
https://www.pmvc.ba.gov.br/wp-json/wp/v2/posts?per_page=2&_fields=date,link,title
https://www.pmvc.ba.gov.br/category/noticias/
https://www.serra.es.gov.br/
https://www.sumare.sp.gov.br/Noticias.php
https://olinda.pe.gov.br/noticias?categoria=desenvolvimento-economico
https://www.cuiaba.mt.gov.br/noticias?busca=curso
https://jundiai.sp.gov.br/?s=curso
https://prefeituradebelfordroxo.rj.gov.br/wp-json/wp/v2/posts?search=curso&per_page=5&_fields=date,link,title""".split()
for u in U: ver(u)
