import io, urllib.request, pdfplumber, re
u = "https://senaies.com.br/wp-content/uploads/2025/12/Comunicado-de-Vagas-Gratuidade-Regimental-FIC-2026.1-SENAI.pdf"
b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
with pdfplumber.open(io.BytesIO(b)) as pdf:
    for i in range(2, 10):
        print(f"--- página {i}")
        print(pdf.pages[i].extract_text())
u = "https://senaies.com.br/wp-content/uploads/2026/09/Aditamento-004_2026-Qualificacao-Profissional-SENAI_2026.2.pdf"
b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
with pdfplumber.open(io.BytesIO(b)) as pdf:
    t = "\n".join(p.extract_text() or "" for p in pdf.pages)
    print("--- aditamento 004 texto fora das tabelas (início e fim)")
    print(t[:1500]); print("..."); print(t[-1500:])
