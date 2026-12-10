# Temporário (T8): como o FIC da Fundação Bradesco carrega escolas e cursos.
import urllib.request, re, http.cookiejar, json
cj=http.cookiejar.CookieJar(); op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)","X-Requested-With":"XMLHttpRequest"}
B="https://fundacao.bradesco/fic"
def get(u): return op.open(urllib.request.Request(u,headers=UA),timeout=40).read().decode("utf-8","replace")
def post(u,data=b""): return op.open(urllib.request.Request(u,data=data,headers={**UA,"Content-Type":"application/x-www-form-urlencoded; charset=UTF-8"}),timeout=40).read().decode("utf-8","replace")
for js in ["/js/LocalCurso/Index.js","/js/AreasInteresse/Index.js","/js/CatalogoCursos/Index.js","/js/scripts.js"]:
    try:
        t=get(B+js); print("=====",js,len(t)); print(t[:3500])
    except Exception as e: print("ERR",js,e)
get(B+"/LocalCurso")
try:
    r=post(B+"/AjaxRequest/ObterListaDeEscolas"); print("===== escolas", len(r)); print(r[:3000])
except Exception as e: print("ERR escolas",e)
