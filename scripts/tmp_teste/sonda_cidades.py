import sys, datetime
sys.path.insert(0, "scripts")
import noticias_oficiais as n
hoje = datetime.date.today().isoformat()
P = ["https://www.cuiaba.mt.gov.br/noticias", "https://olinda.pe.gov.br/noticias", "https://jundiai.sp.gov.br/?s=curso",
     "https://jundiai.sp.gov.br/?s=cursos+gratuitos", "https://www.carapicuiba.sp.gov.br/portal/noticias",
     "https://portal.barueri.sp.gov.br/", "https://www.ribeiraodasneves.mg.gov.br/src/pages/noticias.html",
     "https://www.blumenau.sc.gov.br/eficiente/sites/blumenau/secao/noticias", "https://www.juazeirodonorte.ce.gov.br/informa.php",
     "https://www.caucaia.ce.gov.br/informa.php", "https://www.cuiaba.mt.gov.br/noticias?page=2"]
for p in P:
    try:
        a = n.noticias_da_pagina({"pagina": p})
    except Exception as e:
        print("ERRO", p, type(e).__name__, str(e)[:100]); continue
    rel = {l: t for l, t in a.items() if n.INCLUIR.search(t) and not n.EXCLUIR.search(t)}
    print("PAG", p, len(a), "links,", len(rel), "relevantes")
    for l, t in list(a.items())[:4]: print("     ex:", t[:80], "|", l[:100])
    for l, t in rel.items(): print("     REL:", t[:90], "|", l[:100])
for api in ["https://prefeituradebelfordroxo.rj.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title"]:
    f = {"api": api, "pesquisas": ["cursos", "qualificação", "inscrições", "capacitação"]}
    import json, urllib.parse
    from comum import baixar
    for q in f["pesquisas"]:
        js = json.loads(baixar(api.format(q=urllib.parse.quote(q)), timeout=40).decode("utf-8-sig", "replace"))
        print("API", q, len(js))
        for x in js[:20]:
            t = n.limpar_titulo(x["title"]["rendered"])
            print("     ", x["date"][:10], ("REL " if n.INCLUIR.search(t) and not n.EXCLUIR.search(t) else "    "), t[:90])
