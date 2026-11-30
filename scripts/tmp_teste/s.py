import io, re, urllib.request, pdfplumber
for u in ["https://pb.senac.br/wp-content/uploads/2026/10/psg2026-089.pdf",
          "https://pb.senac.br/wp-content/uploads/2026/10/psg2026-087.pdf",
          "https://www.go.senac.br/wp-content/uploads/2026/10/9a-Aditivo_Vagas_Edital-PSG-001_2026_20_10_2026-1.pdf",
          "https://www.go.senac.br/wp-content/uploads/2026/01/Edital_001_2026_SEDUC_e_Unidades.pdf"]:
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    except Exception as e:
        print("=====", u, "ERRO", e); continue
    print("=====", u, len(b))
    with pdfplumber.open(io.BytesIO(b)) as pdf:
        print("páginas", len(pdf.pages))
        txt = [p.extract_text() or "" for p in pdf.pages]
        print("\n".join(txt)[:3500])
        n = 0
        for i, p in enumerate(pdf.pages):
            for t in p.extract_tables():
                for row in t:
                    n += 1
                    if n <= 14: print("TAB", i, [" ".join((c or "").split())[:32] for c in row])
        print("linhas de tabela:", n)
        tudo = "\n".join(txt)
        for pal in ["gratuit", "ordem de", "sorteio", "prova", "inscri[çc][õo]es", "per capita"]:
            for m in list(re.finditer(pal, tudo, re.I))[:2]:
                print(f"[{pal}]", " ".join(tudo[max(m.start()-100,0):m.end()+180].split()))
