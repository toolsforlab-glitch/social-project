import re, ssl, urllib.request, html, subprocess
ctx = ssl.create_default_context()
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "pt-BR"}
def get(u, data=None, extra=None):
    try:
        h = dict(H); h.update(extra or {})
        with urllib.request.urlopen(urllib.request.Request(u, data=data, headers=h), timeout=60, context=ctx) as r:
            return r.status, r.read()
    except Exception as e:
        return getattr(e, "code", type(e).__name__), b""
st, t = get("https://www.sistemafaemg.org.br/senar/cursos/agenda"); t = t.decode("utf-8", "replace")
js = sorted(set(re.findall(r'<script[^>]+src="([^"]+)"', t)))
print("JS:", js)
for m in re.finditer(r"coursesScheduleSearch|v_CoursesScheduleSearchTab|requisitar-cursos|CoursesSchedule", t):
    print("INLINE:", re.sub(r"\s+", " ", t[max(0, m.start()-300):m.start()+600]))
    break
for s in js:
    u = s if s.startswith("http") else "https://www.sistemafaemg.org.br" + s
    if "jquery" in u.lower() or "bootstrap" in u.lower(): continue
    st, c = get(u); c = c.decode("utf-8", "replace")
    for m in re.finditer(r"coursesScheduleSearch", c):
        print("== em", u); print(re.sub(r"\s+", " ", c[max(0, m.start()-200):m.start()+2500])); break
for nome in ("area", "regiao"):
    m = re.search(r'<select[^>]*id="%s"[^>]*>(.*?)</select>' % nome, t, re.S)
    if m: print(nome.upper(), re.findall(r'<option[^>]*value="([^"]*)"[^>]*>([^<]*)', m.group(1))[:30])
st, b = get("https://sistemafaeb.org.br/cursos-senar/"); b = b.decode("utf-8", "replace")
pdfs = sorted(set(re.findall(r'href="(https://sistemafaeb\.org\.br/wp-content/uploads/[^"]+\.pdf)"', b)))
print("PDFS BA:", "\n".join(pdfs))
txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b))))
i = txt.find("PROGRAMA"); print("TXT BA:", txt[txt.find("Cursos"):][:2500])
ult = [p for p in pdfs if re.search(r"(NOVEMBRO|DEZEMBRO)-26", p, re.I)] or pdfs[-2:]
for p in ult:
    st, d = get(p); open("/tmp/x.pdf", "wb").write(d)
    out = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
    print("=== PDF", p, st, len(d)); print(out[:5000])
