import urllib.request, subprocess, glob, os
for n, u in [("a", "https://pb.senac.br/wp-content/uploads/2026/10/psg2026-089.pdf"),
             ("b", "https://pb.senac.br/wp-content/uploads/2026/10/psg2026-087.pdf")]:
    b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    open(f"/tmp/{n}.pdf", "wb").write(b)
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-f", "3", "-l", "4", f"/tmp/{n}.pdf", f"/tmp/{n}"])
    for img in sorted(glob.glob(f"/tmp/{n}-*.png")):
        for psm in ("6",):
            r = subprocess.run(["tesseract", img, "-", "-l", "por", "--psm", psm], capture_output=True, text=True)
            print(f"===== {u} {os.path.basename(img)} psm {psm}"); print(r.stdout[:4000])
