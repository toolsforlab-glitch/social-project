import re, sys, html
sys.path.insert(0, ".")
from comum import baixar_final
URLS = [
 "https://www.firjan.com.br/firjansenai/",
 "https://www.firjan.com.br/",
 "https://senaies.com.br/",
 "https://www.pe.senai.br/editais/",
 "https://www.fiema.org.br/senai",
 "https://www.fieam.org.br/senai",
 "https://am.senac.br/programa-senac-de-gratuidade/consulta-de-vaga/",
]
for u in URLS:
    print("=" * 100); print(u)
    try:
        b, fim = baixar_final(u, timeout=40)
        t = b.decode("utf-8", "replace")
        tit = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
        print("OK", len(b), "->", fim, "|", (tit.group(1).strip()[:100] if tit else ""))
        links = []
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S | re.I):
            txt = re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip()
            h = html.unescape(m.group(1))
            if re.search(r"gratu|edita|vaga|comunicado|\.pdf|processo|sele", h + " " + txt, re.I):
                links.append(f"{txt[:70]} -> {h}")
        for l in list(dict.fromkeys(links))[:60]: print("  ", l)
    except Exception as e:
        print("ERRO", type(e).__name__, str(e)[:200])
