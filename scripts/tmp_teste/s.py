import re, urllib.request, subprocess
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read()
for u in ["https://ingresso.ifc.edu.br/wp-content/uploads/2026/11/Edital-87-2026.pdf", "https://ingresso.ifc.edu.br/wp-content/uploads/2026/11/Retificacao-01.pdf"]:
    open("/tmp/x.pdf", "wb").write(get(u))
    t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
    t = re.sub(r"\n\s*\n+", "\n", t)
    print("=====", u, len(t))
    if "Retif" in u: print(t[:3000]); continue
    print(t[:2500])
    for kw in [r"taxa de inscri", r"gratuit", r"concluído o Ensino Médio|conclusão do Ensino Médio", r"QUADRO DE VAGAS|Quadro de vagas|ANEXO I\b", r"sorteio"]:
        for m in list(re.finditer(kw, t, re.I))[:2]:
            print("--- [", kw, "]", t[max(0, m.start()-400):m.start()+700])
    i = t.find("ANEXO I")
    print("ANEXO:", t[i:i+6000] if i > 0 else "")
