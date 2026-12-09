"""Sonda temporária (T8): Fábricas de Cultura e Minas Forma a partir do GitHub."""
import json, re, urllib.request
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) EstudarDeGraca/1.0"}
def abrir(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=25)
        return r.status, r.headers.get("Content-Type", ""), r.read(600000).decode("utf-8", "replace"), r.geturl()
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", None) or type(e).__name__, "", "", u
for u in ["https://www.fabricadecultura.org.br/", "https://www.fabricadecultura.org.br/wp-json/wp/v2/posts?per_page=5&_fields=date,link,title",
          "https://www.fabricadecultura.org.br/feed/", "https://social.mg.gov.br/trabalho-e-emprego/educacao-profissional/minas-forma",
          "https://social.mg.gov.br/noticias", "https://www.fabricadecultura.org.br/cursos/"]:
    st, ct, t, f = abrir(u)
    info = ""
    if t.lstrip().startswith("["):
        try:
            j = json.loads(t); info = "WP " + " | ".join(f"{x['date'][:10]} {x['title']['rendered'][:60]}" for x in j[:5])
        except Exception:  # noqa: BLE001
            info = "json?"
    elif "<item>" in t:
        info = f"RSS {t.count('<item>')}: " + " | ".join(re.sub(r'<!\[CDATA\[|\]\]>', '', x)[:60] for x in re.findall(r"<item>.*?<title>(.*?)</title>", t, re.S)[:5])
    elif t:
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)))
        frases = re.findall(r"[^.]{0,90}(?:inscri[çc][õo]es|pré-inscri|cronograma|turmas|2027|janeiro)[^.]{0,90}", txt, re.I)[:6]
        info = f"HTML {len(t)}; " + " || ".join(x.strip()[:170] for x in frases)
    print(f"{u} → {st} {ct[:20]} {info[:900]}" + (f" [final {f}]" if f != u else ""))
