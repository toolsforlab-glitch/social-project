import re, sys, subprocess, tempfile, html
sys.path.insert(0, ".")
from comum import baixar
import senai_pe as s
pag = baixar(s.LISTA, timeout=60).decode("utf-8", "replace")
eds = s.editais_recentes(pag, "2026-11-29")
alvo = ["Desenvolvimento de aplica", "Mecânico de motocicleta", "Logística para almox", "Decoração de bolos", "300 vagas", "Excel básico", "Direção defensiva", "Assistente de controle"]
feitos = set()
for txt, url in eds:
    a = next((x for x in alvo if x in txt and x not in feitos), None)
    if not a: continue
    feitos.add(a)
    t = s.texto_pdf(baixar(url, timeout=60)); plano = re.sub(r"\s+", " ", t)
    print("=" * 90); print(txt, url)
    for m in list(re.finditer(r".{0,120}inscri[çc][õo]es.{0,160}", plano, re.I))[:5]: print("  INS:", m.group(0))
    for m in list(re.finditer(r".{0,60}crit[ée]rio.{0,140}", plano, re.I))[:2]: print("  CRIT:", m.group(0))
    i = t.find("NOME")
    print("  TAB:", t[i:i+900] if i >= 0 else t[1200:2200])
