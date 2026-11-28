import re, subprocess, urllib.request
u = "https://ingresso.ifc.edu.br/wp-content/uploads/2026/11/Edital-87-2026.pdf"
open("/tmp/e.pdf", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())
t = subprocess.run(["pdftotext", "-layout", "/tmp/e.pdf", "-"], capture_output=True, text=True).stdout
t = re.sub(r"[ \t]{2,}", "  ", t); t = re.sub(r"\n\s*\n", "\n", t)
for m in re.finditer(r"(?i)concomitante", t):
    print("@@", t[max(0, m.start()-250):m.start()+350].replace("\n", " / "))
print("=====QUADRO")
i = t.find("ANEXO I"); print(t[i:i+14000])
