import subprocess, urllib.request, os
U = ["https://senaies.com.br/wp-content/uploads/2025/12/Comunicado-de-Vagas-Gratuidade-Regimental-FIC-2026.1-SENAI.pdf",
     "https://senaies.com.br/wp-content/uploads/2026/10/ADITAMENTO-0052026.pdf",
     "https://senaies.com.br/editais/"]
for i, u in enumerate(U):
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        b = urllib.request.urlopen(req, timeout=60).read()
        print("=====", u, len(b))
        if u.endswith(".pdf"):
            open(f"/tmp/{i}.pdf", "wb").write(b)
            t = subprocess.run(["pdftotext", "-layout", f"/tmp/{i}.pdf", "-"], capture_output=True, text=True).stdout
            linhas = t.splitlines()
            print("linhas:", len(linhas))
            print("\n".join(linhas[:170]))
            print("..... FIM:")
            print("\n".join(linhas[-40:]))
        else:
            print(b[:300])
    except Exception as e:
        print("=====", u, "ERRO", e)
