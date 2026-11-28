import re, subprocess, urllib.request
B = "https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/assistencia-social-e-direitos-humanos/"
open("/tmp/p.pdf", "wb").write(urllib.request.urlopen(urllib.request.Request(B + "pmqer-novembro.pdf", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
t = subprocess.run(["pdftotext", "-layout", "/tmp/p.pdf", "-"], capture_output=True, text=True).stdout
i = t.find("Programador"); j = t.find("Período: 03/11/2026")
print(re.sub(r"[ \t]{2,}", "  ", t[j-6000:]))
