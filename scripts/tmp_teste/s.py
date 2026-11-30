import io, urllib.request, pdfplumber, re
U = ["https://senaies.com.br/wp-content/uploads/2026/10/ADITAMENTO-0052026.pdf",
     "https://senaies.com.br/wp-content/uploads/2025/12/Comunicado-de-Vagas-Gratuidade-Regimental-FIC-2026.1-SENAI.pdf",
     "https://senaies.com.br/wp-content/uploads/2026/09/Aditamento-004_2026-Qualificacao-Profissional-SENAI_2026.2.pdf"]
for u in U:
    b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    print("=====", u)
    with pdfplumber.open(io.BytesIO(b)) as pdf:
        print("páginas", len(pdf.pages))
        n = 0
        for i, p in enumerate(pdf.pages):
            for t in p.extract_tables():
                for row in t:
                    n += 1
                    if n <= 45 or n % 40 == 0:
                        print(i, [re.sub(r"\s+", " ", c or "")[:45] for c in row])
        print("linhas de tabela:", n)
        # texto das primeiras páginas do anexo: procurar cabeçalhos de unidade e pré-requisitos
        txt = "\n".join((p.extract_text() or "") for p in pdf.pages)
        for m in re.finditer(r"(?i)(pr[ée]-?requisito[^\n]{0,150})", txt):
            print("PRE:", m.group(1)); break
        for m in re.finditer(r"(?i)(inscri[çc][õo]es[^\n]{0,160})", txt):
            print("INSC:", m.group(1))
