import re, subprocess, urllib.request
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
B = "https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/assistencia-social-e-direitos-humanos/"
for u in [B + "pmqer-novembro.pdf", B + "2026/cursos2026-pmqer_8.pdf"]:
    try:
        open("/tmp/p.pdf", "wb").write(get(u))
        t = subprocess.run(["pdftotext", "-layout", "/tmp/p.pdf", "-"], capture_output=True, text=True).stdout
        t = re.sub(r"[ \t]{2,}", "  ", t); t = re.sub(r"\n\s*\n", "\n", t)
        print("=====", u, len(t)); print(t[:9000])
    except Exception as e:
        print("=====", u, "ERRO", e)
js = get("https://vixcursos.vitoria.es.gov.br/js/home.js").decode("utf-8", "replace")
print("===== home.js", len(js))
for m in re.finditer(r"(url\s*:|\$\.(get|post|ajax|getJSON)\(|axios\.|fetch\()", js):
    print("@@", js[max(0, m.start()-120):m.start()+300].replace("\n", " "))
print(sorted(set(re.findall(r"['\"](/[A-Za-z0-9_\-/]+)['\"]", js)))[:80])
