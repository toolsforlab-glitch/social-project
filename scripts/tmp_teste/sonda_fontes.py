"""Sonda temporária (T8, 9/12/2026, 3.ª volta): lê as fontes novas do Sesc e de Feira de Santana como a rotina lê,
sem gravar nada, e mostra os títulos que passariam no filtro. Também testa a página nacional do Sesc EAD (EJA)."""
import datetime, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import noticias_oficiais as n
from comum import baixar

hoje = datetime.date.today().isoformat()
for f in n.FONTES:
    if not (f["nome"].startswith("Sesc ") or "Feira de Santana" in f["nome"]):
        continue
    try:
        if f.get("buscas"):
            achadas, _ = n.noticias_das_buscas(f, hoje)
        else:
            achadas = n.noticias_da_api(f, hoje) if f.get("api") else n.noticias_da_pagina(f)
    except Exception as e:  # noqa: BLE001
        print(f"=== {f['nome']}: ERRO {type(e).__name__} {e}"); continue
    inc = re.compile(f["incluir"], re.I) if f.get("incluir") else n.INCLUIR
    rel = {l: t for l, t in achadas.items() if inc.search(t) and not n.EXCLUIR.search(t)}
    print(f"=== {f['nome']}: {len(achadas)} links, {len(rel)} passam no filtro")
    for l, t in list(rel.items())[:8]:
        print(f"    {t[:110]}  <{l[:90]}>")
    if "Feira" in f["nome"]:
        print("    amostra:", list(achadas.values())[:3])
for u in ["https://www.sesc.com.br/atuacoes/educacao/educacao-a-distancia/", "https://www.sesc.com.br/"]:
    try:
        t = n.texto_de(baixar(u, timeout=30))
        print(f"=== {u}: {len(t)} letras; EJA {len(re.findall(r'EJA', t))}x; inscri {len(re.findall(r'inscri', t, re.I))}x")
        for m in re.findall(r"[^<>]{0,80}(?:inscri[çc][õo]es|2027)[^<>]{0,80}", t, re.I)[:6]:
            print("    ", " ".join(m.split())[:170])
    except Exception as e:  # noqa: BLE001
        print(f"=== {u}: ERRO {type(e).__name__} {e}")
