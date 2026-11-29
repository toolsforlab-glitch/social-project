import re, ssl, urllib.request, html
ctx = ssl.create_default_context()
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "pt-BR"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40, context=ctx) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", type(e).__name__), u, ""
URLS = ["https://www.sistemafaemg.org.br/senar/cursos/agenda", "https://senar-rs.com.br/", "https://www.senarrs.com.br/", "https://www.sistemafarsul.com.br/senar", "https://sistemafaeb.org.br/cursos-senar/", "https://sistemafaeb.org.br/centros-de-capacitacao-regional/"]
for u in URLS:
    st, fin, t = get(u)
    print("=====", u, st, fin, len(t))
    links = sorted(set(re.findall(r'href="([^"#]+)"', t)))
    alvo = [l for l in links if re.search(r"curso|agenda|turma|treinament|capacita|calend|programa|inscri|formac", l, re.I)]
    print("LINKS:", " | ".join(alvo[:90]))
    txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", t))))
    for m in re.finditer(r"[^.]{0,120}(gratuit|agenda|turma|inscri)[^.]{0,160}", txt, re.I):
        print("  >", m.group(0).strip()[:280])
        if m.start() > 40000: break
st, fin, t = get("https://www.sistemafaemg.org.br/senar/cursos/agenda")
print("===== AGENDA MG forms/scripts")
for m in re.findall(r"<form[^>]*>|<select[^>]*>|data-[a-z-]+=\"[^\"]{0,80}\"|fetch\([^)]{0,120}\)|url:\s*['\"][^'\"]+|/api/[^\"' ]+|ajax[^\"' ]{0,80}", t)[:60]:
    print(" ", m[:200])
i = t.find("Agenda"); print(re.sub(r"\s+"," ",t[i:i+6000]) if i>=0 else "")
