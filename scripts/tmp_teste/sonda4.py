import sys, json, urllib.parse
sys.path.insert(0, "scripts")
import noticias_oficiais as n
WP = ["https://www.joaopessoa.pb.gov.br", "https://campinagrande.pb.gov.br", "https://www.feiradesantana.ba.gov.br", "https://viver.jaboatao.pe.gov.br",
"https://jaboatao.pe.gov.br", "https://www.olinda.pe.gov.br", "https://caruaru.pe.gov.br", "https://petrolina.pe.gov.br", "https://www.paulista.pe.gov.br",
"https://www.camacari.ba.gov.br", "https://www.pmvc.ba.gov.br", "https://www.caucaia.ce.gov.br", "https://www.juazeirodonorte.ce.gov.br",
"https://www.aracaju.se.gov.br", "https://www2.recife.pe.gov.br", "https://www.natal.rn.gov.br", "https://www.parnamirim.rn.gov.br",
"https://www.mossoro.rn.gov.br", "https://www.cabo.pe.gov.br", "https://www.lauroDeFreitas.ba.gov.br", "https://www.ipojuca.pe.gov.br",
"https://www.teresina.pi.gov.br", "https://www.saoluis.ma.gov.br", "https://www.maceio.al.gov.br", "https://www.salvador.ba.gov.br"]
for b in WP:
    u = b + "/wp-json/wp/v2/posts?search=" + urllib.parse.quote("cursos") + "&per_page=10&_fields=date,link,title"
    try:
        d = json.loads(n.baixar(u, timeout=25).decode("utf-8-sig", "replace"))
        print(f"WPOK {b} | {len(d)} | " + " ; ".join(f"{p['date'][:10]} {n.limpar_titulo(p['title']['rendered'])[:60]}" for p in d[:3]), flush=True)
    except Exception as e:
        print(f"WPERRO {b} | {type(e).__name__} {str(e)[:60]}", flush=True)
PAG = ["https://www.joaopessoa.pb.gov.br/noticias/", "https://campinagrande.pb.gov.br/noticias/", "https://www.feiradesantana.ba.gov.br/noticias",
"https://caruaru.pe.gov.br/noticias/", "https://petrolina.pe.gov.br/noticias/", "https://www.olinda.pe.gov.br/noticias/", "https://www.camacari.ba.gov.br/noticias/",
"https://www.pmvc.ba.gov.br/noticias/", "https://www.caucaia.ce.gov.br/noticias", "https://www.juazeirodonorte.ce.gov.br/noticias", "https://www.aracaju.se.gov.br/noticias",
"https://www2.recife.pe.gov.br/noticias", "https://jaboatao.pe.gov.br/noticias/"]
for u in PAG:
    try:
        a = n.noticias_da_pagina({"pagina": u})
        rel = {l: t for l, t in a.items() if n.INCLUIR.search(t) and not n.EXCLUIR.search(t)}
        print(f"PGOK {u} | {len(a)} links | {len(rel)} cursos | " + " ; ".join(list(rel.values())[:3])[:200], flush=True)
    except Exception as e:
        print(f"PGERRO {u} | {type(e).__name__} {str(e)[:60]}", flush=True)
