# Sondagem temporária (30/11/2026): Censo SUAS (CRAS) e Novo Caged legíveis por código? Apagada logo a seguir.
import re, io, os, zipfile, ftplib, subprocess, csv, requests
H = {"User-Agent": "Mozilla/5.0 (projeto social, dados abertos)"}
def p(*a): print(*a, flush=True)

p("== MDS por outros caminhos")
for u in ["http://aplicacoes.mds.gov.br/snas/vigilancia/index2.php",
          "https://dados.gov.br/dados/organizacoes/visualizar/ministerio-do-desenvolvimento-e-assistencia-social-familia-e-combate-a-fome",
          "https://dados.gov.br/dados/api/publico/conjuntos-dados?nomeConjuntoDados=censo%20suas&pagina=1",
          "https://dados.recife.pe.gov.br/api/3/action/datastore_search?resource_id=779bde79-29bf-44df-ac5c-f88c01e04278&limit=2"]:
    try:
        r = requests.get(u, headers=H, timeout=60); p(u, r.status_code, len(r.text)); p("   ", r.text[:2500].replace("\n", " "))
    except Exception as e: p(u, "ERRO", repr(e)[:200])

p("== Novo Caged por FTP")
try:
    f = ftplib.FTP("ftp.mtps.gov.br", timeout=120); f.login(); f.encoding = "latin-1"
    f.cwd("pdet/microdados"); p(f.nlst())
    base = [x for x in f.nlst() if "NOVO" in x.upper()][0]; f.cwd(base); anos = sorted(x for x in f.nlst() if x.isdigit()); p(base, anos)
    f.cwd(anos[-1]); meses = sorted(f.nlst()); p(anos[-1], meses)
    f.cwd(meses[-1]); arqs = f.nlst(); p(meses[-1], arqs)
    mov = [a for a in arqs if "MOV" in a.upper()][0]
    p("tamanho", mov, f.size(mov))
    with open("/tmp/mov.7z", "wb") as out: f.retrbinary("RETR " + mov, out.write)
    f.quit()
    p(subprocess.run(["7z", "x", "-y", "-o/tmp/mov", "/tmp/mov.7z"], capture_output=True, text=True).stdout[-300:])
    txt = [os.path.join("/tmp/mov", x) for x in os.listdir("/tmp/mov")][0]
    with open(txt, encoding="utf-8", errors="replace") as fh:
        cab = fh.readline().strip().split(";"); p("colunas:", cab)
        n = 0; ex = []
        for linha in fh:
            n += 1
            if n <= 2: ex.append(linha.strip())
        p("linhas:", n); [p("ex:", e) for e in ex]
except Exception as e: p("ERRO caged", repr(e))
