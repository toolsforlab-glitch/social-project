import re, urllib.request, subprocess
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read()
for u in ["https://www.ifsc.edu.br/documents/d/campus-sao-carlos/edital-proeja_op_comp_sca_2027-1-pdf",
          "https://www.ifsc.edu.br/documents/d/campus-cacador/edital_proeja_desc_cacador_-2027-1-docx_assinado"]:
    open("/tmp/x.pdf", "wb").write(get(u))
    t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
    t = re.sub(r"\n\s*\n+", "\n", t)
    print("=====", u, len(t)); print(t[:9000])
