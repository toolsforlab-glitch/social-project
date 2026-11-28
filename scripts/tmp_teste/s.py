import re, urllib.request, subprocess, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read()
open("/tmp/x.pdf", "wb").write(get("https://ingresso.ifc.edu.br/wp-content/uploads/2026/11/Edital-87-2026.pdf"))
t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
i = t.find("Quadro 1 - Quadro de Vagas"); j = t.find("5. DAS VAGAS", i)
print(t[i:j])
k = t.find("3.3. Para o Processo"); print(t[k:k+1500])
b = get("https://ingresso.ifc.edu.br/seletivos/processo-seletivo-2027/subsequentes/cursos/").decode("utf-8", "replace")
for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>\s*Saiba mais', b):
    ctx = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", b[max(0, m.start()-600):m.start()])))[-160:]
    print("LINK", m.group(1), "|", ctx)
