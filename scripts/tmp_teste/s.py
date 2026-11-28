import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|nav|footer|header).*?</\1>", " ", b)))).strip()
b = get("https://www.ifsc.edu.br/editais-eja")
links = sorted(set(re.findall(r'href="(https://www\.ifsc\.edu\.br/web/campus-[^"]+/eja[^"]*)"', b)))
print(links)
for u in links:
    try:
        t = tx(get(u))
        i = t.find("Vagas abertas"); 
        print("=====", u); print(t[max(0,i):i+1800] if i >= 0 else t[:1500])
    except Exception as e: print("=====", u, "erro", e)
