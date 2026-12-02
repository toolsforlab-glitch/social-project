import sys, re
sys.path.insert(0, "scripts")
from comum import baixar
def ver(u, filtro=r"qualifica|curso|capacita|noticia", n=25):
    try:
        b = baixar(u, timeout=40).decode("utf-8", "replace")
        print("OK", u, len(b), re.findall(r"<title>([^<]{0,90})", b)[:1])
        vistos = set()
        for h, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', b, re.S):
            t = re.sub(r"<[^>]+>", " ", t); t = re.sub(r"\s+", " ", t).strip()
            if re.search(filtro, h + " " + t, re.I) and h not in vistos:
                vistos.add(h); print("   ", h[:120], "|", t[:90])
                if len(vistos) >= n: break
        return b
    except Exception as e: print("ERRO", u, type(e).__name__, str(e)[:150])
b = ver("https://www.praiagrande.sp.gov.br/")
ver("https://linktr.ee/qualificapg", r".", 30)
ver("https://www.praiagrande.sp.gov.br/pgnoticias/", r"noticia|curso|qualifica", 30)
for u in ["https://www.praiagrande.sp.gov.br/qualificapg", "https://www.praiagrande.sp.gov.br/qualificapg/", "https://www.praiagrande.sp.gov.br/wp-json/wp/v2/posts?per_page=3"]:
    ver(u, r"curso|inscri|qualifica", 30)
