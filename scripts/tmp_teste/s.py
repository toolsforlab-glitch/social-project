# Sondagem temporária (30/11/2026): nomes da CBO com acentos. Apagada logo a seguir.
import ftplib, io, re, requests, openpyxl
def p(*a): print(*a, flush=True)
f = ftplib.FTP("ftp.mtps.gov.br", timeout=120); f.login(); f.encoding = "latin-1"
for pasta in ("pdet/microdados/RAIS", "pdet/microdados/NOVO CAGED", "pdet/microdados/CAGED"):
    try:
        f.cwd("/" + pasta); nomes = f.nlst(); p(pasta, [n for n in nomes if not re.fullmatch(r"\d{4}", n)])
        for n in nomes:
            if n.lower().endswith(".xlsx") or n.lower().endswith(".xls"):
                b = io.BytesIO(); f.retrbinary("RETR " + n, b.write)
                try:
                    wb = openpyxl.load_workbook(b, read_only=True)
                    for s in wb.sheetnames:
                        if "cbo" in s.lower() or "ocupa" in s.lower():
                            rows = [r for _, r in zip(range(40), wb[s].iter_rows(values_only=True))]
                            p("  ", n, s, [r for r in rows if r and r[1] and re.search(r"Vendedor|Produ|Escrit", str(r[1]))][:4])
                except Exception as e: p("  ", n, "erro xlsx", e)
    except Exception as e: p(pasta, "ERRO", e)
for u in ["http://www.mtecbo.gov.br/cbosite/pages/downloads.jsf", "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/cbo/servicos/downloads"]:
    try:
        r = requests.get(u, timeout=60, headers={"User-Agent": "Mozilla/5.0"}); p(u, r.status_code, len(r.text))
        for h in sorted(set(re.findall(r'href=["\']([^"\']+)', r.text))):
            if re.search(r"\.zip|\.csv|\.xls|download", h, re.I): p("   ", requests.compat.urljoin(u, h))
    except Exception as e: p(u, "ERRO", repr(e)[:150])
