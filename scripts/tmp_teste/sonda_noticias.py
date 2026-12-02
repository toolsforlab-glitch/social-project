import sys, re
sys.path.insert(0, "scripts")
import noticias_oficiais as n
URLS = ["https://prefeitura.poa.br/smtq", "https://prefeitura.poa.br/noticias", "https://www.estado.rs.gov.br/noticias", "https://www.estado.rs.gov.br/inicial",
"https://fgtas.rs.gov.br/noticias", "https://www.pelotas.com.br/noticias", "https://portal.contagem.mg.gov.br/portal/noticias", "https://www.maua.sp.gov.br/noticias",
"https://meriti.rj.gov.br/", "https://meriti.rj.gov.br/noticias/", "https://prefeitura.pbh.gov.br/noticias", "https://www.betim.mg.gov.br/noticias", "https://portal.montesclaros.mg.gov.br/noticias",
"https://www.ribeiraodasneves.mg.gov.br/noticias", "https://www.londrina.pr.gov.br/noticias", "https://www.maringa.pr.gov.br/noticias", "https://www.aen.pr.gov.br/Noticias",
"https://www.sc.gov.br/noticias", "https://estado.sc.gov.br/noticias/", "https://www.blumenau.sc.gov.br/noticias/", "https://www.caxias.rs.gov.br/noticias/", "https://www.canoas.rs.gov.br/noticias/",
"https://www.guarulhos.sp.gov.br/noticias", "https://www.saobernardo.sp.gov.br/web/sdect/noticias", "https://www.diadema.sp.gov.br/", "https://www.itaquaquecetuba.sp.gov.br/noticias",
"https://www.barueri.sp.gov.br/noticias", "https://www.suzano.sp.gov.br/noticias", "https://www.mogidascruzes.sp.gov.br/noticias", "https://www.duquedecaxias.rj.gov.br/noticias",
"https://www.saogoncalo.rj.gov.br/noticias", "https://prefeitura.rio/noticias", "https://www.uberaba.mg.gov.br/noticias", "https://www.campinas.sp.gov.br/noticias",
"https://www.sorocaba.sp.gov.br/noticias", "https://www.santos.sp.gov.br/noticias", "https://www.praiagrande.sp.gov.br/noticias", "https://www.sjc.sp.gov.br/noticias/"]
for u in URLS:
    try:
        a = n.noticias_da_pagina({"pagina": u})
        rel = {l: t for l, t in a.items() if n.INCLUIR.search(t) and not n.EXCLUIR.search(t)}
        print(f"OK {u} | {len(a)} links | {len(rel)} sobre cursos | " + " ; ".join(list(rel.values())[:3])[:200], flush=True)
    except Exception as e:
        print(f"ERRO {u} | {type(e).__name__} {str(e)[:80]}", flush=True)
