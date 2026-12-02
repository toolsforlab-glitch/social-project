import sys, re, html
sys.path.insert(0, "scripts")
from comum import baixar
def texto(b):
    b = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", b)
    b = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr|td|a)>", "\n", b)
    t = html.unescape(re.sub(r"<[^>]+>", " ", b))
    return [re.sub(r"[ \t]+", " ", l).strip() for l in t.split("\n") if l.strip()]
for u in ["https://www2.praiagrande.sp.gov.br/qualifica-pg", "https://www.praiagrande.sp.gov.br/qualifica-pg", "http://pgcursos.praiagrande.sp.gov.br/", "https://www.praiagrande.sp.gov.br/pgnoticias/noticias/assunto_noticia.asp?idAssunto=52"]:
    try:
        b = baixar(u, timeout=40).decode("utf-8", "replace")
        L = texto(b)
        print("OK", u, len(b), len(L))
        ini = next((i for i, l in enumerate(L) if re.search(r"qualifica|curso", l, re.I)), 0)
        for l in L[max(0, ini-3): ini+70]: print("   T", l[:170])
        for h, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', b, re.S):
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()
            if re.search(r"inscri|curso|forms|qualifica|noticia_01", h + t, re.I): print("   A", h[:140], "|", t[:80])
    except Exception as e: print("ERRO", u, type(e).__name__, str(e)[:150])
