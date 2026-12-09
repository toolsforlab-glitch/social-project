"""Sonda temporária (T8, 9/12/2026): que endereços de notícias do Sesc e de prefeituras abrem a partir do GitHub."""
import json, re, urllib.request, ssl

DOMINIOS = {
    "Sesc RN": "https://sescrn.com.br", "Sesc SE": "https://www.sesc-se.com.br", "Sesc RO": "https://www.sescro.com.br",
    "Sesc PB": "https://www.sescpb.com.br", "Sesc PE": "https://www.sescpe.org.br", "Sesc RR": "https://www.sescrr.com.br",
    "Sesc TO": "https://www.sescto.com.br", "Sesc BA": "https://www.sescbahia.com.br", "Sesc CE": "https://www.sesc-ce.com.br",
    "Sesc MA": "https://www.sescma.com.br", "Sesc PA": "https://www.sesc-pa.com.br", "Sesc AM": "https://www.sesc-am.com.br",
    "Sesc AP": "https://www.sescap.com.br",
    "PM Feira de Santana": "https://www.feiradesantana.ba.gov.br", "PM Juiz de Fora": "https://www.pjf.mg.gov.br",
    "PM Joinville": "https://www.joinville.sc.gov.br", "PM Vila Velha": "https://www.vilavelha.es.gov.br",
    "PM Mauá": "https://www.maua.sp.gov.br",
}
SUFIXOS = ["/wp-json/wp/v2/posts?search=curso&per_page=5&_fields=date,link,title", "/?s=curso&feed=rss2", "/feed/",
           "/noticias", "/"]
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
            info = f"RSS {txt.count('<item>')} itens: " + " | ".join(f"{(p or '')[5:16]} {re.sub(r'<!\[CDATA\[|\]\]>', '', t)[:45]}" for t, p in its)
        elif txt:
            curso = len(re.findall(r"curso|qualifica", txt, re.I)); info = f"HTML {len(txt)} letras, 'curso/qualifica' {curso}x"
        print(f"  {s[:40]:40} → {st} {ct[:25]} {info[:220]}" + (f" [final {final}]" if final != d + s else ""))
