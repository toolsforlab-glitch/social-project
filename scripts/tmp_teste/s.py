import subprocess, urllib.request, re, html
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
U = {
 "rs043": "https://firjan.com.br/data/files/78/56/3B/ED/821B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20%20Extraordinario%2002%20-%20N%20043.2026%20FIC%20%20RIO%20GRANDE%20DO%20SUL.pdf",
 "pr042": "https://firjan.com.br/data/files/7E/61/3E/99/511B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002-%20N%20042.2026%20FIC%20%20PARANA.pdf",
}
for k, u in U.items():
    open(f"/tmp/{k}.pdf", "wb").write(get(u))
    t = subprocess.run(["pdftotext", "-layout", f"/tmp/{k}.pdf", "-"], capture_output=True, text=True).stdout
    t = re.sub(r"[ \t]{2,}", "  ", t); t = re.sub(r"\n\s*\n", "\n", t)
    i = t.find("14.6. Convoca")
    print("=====", k); print(t[i:i+16000])
b = get("https://www2.ifsul.edu.br/ios/202504/incezt").decode("utf-8", "replace")
m = re.search(r"(?s)Processo Seletivo.*", b)
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b))))
print("===== ifsul-ios"); print(t[:9000])
print(sorted(set(re.findall(r'href="([^"]+)"', b)))[:200])
