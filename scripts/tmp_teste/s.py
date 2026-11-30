import io, re, urllib.request, pdfplumber
for u in ["https://www.firjansenai.com.br/sites/default/files/2026-11/OFERTAS%201%20EDITAL%20QP_Gratuidade_REV.0_atual.%2011.11.2026.pdf.pdf",
          "https://www.firjansenai.com.br/sites/default/files/2026-11/Edital%20Programa%20Qualifica%C3%A7%C3%A3o%20Setorial%20SENAI-RJ%202026%20Vers%C3%A3o%209.0.pdf"]:
    b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    print("=====", u, len(b))
    with pdfplumber.open(io.BytesIO(b)) as pdf:
        print("páginas", len(pdf.pages))
        txt = [p.extract_text() or "" for p in pdf.pages]
        print("\n".join(txt[:3])[:6000])
        n = 0
        for i, p in enumerate(pdf.pages):
            for t in p.extract_tables():
                for row in t:
                    n += 1
                    if n <= 30 or n % 50 == 0:
                        print(i, [" ".join((c or "").split())[:40] for c in row])
        print("linhas de tabela:", n)
        tudo = "\n".join(txt)
        for pal in ["gratuit", "sorteio", "ordem de", "inscri", "prova", "renda", "per capita"]:
            for m in list(re.finditer(pal, tudo, re.I))[:3]:
                print(f"[{pal}]", " ".join(tudo[max(m.start()-120,0):m.end()+160].split()))
