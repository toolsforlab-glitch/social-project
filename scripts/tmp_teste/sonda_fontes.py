"""Sonda temporária (T8, 9/12/2026, 2.ª volta): que endereços de notícias do Sesc e de prefeituras abrem a partir do GitHub."""
import json, re, urllib.request, ssl

DOMINIOS = {
    "Sesc AL": "https://www.sescalagoas.com.br", "Sesc AL admin": "https://www.sescalagoas.com.br/admin",
    "Sesc CE": "https://www.fecomercio-ce.com.br/sescce",
    "Sesc PI a": "https://www.sescpi.com.br", "Sesc PI b": "https://www.sesc-pi.com.br", "Sesc PI c": "https://www.pi.sesc.com.br",
    "Sesc AC a": "https://www.sescacre.com.br", "Sesc AC b": "https://www.sesc-ac.com.br", "Sesc AC c": "https://www.sescac.com.br",
    "Sesc PB": "https://www.sescpb.com.br", "Sesc PE": "https://www.sescpe.org.br", "Sesc RR": "https://www.sescrr.com.br",
    "Sesc AM": "https://www.sesc-am.com.br", "Sesc SE": "https://www.sesc-se.com.br", "Sesc RN": "https://sescrn.com.br",
    "PM Feira de Santana": "https://www.feiradesantana.ba.gov.br",
}
SUFIXOS = ["/wp-json/wp/v2/posts?search=gratuidade&per_page=5&_fields=date,link,title", "/?s=PCG&feed=rss2",
           "/?s=cursos&feed=rss2", "/feed/", "/"]
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) EstudarDeGraca/1.0"}

def abrir(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=25)
        return r.status, r.headers.get("Content-Type", ""), r.read(400000).decode("utf-8", "replace"), r.geturl()
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", None) or type(e).__name__, "", "", u

for nome, d in DOMINIOS.items():
    print(f"=== {nome} ({d})")
    for s in SUFIXOS:
        st, ct, txt, final = abrir(d + s)
        info = ""
        if txt.lstrip().startswith("["):
            try:
                j = json.loads(txt); info = "WP " + " | ".join(f"{x['date'][:10]} {x['title']['rendered'][:45]}" for x in j[:3])
            except Exception:  # noqa: BLE001
                info = "json?"
        elif "<item>" in txt:
            its = re.findall(r"<item>.*?<title>(.*?)</title>.*?(?:<pubDate>(.*?)</pubDate>)?", txt, re.S)[:3]
            info = (txt[:80].replace(chr(10)," ") if "encoding" in txt[:100] else "") + f" RSS {txt.count('<item>')} itens: " + " | ".join(f"{(p or '')[5:16]} {re.sub(r'<!\[CDATA\[|\]\]>', '', t)[:45]}" for t, p in its)
        elif txt:
            curso = len(re.findall(r"curso|qualifica", txt, re.I)); info = f"HTML {len(txt)} letras, 'curso/qualifica' {curso}x"
        print(f"  {s[:40]:40} → {st} {ct[:25]} {info[:220]}" + (f" [final {final}]" if final != d + s else ""))
