import re, sys, html, subprocess, tempfile
sys.path.insert(0, ".")
from comum import baixar
def t(u): return baixar(u, timeout=60).decode("utf-8", "replace")
def texto(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
def pdf(u):
    b = baixar(u, timeout=60)
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(b); f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
itens = []
for p in range(1, 8):
    u = "https://am.senac.br/programa-senac-de-gratuidade/consulta-de-vaga/" + (f"page/{p}/" if p > 1 else "") + "?ordem_ano=desc&situacao=aberto"
    try: s = t(u)
    except Exception as e: print("pag", p, e); break
    novos = re.findall(r'href="(https://am\.senac\.br/consulta-de-vaga/n-[^"]+)"', s)
    if not novos: break
    itens += novos
itens = list(dict.fromkeys(itens)); print("ITENS ABERTOS", len(itens)); [print(" ", i) for i in itens]
print("=" * 80, "PSG")
s = texto(t("https://am.senac.br/programa-senac-de-gratuidade/"))
for m in re.finditer(r"[^.]{0,200}(gratuit|baixa renda|sal[áa]rio)[^.]{0,200}\.", s, re.I): print("  *", m.group(0)[:400])
for slug in ["n-402", "n-401", "n-399", "n-395", "n-390", "n-386", "n-394"]:
    u = next((i for i in itens if f"/{slug}-" in i), None)
    if not u: continue
    print("=" * 80, u)
    try:
        p = re.search(r'href="([^"]+\.pdf)"', t(u)).group(1)
        x = pdf(html.unescape(p))
        i = x.find("ANEXO II")
        print(x[:x.find("ATENÇÃO")][:2500]); print("-----"); print(x[i:i+5000])
    except Exception as e: print("ERRO", e)
