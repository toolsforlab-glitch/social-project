import subprocess, urllib.request, re
u = "https://firjan.com.br/data/files/F4/94/C4/C6/421B1A10633C0C0A19284EA8/Edital%20Extraordinario%2002%20-%20Edital%20Linguagem%20Simples.pdf"
open("/tmp/ls.pdf", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
t = subprocess.run(["pdftotext", "-layout", "/tmp/ls.pdf", "-"], capture_output=True, text=True).stdout
t = re.sub(r"[ \t]{2,}", "  ", t); t = re.sub(r"\n\s*\n", "\n", t)
print(t[:25000])
