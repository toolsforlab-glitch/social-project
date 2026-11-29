import re, sys, html, subprocess, tempfile
sys.path.insert(0, ".")
from comum import baixar_final, baixar

def pagina(u):
    b, fim = baixar_final(u, timeout=40)
    return b.decode("utf-8", "replace"), fim

def links(t, filtro=r"."):
    out = []
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S | re.I):
        txt = re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip(); h = html.unescape(m.group(1))
        if re.search(filtro, h + " " + txt, re.I): out.append(f"{txt[:80]} -> {h}")
    return list(dict.fromkeys(out))

def texto(t):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()

def pdf(u, n=3500):
    b = baixar(u, timeout=60)
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(b); f.flush()
        r = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True)
    return r.stdout[:n]

def bloco(nome, fn):
    print("=" * 100); print(nome)
    try: fn()
    except Exception as e: print("ERRO", type(e).__name__, str(e)[:200])

def senac_am():
    t, _ = pagina("https://am.senac.br/programa-senac-de-gratuidade/consulta-de-vaga/?ordem_ano=desc&situacao=aberto")
    ls = links(t, r"consulta-de-vaga/n-|page/")
    print(len(ls)); [print("  ", l) for l in ls[:60]]
    item = re.search(r'href="(https://am\.senac\.br/consulta-de-vaga/n-[^"]+)"', t).group(1)
    ti, _ = pagina(item); print("ITEM", item); print(texto(ti)[:2500]); [print("  ", l) for l in links(ti, r"\.pdf")[:10]]
    p = re.search(r'href="([^"]+\.pdf)"', ti)
    if p: print("PDF", p.group(1)); print(pdf(html.unescape(p.group(1)), 6000))

def senai_es():
    t, _ = pagina("https://senaies.com.br/editais/"); [print("  ", l) for l in links(t, r"\.pdf|edital|gratu|comunicado")[:60]]

def senai_ma():
    t, _ = pagina("https://www.fiema.org.br/editais/11/Processos+Seletivos+-+Alunos"); print(texto(t)[:1500]); [print("  ", l) for l in links(t, r"\.pdf|edital|seletiv|gratu")[:60]]

def senai_pe():
    for u in ["https://www.pe.senai.br/wp-content/uploads/2026/11/EDITAL_-_QUA_-_SANTO_AMARO_-_AUXILIAR_DE_LINHA_DE_PROD._-_PR_20261123130333507156.pdf",
              "https://www.pe.senai.br/wp-content/uploads/2026/11/EDITAL_-_TEC_-_AUTOMA__O_INDUSTRIAL_e_MECATR_NICA_-_NOVEM_202611121611533893362.pdf"]:
        print("PDF", u); print(pdf(u, 7000))

def firjan():
    t, _ = pagina("https://www.firjan.com.br/senai/"); [print("  ", l) for l in links(t, r"curso|gratu|qualifica|t[ée]cnico")[:60]]

def fieam():
    t, _ = pagina("https://fieam.org.br/senai/"); [print("  ", l) for l in links(t, r"edital|processo|seletiv|gratu|curso|vaga")[:60]]

for n, f in [("SENAC AM", senac_am), ("SENAI ES", senai_es), ("SENAI MA", senai_ma), ("SENAI PE", senai_pe), ("FIRJAN", firjan), ("FIEAM", fieam)]:
    bloco(n, f)
