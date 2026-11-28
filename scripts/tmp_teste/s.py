import subprocess, urllib.request
b = urllib.request.urlopen(urllib.request.Request("https://ead.senar.org.br/cursos-pdf", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
open("/tmp/c.pdf", "wb").write(b)
t = subprocess.run(["pdftotext", "-layout", "/tmp/c.pdf", "-"], capture_output=True, text=True).stdout
print(len(t)); print(t[:9000])
