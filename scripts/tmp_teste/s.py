import io, re, urllib.request, sys
sys.path.insert(0, ".")
import firjan_senai as F
u = "https://www.firjansenai.com.br/sites/default/files/2026-11/OFERTAS%201%20EDITAL%20QP_Gratuidade_REV.0_atual.%2011.11.2026.pdf.pdf"
texto, linhas = F.ler_pdf(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())
ok = 0
for row in linhas:
    cel = [c for c in row if c]
    i = next((k for k in range(len(cel) - 1) if F.SO_DATA.match(cel[k]) and F.SO_DATA.match(cel[k + 1])), None)
    if i is None: continue
    if i < 7 or not re.fullmatch(r"\d{1,4}", cel[i - 5]):
        print("FORA", i, len(row), [c[:25] for c in row])
    else: ok += 1
print("ok", ok)
for t in F.turmas_das_tabelas(linhas):
    if "Vicente" in t["unidade"]: print(t["unidade"], "|", t["endereco"], "|", F.auditar(dict(t, prazo="x"))); break
