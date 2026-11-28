import re, subprocess, urllib.request, urllib.parse, json
def get(u, data=None):
    req = urllib.request.Request(u, data=data, headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"})
    return urllib.request.urlopen(req, timeout=60).read()
B = "https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/assistencia-social-e-direitos-humanos/"
open("/tmp/p.pdf", "wb").write(get(B + "pmqer-novembro.pdf"))
t = subprocess.run(["pdftotext", "-layout", "/tmp/p.pdf", "-"], capture_output=True, text=True).stdout
for m in re.finditer(r"(?i)per[íi]odo:?\s*\S+ a \S+|Período de \S+ a \S+|at[ée] \d\d/\d\d/\d{2,4}", t):
    print("PER", m.group(0))
i = t.find("torno CNC"); print(re.sub(r"[ \t]{2,}", "  ", t[i:i+4000]))
V = "https://vixcursos.vitoria.es.gov.br/"
home = get(V).decode("utf-8", "replace")
m = re.search(r"baseUrl\s*[:=]\s*['\"]([^'\"]+)", home); print("BASEURL", m.group(1) if m else None)
for path in ["categorias.json", "modalidades.json", "locais.json"]:
    try: print("=====", path, get(V + path)[:1500].decode("utf-8", "replace"))
    except Exception as e: print("=====", path, "ERRO", e)
for extra in ["", "&somenteVagas=0"]:
    try:
        args = urllib.parse.urlencode({"start": 0, "length": 50})
        body = urllib.parse.urlencode({"modalidade": "", "formulario": "idade=&categoria=&modalidade=&local=", "local": ""}).encode()
        r = get(V + "search.json?" + args + extra, body)
        print("===== search", extra, len(r)); print(r[:4000].decode("utf-8", "replace"))
    except Exception as e: print("===== search ERRO", e)
