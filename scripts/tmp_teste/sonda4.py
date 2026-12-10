# Temporário (T8): catálogo de uma escola do FIC e frase de gratuidade no site da Fundação Bradesco.
import urllib.request, re, http.cookiejar, json, html
cj=http.cookiejar.CookieJar(); op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)","X-Requested-With":"XMLHttpRequest"}
B="https://fundacao.bradesco/fic"
def get(u): return op.open(urllib.request.Request(u,headers=UA),timeout=40).read().decode("utf-8","replace")
def post(u,data=b""): return op.open(urllib.request.Request(u,data=data,headers={**UA,"Content-Type":"application/x-www-form-urlencoded; charset=UTF-8"}),timeout=40).read().decode("utf-8","replace")
esc=json.loads(post(B+"/AjaxRequest/ObterListaDeEscolas"))
print("escolas",len(esc))
c=json.loads(post(B+"/AjaxRequest/ObterCatalogoDeCursos?p1="+esc[0]["codigo"]+"&p2="))
print("cursos",len(c)); print(json.dumps(c[:2],ensure_ascii=False,indent=1)[:4000])
def txt(t): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"(?s)<(script|style).*?</\1>"," ",t))))
seen=set()
h=get("https://fundacao.bradesco/")
links=[l for l in re.findall(r'href="(/[^"#]*)"',h) if not re.search(r"\.(css|js|png|svg|jpg|ico)",l)]
for l in ["/como-atuamos/cursos-tecnicos-de-nivel-medio"]+links[:60]:
    if l in seen: continue
    seen.add(l)
    try:
        t=txt(get("https://fundacao.bradesco"+l))
        for m in re.findall(r"[^.]{0,160}(?:gratuit|sem custo)[^.]{0,160}",t,re.I)[:3]:
            if re.search(r"FIC|Forma[çc][ãa]o Inicial|comunidade|cursos livres|qualifica",m,re.I): print("  ",l,"|",m.strip()[:330])
    except Exception as e: pass
print("links lidos",len(seen))
