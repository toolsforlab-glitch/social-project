# Sondagem temporária (30/11/2026): Censo SUAS (CRAS) e Novo Caged legíveis por código? Apagada logo a seguir.
import re, io, os, zipfile, ftplib, subprocess, csv, requests
H = {"User-Agent": "Mozilla/5.0 (projeto social, dados abertos)"}
def p(*a): print(*a, flush=True)

p("== MDS: páginas da vigilância socioassistencial")
links = set()
for u in ["https://aplicacoes.mds.gov.br/snas/vigilancia/index2.php", "https://aplicacoes.mds.gov.br/snas/vigilancia/index5.php",
          "https://www.gov.br/mds/pt-br/acesso-a-informacao/dados-abertos"]:
    try:
        r = requests.get(u, headers=H, timeout=60); p(u, r.status_code, len(r.text))
        for h in re.findall(r'href=["\']([^"\']+)', r.text):
            if re.search(r"censo|\.zip|\.csv|\.xlsx|suas", h, re.I): links.add(requests.compat.urljoin(u, h))
    except Exception as e: p(u, "ERRO", e)
for l in sorted(links)[:80]: p("  ", l)

p("== MDS: tentar ficheiros do Censo SUAS por padrão de nome")
cands = [l for l in links if re.search(r"censo.*(2025|2024)", l, re.I) and re.search(r"\.zip|\.rar|\.csv|\.xlsx", l, re.I)]
for ano in (2025, 2024, 2023):
    for nome in (f"Censo%20SUAS%20{ano}.zip", f"Censo_SUAS_{ano}.zip"):
        cands.append(f"https://aplicacoes.mds.gov.br/sagi/dicivip_datain/ckfinder/userfiles/files/{nome}")
feito = False
for u in cands:
    try:
        r = requests.head(u, headers=H, timeout=60, allow_redirects=True)
        p("HEAD", u, r.status_code, r.headers.get("content-type"), r.headers.get("content-length"))
        if r.status_code == 200 and not feito and "html" not in (r.headers.get("content-type") or ""):
            z = requests.get(u, headers=H, timeout=600).content; p("  baixado", len(z))
            if u.lower().endswith(".zip"):
                zf = zipfile.ZipFile(io.BytesIO(z))
                nomes = zf.namelist(); p("  ficheiros:", len(nomes)); [p("   ", n) for n in nomes[:60]]
                for n in nomes:
                    if re.search(r"cras", n, re.I) and re.search(r"geral|dados|ra", n, re.I) and n.lower().endswith((".csv", ".zip")):
                        b = zf.read(n)
                        if n.lower().endswith(".zip"):
                            iz = zipfile.ZipFile(io.BytesIO(b)); n2 = [x for x in iz.namelist() if x.lower().endswith(".csv")][0]; b = iz.read(n2); p("  dentro:", n2)
                        t = b.decode("latin-1", "replace").splitlines()
                        p("  CRAS:", n, "linhas", len(t)); p("  cabeçalho:", t[0][:1500]); p("  ex:", t[1][:800]); break
            feito = True
    except Exception as e: p("  ERRO", u, e)

p("== Novo Caged por FTP")
try:
    f = ftplib.FTP("ftp.mtps.gov.br", timeout=120); f.login(); f.encoding = "latin-1"
    f.cwd("pdet/microdados"); p(f.nlst())
    base = [x for x in f.nlst() if "NOVO" in x.upper()][0]; f.cwd(base); anos = sorted(f.nlst()); p(base, anos)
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
