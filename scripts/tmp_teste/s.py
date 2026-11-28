import re, urllib.request, subprocess, os
B = "https://sc.senai.br/sites/default/files/inline-files/"
fs = ["001_55_2026_Edital_de_EAD.pdf", "Edital%20-%20EGR.0686_26.PDF", "Edital%20-%20EGR.0688_26.PDF", "Edital%20-%20EGR.0687_26.PDF", "Edital%20-%20EGR.0705_26.PDF", "Edital%20-%20EGR.0729_26.PDF"]
os.makedirs("../sonda", exist_ok=True)
for f in fs:
    try:
        req = urllib.request.Request(B + f, headers={"User-Agent": "Mozilla/5.0"})
        b = urllib.request.urlopen(req, timeout=60).read()
        open("/tmp/x.pdf", "wb").write(b)
        t = subprocess.run(["pdftotext", "-layout", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout
        print("=" * 30, f, len(b), len(t))
        print(t[:9000] if "55_2026" in f else t[:5000])
    except Exception as e:
        print("=====", f, "erro", e)
