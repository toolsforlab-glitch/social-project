import re, urllib.request, subprocess
def get(u, raw=False):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    b = urllib.request.urlopen(req, timeout=60).read(); return b if raw else b.decode("utf-8", "replace")
pdf = get("https://sc.senai.br/sites/default/files/inline-files/001_55_2026_Edital_de_EAD.pdf", raw=True)
print("URIS", sorted(set(re.findall(rb"/URI\s*\((.*?)\)", pdf))))
b = get("https://sc.senai.br/editais-gratuidade-senai")
for code in ["0686_26", "0688_26", "0687_26", "0705_26", "0729_26"]:
    hs = [h for h in re.findall(r'href="([^"]+)"', b) if code in h]
    print(code, hs)
    for h in hs[:1]:
        u = h if h.startswith("http") else "https://sc.senai.br" + h
        u = u.replace(" ", "%20")
        try:
            open("/tmp/x.pdf", "wb").write(get(u, raw=True))
            t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
            print("-----", u, len(t)); print(re.sub(r"\n\s*\n+", "\n", t)[:3500])
        except Exception as e:
            print("erro", u, e)
