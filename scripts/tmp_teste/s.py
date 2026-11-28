import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.geturl(), r.read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b)))).strip()
for u in ["https://moodle.ifrs.edu.br/", "https://ead.ifrs.edu.br/", "https://cursoslivres.ifrs.edu.br/", "https://ingresso.ifrs.edu.br/", "https://moodle.ifrs.edu.br/course/index.php"]:
    try:
        f, b = get(u); t = tx(b)
        print("=====", u, "->", f, len(t)); print(t[:2500])
        print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"curso|course|categor|edital|FIC|extens", h, re.I)))[:40])
    except Exception as e: print("=====", u, "erro", e)
