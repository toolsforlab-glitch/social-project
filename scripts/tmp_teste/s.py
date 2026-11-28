import re, urllib.request, subprocess
req = urllib.request.Request("https://www.ifsc.edu.br/documents/d/campus-cacador/edital_proeja_desc_cacador_-2027-1-docx_assinado", headers={"User-Agent": "Mozilla/5.0"})
open("/tmp/x.pdf", "wb").write(urllib.request.urlopen(req, timeout=60).read())
t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
t = re.sub(r"\n\s*\n+", "\n", t)
i = t.find("5.4"); print(t[i:i+7000])
