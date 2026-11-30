import io, re, urllib.request, pdfplumber, collections
u = "https://www.firjansenai.com.br/sites/default/files/2026-11/OFERTAS%201%20EDITAL%20QP_Gratuidade_REV.0_atual.%2011.11.2026.pdf.pdf"
b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
D = re.compile(r"^\d{2}/\d{2}/\d{4}$")
rows, tamanhos = [], collections.Counter()
with pdfplumber.open(io.BytesIO(b)) as pdf:
    for p in pdf.pages:
        for t in p.extract_tables():
            for r in t:
                c = [" ".join((x or "").split()) for x in r]
                tamanhos[len(c)] += 1
                if len(c) >= 12 and D.match(c[9] or "") :
                    rows.append(c)
print("tamanhos", tamanhos.most_common(8), "turmas", len(rows))
un = collections.OrderedDict()
for c in rows: un.setdefault(c[0], c[1])
for k, v in un.items(): print("UN", k, "|", v)
print(collections.Counter(c[5] for c in rows))
print(collections.Counter(c[6] for c in rows))
print([c[3] for c in rows[:5]])
print("início min/max", min(c[9][6:]+c[9][3:5]+c[9][:2] for c in rows), max(c[9][6:]+c[9][3:5]+c[9][:2] for c in rows))
print(len({(c[0], c[2]) for c in rows}), "pares unidade-curso;", len({c[2] for c in rows}), "cursos")
