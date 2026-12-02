import urllib.request, urllib.parse, ssl
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36","X-Requested-With":"XMLHttpRequest","Content-Type":"application/x-www-form-urlencoded; charset=UTF-8"}
def go(u,data=None):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,data=data,headers=H),timeout=30)
        b=r.read().decode("utf-8","replace"); print("OK",u,r.status,len(b),b.count("evento-card"),b[:150].replace("\n"," "),flush=True)
    except Exception as e: print("ERRO",u,type(e).__name__,str(e)[:80],flush=True)
go("https://guia.curitiba.pr.gov.br/evento/listar")
go("https://guia.curitiba.pr.gov.br/Evento/VerMais",urllib.parse.urlencode({"filtro[Pagina]":"1","filtro[VerMais]":"true","filtro[Orientacao]":"0"}).encode())
go("https://guia.curitiba.pr.gov.br/evento/manejo-de-jardins-senar/11371")
go("https://www.uberlandia.mg.gov.br/wp-json/wp/v2/posts?search=cursos&per_page=5&_fields=date,link,title")
go("https://www.uberlandia.mg.gov.br/")
