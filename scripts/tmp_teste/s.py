import re, urllib.request, subprocess, io
from pypdf import PdfReader
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read()
b = get("https://sc.senai.br/sites/default/files/inline-files/001_55_2026_Edital_de_EAD.pdf")
r = PdfReader(io.BytesIO(b))
for i, p in enumerate(r.pages):
    for a in (p.get("/Annots") or []):
        a = a.get_object(); act = a.get("/A")
        if act: print("p", i, act.get_object().get("/URI"))
b = get("https://sc.senai.br/sites/default/files/Edital%20-%20EGR.0688_26.PDF")
open("/tmp/x.pdf", "wb").write(b)
t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
i = t.find("4. Da inscri"); print(re.sub(r"\n\s*\n+", "\n", t[i:]))
r = PdfReader(io.BytesIO(b))
for i, p in enumerate(r.pages):
    for a in (p.get("/Annots") or []):
        a = a.get_object(); act = a.get("/A")
        if act: print("p", i, act.get_object().get("/URI"))
