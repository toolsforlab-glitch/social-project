# Sondagem temporária (30/11/2026): baixar a «Estrutura CBO (CSV)» oficial. Apagada logo a seguir.
import io, re, requests, zipfile
def p(*a): print(*a, flush=True)
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0"
r = s.get("http://www.mtecbo.gov.br/cbosite/pages/downloads.jsf", timeout=60)
form = re.search(r'(?s)<form id="formDownload".*?</form>', r.text).group(0)
acao = re.search(r'action="([^"]+)"', form).group(1)
campos = dict(re.findall(r'<input type="hidden" name="([^"]+)"[^>]*value="([^"]*)"', form))
vs = re.search(r'name="javax.faces.ViewState"[^>]*value="([^"]+)"', r.text)
if vs: campos["javax.faces.ViewState"] = vs.group(1)
campos["formDownload:link5"] = "formDownload:link5"
p("campos:", list(campos))
r2 = s.post(requests.compat.urljoin(r.url, acao), data=campos, timeout=120)
p(r2.status_code, r2.headers.get("content-type"), r2.headers.get("content-disposition"), len(r2.content))
if r2.content[:2] == b"PK":
    z = zipfile.ZipFile(io.BytesIO(r2.content)); p(z.namelist())
    for n in z.namelist():
        if "ocupa" in n.lower():
            t = z.read(n).decode("latin-1"); linhas = t.splitlines(); p(n, len(linhas), linhas[:3])
            p([l for l in linhas if re.search(r"Vendedor de com|Alimentador de linha|Faxineiro", l, re.I)][:6])
else:
    p(re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", r2.text))[:800])
