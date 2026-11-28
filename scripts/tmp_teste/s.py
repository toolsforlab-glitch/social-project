import re, html, urllib.request
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = urllib.request.urlopen(req, timeout=60); return r.read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", b))).strip()
b = get("https://sc.senai.br/editais-gratuidade-senai")
for tr in re.findall(r"<tr.*?</tr>", b, re.S):
    tds = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)
    cel = [tx(x) for x in tds]
    links = re.findall(r'href="([^"]+)"', tr)
    if len(cel) >= 4:
        print(" | ".join(cel[:5]), "||", [l.split("/")[-1] for l in links][:4])
