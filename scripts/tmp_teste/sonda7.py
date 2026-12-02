import sys, re, html
sys.path.insert(0, "scripts")
from comum import baixar
def texto(b):
    b = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", b)
    b = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr|td|a)>", "\n", b)
    t = html.unescape(re.sub(r"<[^>]+>", " ", b))
    return [re.sub(r"[ \t]+", " ", l).strip() for l in t.split("\n") if l.strip()]
b = baixar("https://www2.praiagrande.sp.gov.br/qualifica-pg", timeout=40).decode("utf-8","replace")
i = b.find("CONFEITEIRO"); print("HTMLQ", re.sub(r"\s+"," ", b[i-1500:i+900]))
for u in ["https://www.praiagrande.sp.gov.br/noticia/qualifica-pg-abre-inscricoes--para-curso-gratuito-de-confeiteiro",
          "https://www.praiagrande.sp.gov.br/noticia/qualifica-pg-inscricoes-abertas-para-o-curso-de-assistente-administrativo",
          "https://www.praiagrande.sp.gov.br/noticia/qualifica-pg-abre-inscricoes-para-dois-novos-cursos-"]:
    try:
        b = baixar(u, timeout=40).decode("utf-8", "replace"); L = texto(b)
        ini = next((i for i, l in enumerate(L) if l.startswith("Qualifica PG")), 0)
        print("OK", u)
        for l in L[ini: ini+45]: print("   T", l[:400])
        for h in re.findall(r'href="([^"]+)"', b):
            if re.search(r"forms|inscri|qualifica|linktr|linkr|docs.google", h, re.I): print("   A", h[:160])
    except Exception as e: print("ERRO", u, type(e).__name__, str(e)[:150])
