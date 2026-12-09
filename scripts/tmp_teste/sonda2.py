"""Sonda temporária (T8, 9/12/2026): portais PSG do Senac nos outros estados (mesma plataforma do Senac SE?) e fontes
catalogadas por ligar."""
import json, re, urllib.request
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) EstudarDeGraca/1.0"}
def abrir(u, n=300000):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=25)
        return r.status, r.headers.get("Content-Type", ""), r.read(n).decode("utf-8", "replace"), r.geturl()
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", None) or type(e).__name__, "", "", u
UFS = "ac al am ap ba ce df es go ma mg ms mt pa pb pe pi pr rj rn ro rr rs sc se sp to".split()
print("##### portais psg.<uf>.senac.br")
for uf in UFS:
    st, ct, t, f = abrir(f"https://psg.{uf}.senac.br/api/course/filter?page=1&limit=3")
    info = ""
    if t.lstrip().startswith("{"):
        try:
            d = json.loads(t); info = f"JSON total={(d.get('meta') or {}).get('totalItems')} pags={(d.get('meta') or {}).get('totalPages')} ex={[x.get('title') for x in (d.get('items') or [])][:2]}"
        except Exception:  # noqa: BLE001
            info = "json?"
    elif t:
        info = f"HTML {len(t)} [{re.sub(r'\\s+',' ',(re.search(r'<title>(.*?)</title>', t, re.S) or [None,''])[1])[:60]}]"
    st2, _, t2, f2 = abrir(f"https://psg.{uf}.senac.br/")
    print(f"{uf}: api→ {st} {ct[:20]} {info[:200]} | raiz→ {st2} {len(t2)} final={f2[:60]}")
print("##### fontes por ligar")
URLS = ["https://www.mt.senac.br/Noticias/", "https://www.mt.senac.br/wp-json/wp/v2/posts?search=gratuito&per_page=5&_fields=date,link,title",
        "https://www.ifb.edu.br/estude-no-ifb/noticias", "https://www.ifb.edu.br/campus-ceilandia/30065-selecoes-em-andamento-ifb-campus-ceilandia",
        "https://www.ifb.edu.br/index.php?format=feed&type=rss", "https://portal.ifce.edu.br/processos-seletivos/buscar/?tipo=2",
        "https://portal.ifce.edu.br/noticias/", "https://unipacealece.al.ce.gov.br/cursos/inscriscao_aberta",
        "https://prefeiturademossoro.com.br/noticias", "https://prefeiturademossoro.com.br/wp-json/wp/v2/posts?search=cursos&per_page=5&_fields=date,link,title",
        "https://ifsertaope.edu.br/wp-json/wp/v2/posts?search=cursos&per_page=5&_fields=date,link,title", "https://ifsertaope.edu.br/?s=cursos&feed=rss2",
        "http://senai-to.com.br/", "https://www.senai-to.com.br/wp-json/wp/v2/posts?search=gratuito&per_page=5&_fields=date,link,title",
        "https://www.araguaina.to.gov.br/noticias", "https://www.araguaina.to.gov.br/wp-json/wp/v2/posts?search=cursos&per_page=5&_fields=date,link,title",
        "https://cmzl.ifam.edu.br/editais/", "https://prosel.ifpa.edu.br/", "https://www.rn.senac.br/noticia", "https://www.mt.senac.br/"]
for u in URLS:
    st, ct, t, f = abrir(u)
    info = ""
    if t.lstrip().startswith("["):
        try:
            j = json.loads(t); info = "WP " + " | ".join(f"{x['date'][:10]} {x['title']['rendered'][:50]}" for x in j[:3])
        except Exception:  # noqa: BLE001
            info = "json?"
    elif "<item>" in t:
        info = f"RSS {t.count('<item>')}: " + " | ".join(re.sub(r'<!\[CDATA\[|\]\]>', '', x)[:50] for x in re.findall(r"<item>.*?<title>(.*?)</title>", t, re.S)[:3])
    elif t:
        info = f"HTML {len(t)}, curso {len(re.findall(r'curso', t, re.I))}x, links-curso: " + " | ".join(re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',m))[:60] for m in re.findall(r"<a[^>]*>([^<]{25,140}(?:[Cc]urso|[Ii]nscri|[Vv]aga|[Ss]ele)[^<]{0,80})</a>", t)[:3])
    print(f"{u[:80]} → {st} {ct[:20]} {info[:300]}" + (f" [final {f[:70]}]" if f != u else ""))
