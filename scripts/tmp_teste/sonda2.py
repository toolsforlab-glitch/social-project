import sys, json, urllib.parse
sys.path.insert(0, "scripts")
import noticias_oficiais as n
WP = ["https://www.fundosocial.sp.gov.br", "https://www.canoas.rs.gov.br", "https://caxias.rs.gov.br", "https://www.osasco.sp.gov.br",
"https://carapicuiba.sp.gov.br", "https://www.itapevi.sp.gov.br", "https://www.embudasartes.sp.gov.br", "https://www.saovicente.sp.gov.br",
"https://www.guaruja.sp.gov.br", "https://www.praiagrande.sp.gov.br", "https://www.belfordroxo.rj.gov.br", "https://www.novaiguacu.rj.gov.br",
"https://www.niteroi.rj.gov.br", "https://www.petropolis.rj.gov.br", "https://www.ribeiraodasneves.mg.gov.br", "https://www.betim.mg.gov.br",
"https://www.juizdefora.mg.gov.br", "https://www.pjf.mg.gov.br", "https://www.suzano.sp.gov.br", "https://www.barueri.sp.gov.br",
"https://www.itaquaquecetuba.sp.gov.br", "https://www.santos.sp.gov.br", "https://www.jundiai.sp.gov.br", "https://jundiai.sp.gov.br",
"https://www.limeira.sp.gov.br", "https://www.sumare.sp.gov.br", "https://www.hortolandia.sp.gov.br", "https://www.blumenau.sc.gov.br",
"https://www.joinville.sc.gov.br", "https://www.cascavel.pr.gov.br", "https://www.foz.pr.gov.br", "https://www.sjp.pr.gov.br",
"https://www.pontagrossa.pr.gov.br", "https://www.ferrazdevasconcelos.sp.gov.br", "https://www.taboaodaserra.sp.gov.br", "https://www.franciscomorato.sp.gov.br",
"https://www.estado.rs.gov.br", "https://www.rj.gov.br", "https://www.mg.gov.br", "https://www.sp.gov.br"]
for b in WP:
    u = b + "/wp-json/wp/v2/posts?search=" + urllib.parse.quote("cursos gratuitos") + "&per_page=10&_fields=date,link,title"
    try:
        d = json.loads(n.baixar(u, timeout=25).decode("utf-8-sig", "replace"))
        print(f"WPOK {b} | {len(d)} | " + " ; ".join(f"{p['date'][:10]} {n.limpar_titulo(p['title']['rendered'])[:70]}" for p in d[:3]), flush=True)
    except Exception as e:
        print(f"WPERRO {b} | {type(e).__name__} {str(e)[:60]}", flush=True)
PAG = ["https://www.fundosocial.sp.gov.br/noticias/", "https://www.fundosocial.sp.gov.br/", "https://www.osasco.sp.gov.br/noticias",
"https://carapicuiba.sp.gov.br/noticias", "https://www.saovicente.sp.gov.br/noticias", "https://www.guaruja.sp.gov.br/noticias/",
"https://www.belfordroxo.rj.gov.br/noticias", "https://www.pjf.mg.gov.br/noticias/", "https://caxias.rs.gov.br/noticias", "https://jundiai.sp.gov.br/noticias/"]
for u in PAG:
    try:
        a = n.noticias_da_pagina({"pagina": u})
        rel = {l: t for l, t in a.items() if n.INCLUIR.search(t) and not n.EXCLUIR.search(t)}
        print(f"PGOK {u} | {len(a)} links | {len(rel)} cursos | " + " ; ".join(list(rel.values())[:3])[:220], flush=True)
    except Exception as e:
        print(f"PGERRO {u} | {type(e).__name__} {str(e)[:60]}", flush=True)
