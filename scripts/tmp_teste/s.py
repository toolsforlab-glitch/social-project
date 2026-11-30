import re, urllib.request, html, io, subprocess
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60)
    return r.read()
t = get("https://www.fiepb.com.br/senai/oportunidade/473").decode("utf-8", "replace")
t2 = re.sub(r"(?s)<(script|style|header|footer|nav)[^>]*>.*?</\1>", " ", t)
L = [" ".join(l.split()) for l in html.unescape(re.sub(r"<[^>]+>", "\n", t2)).splitlines() if l.strip()]
i = next((k for k, l in enumerate(L) if "Inscri" in l), 0); print("\n".join(L[max(0,i-15):i+25]))
for h in re.findall(r'href="([^"]+\.pdf)"', t)[:5]: print("PDF:", h)
# teste de OCR num PDF do Senac PB
b = get("https://pb.senac.br/wp-content/uploads/2026/10/psg2026-089.pdf"); open("/tmp/pb.pdf", "wb").write(b)
subprocess.run(["sudo", "apt-get", "install", "-y", "-q", "tesseract-ocr", "tesseract-ocr-por", "poppler-utils"], capture_output=True)
subprocess.run(["pdftoppm", "-r", "200", "-png", "-f", "1", "-l", "2", "/tmp/pb.pdf", "/tmp/pb"], check=False)
import glob
for img in sorted(glob.glob("/tmp/pb*.png")):
    r = subprocess.run(["tesseract", img, "-", "-l", "por", "--psm", "6"], capture_output=True, text=True)
    print("===== OCR", img); print(r.stdout[:3000])
