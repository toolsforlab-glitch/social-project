import subprocess, urllib.request, os
U = {
 "ifsul169": "https://www.faifsul.org/manager/uploads/editaisfiles/edital-faifsul-n-169-2026-a-r-767.pdf",
 "rs043": "https://firjan.com.br/data/files/78/56/3B/ED/821B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20%20Extraordinario%2002%20-%20N%20043.2026%20FIC%20%20RIO%20GRANDE%20DO%20SUL.pdf",
 "pr042": "https://firjan.com.br/data/files/7E/61/3E/99/511B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002-%20N%20042.2026%20FIC%20%20PARANA.pdf",
}
for k, u in U.items():
    try:
        d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        open(f"/tmp/{k}.pdf", "wb").write(d)
        t = subprocess.run(["pdftotext", "-layout", f"/tmp/{k}.pdf", "-"], capture_output=True, text=True).stdout
        print("=====", k, len(d), len(t)); print(t[:30000])
    except Exception as e:
        print("=====", k, "ERRO", e)
