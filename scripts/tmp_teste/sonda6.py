import sys, re
sys.path.insert(0, "scripts")
from comum import baixar
for u in ["https://www.salvador.ba.gov.br/", "https://salvador.ba.gov.br/noticias/", "https://www.treinarparaempregar.salvador.ba.gov.br/", "https://treinarparaempregar.salvador.ba.gov.br/wp-json/wp/v2/posts?per_page=5&_fields=date,link,title"]:
    try:
        b = baixar(u, timeout=40).decode("utf-8", "replace")
        datas = sorted(set(re.findall(r"20\d\d-\d\d-\d\d", b)))[-4:]
        hrefs = [h for h in re.findall(r'href="([^"]+)"', b) if "salvador" in h][:0]
        tit = re.findall(r"<title>([^<]{0,90})", b)
        print("OK", u, len(b), "datas", datas, "title", tit[:1])
        for m in re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*>([^<]{25,110})</a>', b)[:12]: print("   ", m[0][:110], "|", m[1].strip()[:80])
    except Exception as e: print("ERRO", u, type(e).__name__, str(e)[:120])
