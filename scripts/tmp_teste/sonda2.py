"""Sonda temporária (T8): lê as fontes novas de 9/12 como a rotina lê, sem gravar."""
import datetime, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import noticias_oficiais as n
hoje = datetime.date.today().isoformat()
NOMES = ["Instituto Federal de Brasília", "IFCE) – processos", "IFSertãoPE", "Prefeitura de Mossoró", "SENAI Tocantins", "Prefeitura de Araguaína"]
for f in n.FONTES:
    if not any(x in f["nome"] for x in NOMES):
        continue
    try:
        achadas = n.noticias_da_api(f, hoje) if f.get("api") else n.noticias_da_pagina(f)
    except Exception as e:  # noqa: BLE001
        print(f"=== {f['nome']}: ERRO {type(e).__name__} {e}"); continue
    inc = re.compile(f["incluir"], re.I) if f.get("incluir") else n.INCLUIR
    rel = {l: t for l, t in achadas.items() if inc.search(t) and not n.EXCLUIR.search(t)}
    print(f"=== {f['nome']}: {len(achadas)} links, {len(rel)} passam")
    for l, t in list(rel.items())[:8]:
        print(f"    {t[:110]}  <{l[:90]}>")
    if not rel:
        print("    amostra:", [t[:60] for t in list(achadas.values())[:4]])
