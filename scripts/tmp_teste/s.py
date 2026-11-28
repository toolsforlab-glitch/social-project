import re, subprocess, urllib.request
F = "https://firjan.com.br/data/files/"
U = {"MG": F + "E7/E2/2E/FE/131B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002%20-%20N%20045.2026%20FIC%20%20MINAS%20GERAIS.pdf",
     "SP": F + "E7/B0/52/1D/C21B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002%20-%20N%20044.2026%20FIC%20%20SAO%20PAULO.pdf"}
for k, u in U.items():
    open(f"/tmp/{k}.pdf", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())
    t = subprocess.run(["pdftotext", "-layout", f"/tmp/{k}.pdf", "-"], capture_output=True, text=True).stdout
    t = re.sub(r"[ \t]{2,}", "  ", t); t = re.sub(r"\n\s*\n", "\n", t)
    print("=====", k)
    i = t.find("2.1."); print(t[i:i+1300])
    i = t.find("5. VAGAS DESTE EDITAL"); j = t.find("6. INSCRI", i); print(t[i:j])
    i = t.find("6.1."); print(t[i:i+300])
    i = t.find("Quadro III"); print(t[i:i+1500])
    for frase in ["processo de seleção para os cursos gratuitos, ofertados no âmbito do Programa Autonomia e Renda Petrobras",
                  "A seleção dos(as) candidatos(as) será realizada por meio de sorteio eletrônico", "Ser maior de 18 anos",
                  "Ter renda per capita familiar de até meio salário-mínimo",
                  "Os(as) candidatos(as) que não fazem parte do público prioritário entrarão para lista de espera",
                  "uma bolsa-auxílio de R$ 660,00 (seiscentos e sessenta reais) mensais"]:
        print("FRASE", frase[:40], re.sub(r"\s+", " ", frase) in re.sub(r"\s+", " ", t))
    m = re.search(r"divulgada\s+no endereço eletrônico: www.autonomiaerenda.com.br e nos SENAIs participantes, no dia\s+(\S+)", t)
    print("LISTA", m.group(1) if m else None)
