import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=40); return r.geturl(), r.read(4000000).decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer).*?</\1>", " ", b)))).strip()
for u in ["https://autonomiaerenda.com.br/editais", "https://autonomiaerenda.com.br/"]:
    f, b = get(u); t = tx(b)
    print("=====", u, "->", f, len(t)); print(t[:7000])
    print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if re.search(r"edital|pdf|inscri|curso", h, re.I)))[:80])
