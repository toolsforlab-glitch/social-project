# Sondagem temporária (30/11/2026): nomes da CBO com acentos (2). Apagada logo a seguir.
import ftplib, io, re, requests, openpyxl, zipfile
from html import unescape
def p(*a): print(*a, flush=True)
f = ftplib.FTP("ftp.mtps.gov.br", timeout=120); f.login(); f.encoding = "latin-1"
f.cwd("/pdet/microdados/RAIS/Layouts"); nomes = f.nlst(); p(nomes)
for n in nomes:
    if n.lower().endswith(".xlsx"):
        b = io.BytesIO(); f.retrbinary("RETR " + n, b.write)
        wb = openpyxl.load_workbook(b, read_only=True)
        for s in wb.sheetnames:
            rows = list(wb[s].iter_rows(values_only=True))
            ach = [r for r in rows if r and any(re.search(r"Vendedor de Com|Alimentador de Linha", str(x or "")) for x in r)]
            if ach: p("  ", n, s, len(rows), ach[:3])
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0"
r = s.get("http://www.mtecbo.gov.br/cbosite/pages/downloads.jsf", timeout=60)
t = r.text
p(re.sub(r"\s+", " ", unescape(re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ", t)))[:2500])
for m in re.finditer(r"(?s)<form.*?</form>", t): p("FORM:", re.sub(r"\s+", " ", m.group(0))[:3000])
