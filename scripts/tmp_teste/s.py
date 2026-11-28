import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.geturl(), r.read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b)))).strip()
f, b = get("https://www.senaipr.org.br/qualifica-parana/"); t = tx(b); print("->", f, len(t)); print(t[:7000])
print(sorted(set(h for h in re.findall(r'href="([^"]+)"', b) if not re.search(r"\.(css|png|ico)|fonts", h)))[:80])
print(sorted(set(re.findall(r'["\'](/[^"\']*(?:json|api|jsp|ajax)[^"\']*)["\']', b)))[:20])
