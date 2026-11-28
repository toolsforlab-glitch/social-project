import re, urllib.request, subprocess, html
def get(u, raw=False):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    b = urllib.request.urlopen(req, timeout=60).read(); return b if raw else b.decode("utf-8", "replace")
b = get("https://sc.senai.br/editais-gratuidade-senai")
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b))))
i = t.find("Unidade de Execu"); print("CABEÇALHO:", t[max(0, i-2500):i])
for f in ["001_120_2026_Edital_de_Gratuidade.pdf", "001_120_2026__Adendo_Prazo_Excel_Basico.pdf", "001_122_2026_Edital_de_Gratuidade_v1.pdf"]:
    hs = [h for h in re.findall(r'href="([^"]+)"', b) if f in h]
    u = hs[0] if hs[0].startswith("http") else "https://sc.senai.br" + hs[0]
    open("/tmp/x.pdf", "wb").write(get(u.replace(" ", "%20"), raw=True))
    x = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
    print("=====", u); print(re.sub(r"\n\s*\n+", "\n", x)[:4500])
