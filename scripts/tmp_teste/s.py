import re, urllib.request, html, subprocess
def get(u, raw=False):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    b = urllib.request.urlopen(req, timeout=60).read(); return b if raw else b.decode("utf-8", "replace")
for pag, chave in [("https://www.ifsc.edu.br/web/campus-sao-carlos/eja", "01/2026/Proeja"), ("https://www.ifsc.edu.br/web/campus-cacador/eja", "2027/1")]:
    b = get(pag)
    i = b.find(chave)
    trecho = b[max(0, i-3000):i+1500]
    hs = re.findall(r'href="([^"]+)"', trecho)
    print("=====", pag, hs[-8:])
    for h in hs:
        if re.search(r"documents|\.pdf|edital", h, re.I) and "ifsc" in (h if h.startswith("http") else "https://www.ifsc.edu.br"):
            u = h if h.startswith("http") else "https://www.ifsc.edu.br" + h
            try:
                d = get(u, raw=True)
                if d[:4] != b"%PDF": continue
                open("/tmp/x.pdf", "wb").write(d)
                t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
                t = re.sub(r"\n\s*\n+", "\n", t)
                print("-----", u); print(t[:5000])
            except Exception as e: print("erro", u, e)
