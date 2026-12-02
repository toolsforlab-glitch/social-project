import sys, json
sys.path.insert(0, "scripts")
from comum import baixar
for u in ["https://www.salvador.ba.gov.br/wp-json/wp/v2/posts?per_page=3&_fields=date,link,title",
          "https://www.salvador.ba.gov.br/wp-json/wp/v2/posts?search=cursos&per_page=5&_fields=date,link,title",
          "https://comunicacao.salvador.ba.gov.br/wp-json/wp/v2/posts?search=cursos%20gratuitos&per_page=8&_fields=date,link,title",
          "https://comunicacao.salvador.ba.gov.br/wp-json/wp/v2/posts?search=qualifica%C3%A7%C3%A3o&per_page=8&_fields=date,link,title"]:
    try:
        b = baixar(u, timeout=40).decode("utf-8", "replace")
        try:
            d = json.loads(b); print("OK", u[:70], len(d) if isinstance(d, list) else str(d)[:150])
            if isinstance(d, list):
                for p in d[:8]: print("   ", p.get("date"), p.get("link"), str(p.get("title"))[:90])
        except Exception: print("NAOJSON", u[:70], b[:200].replace("\n"," "))
    except Exception as e: print("ERRO", u[:70], type(e).__name__, str(e)[:120])
