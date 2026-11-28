"""Temporário (28/11/2026): ler o curso Acredita no Primeiro Passo e a lista de municípios do edital FADEX 29/2026."""
import re, subprocess, sys, tempfile, urllib.request, html
sys.path.insert(0, ".")
from base import Base, carregar_config
base = Base(); carregar_config(base)
for n, r in enumerate(base.tabela("Cursos"), start=2):
    if r.get("ID") == "C-1fba6d23":
        print("LINHA", n)
        for k in ("Título", "Cidade", "Link", "Descrição", "Requisitos", "Notas", "Evidência", "Campos comprovados", "Inscrições até", "Página do curso"):
            print(k, "=>", r.get(k))
u = "https://www.fadex.org.br/editais/29-2026-edital-de-selecao-de-participantes-para-o-programa-acredita-no-primeiro-passo-qualifica-piaui"
b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b))))
print("PAGINA", t[:3000])
pdfs = sorted(set(re.findall(r'href="([^"]+\.pdf[^"]*)"', b)))
print("PDFS", pdfs)
for p in pdfs[:6]:
    p = p if p.startswith("http") else "https://www.fadex.org.br" + p
    try:
        d = urllib.request.urlopen(urllib.request.Request(p, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(d); f.flush()
            x = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
        x = re.sub(r"[ \t]{2,}", "  ", x)
        print("=====", p, len(x))
        for m in re.finditer(r"(?i)munic[íi]pio", x):
            print("...", x[max(0, m.start()-300):m.start()+1500].replace("\n", " / "))
            break
        i = x.lower().find("anexo")
        print("ANEXOS", x[i:i+6000] if i >= 0 else "")
    except Exception as e:
        print("ERRO", p, e)
