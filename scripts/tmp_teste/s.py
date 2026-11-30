import io, re, urllib.request, pdfplumber
def ler(u):
    b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    return pdfplumber.open(io.BytesIO(b))
pdf = ler("https://www.firjansenai.com.br/sites/default/files/2026-11/OFERTAS%201%20EDITAL%20QP_Gratuidade_REV.0_atual.%2011.11.2026.pdf.pdf")
for i in (2, 3, 4):
    print(f"--- QP página {i}"); print(pdf.pages[i].extract_text())
print("--- QP últimas páginas de texto")
for i in range(len(pdf.pages) - 6, len(pdf.pages)):
    t = pdf.pages[i].extract_text() or ""
    if "UNIDADE SENAI" not in t: print(f"[p{i}]", t[:1800])
pdf = ler("https://www.firjansenai.com.br/sites/default/files/2026-11/Edital%20Programa%20Qualifica%C3%A7%C3%A3o%20Setorial%20SENAI-RJ%202026%20Vers%C3%A3o%209.0.pdf")
for i in range(3, 13):
    print(f"--- SETORIAL página {i}"); print((pdf.pages[i].extract_text() or "")[:3500])
for i in range(12, 20):
    for t in pdf.pages[i].extract_tables()[:1]:
        for row in t[:4]: print("TAB", i, [" ".join((c or "").split())[:35] for c in row])
