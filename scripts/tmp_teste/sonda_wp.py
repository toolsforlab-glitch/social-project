import json, urllib.request, ssl, sys
DOM = """guarulhos.sp.gov.br saobernardo.sp.gov.br santoandre.sp.gov.br maua.sp.gov.br diadema.sp.gov.br carapicuiba.sp.gov.br
itaquaquecetuba.sp.gov.br barueri.sp.gov.br suzano.sp.gov.br cotia.sp.gov.br mogidascruzes.sp.gov.br campinas.sp.gov.br
sorocaba.sp.gov.br noticias.sorocaba.sp.gov.br ribeiraopreto.sp.gov.br sjc.sp.gov.br jundiai.sp.gov.br santos.sp.gov.br praiagrande.sp.gov.br
saovicente.sp.gov.br guaruja.sp.gov.br limeira.sp.gov.br sumare.sp.gov.br piracicaba.sp.gov.br franca.sp.gov.br taubate.sp.gov.br
bauru.sp.gov.br riopreto.sp.gov.br saocaetanodosul.sp.gov.br embudasartes.sp.gov.br taboaodaserra.sp.gov.br
belfordroxo.rj.gov.br meriti.rj.gov.br duquedecaxias.rj.gov.br saogoncalo.rj.gov.br campos.rj.gov.br petropolis.rj.gov.br prefeitura.rio
rj.gov.br queimados.rj.gov.br mage.rj.gov.br itaborai.rj.gov.br volta-redonda.rj.gov.br voltaredonda.rj.gov.br macae.rj.gov.br
prefeitura.pbh.gov.br contagem.mg.gov.br portal.contagem.mg.gov.br uberlandia.mg.gov.br pjf.mg.gov.br betim.mg.gov.br montesclaros.mg.gov.br
portal.montesclaros.mg.gov.br ribeiraodasneves.mg.gov.br uberaba.mg.gov.br governadorvaladares.mg.gov.br ipatinga.mg.gov.br santaluzia.mg.gov.br
curitiba.pr.gov.br prefeitura.poa.br caxias.rs.gov.br pelotas.com.br pelotas.rs.gov.br pmf.sc.gov.br blumenau.sc.gov.br londrina.pr.gov.br
maringa.pr.gov.br pontagrossa.pr.gov.br cascavel.pr.gov.br sjp.pr.gov.br pmfi.pr.gov.br estado.rs.gov.br aen.pr.gov.br estado.sc.gov.br
santamaria.rs.gov.br gravatai.rs.gov.br viamao.rs.gov.br novohamburgo.rs.gov.br saoleopoldo.rs.gov.br colombo.pr.gov.br saojose.sc.gov.br
chapeco.sc.gov.br itajai.sc.gov.br palhoca.sc.gov.br criciuma.sc.gov.br""".split()
TIPOS = ["posts", "noticias", "noticia"]
ctx = ssl.create_default_context()
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20, context=ctx)
    return json.loads(r.read().decode("utf-8-sig", "replace"))
for d in DOM:
    achou = ""
    for host in ([d] if d.count(".") > 3 or d.startswith(("prefeitura.", "portal.", "noticias.")) else ["www." + d, d]):
        for t in TIPOS:
            for fmt in ("https://{h}/wp-json/wp/v2/{t}?search=cursos&per_page=5&_fields=date,link,title",
                        "https://{h}/?rest_route=/wp/v2/{t}&search=cursos&per_page=5&_fields=date,link,title"):
                u = fmt.format(h=host, t=t)
                try:
                    j = get(u)
                    if isinstance(j, list) and j and "link" in j[0]:
                        achou = f"OK {u} | {len(j)} | {j[0]['date'][:10]} | {j[0]['title'].get('rendered','')[:60]}"
                        break
                except Exception as e:
                    pass
            if achou: break
        if achou: break
    print(achou or f"-- {d}", flush=True)
