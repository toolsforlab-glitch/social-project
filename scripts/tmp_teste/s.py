import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.geturl(), r.read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b)))).strip()
f, b = get("https://www.sistemafiep.org.br/gratuidade/")
t = tx(b); print(t[3400:9000]); print(sorted(set(re.findall(r'(?:href|data-href|data-url)="([^"]+)"', b)))[:80])
print(sorted(set(re.findall(r'https?://[^"\'\s<>]+', b)))[:80])
