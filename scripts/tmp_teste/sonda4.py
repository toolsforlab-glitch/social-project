# Temporário (T8): o site do FIC da Fundação Bradesco abre a partir do GitHub?
import urllib.request, re, html, http.cookiejar
cj=http.cookiejar.CookieJar(); op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)"}
def baixa(u): return op.open(urllib.request.Request(u,headers=UA),timeout=40).read().decode("utf-8","replace")
h=baixa("https://fundacao.bradesco/fic/LocalCurso")
esc=re.findall(r'href="(/fic/AreasInteresse\?[^"]+)".*?<p class="nome-escola">(.*?)</p>',h,re.S)
print("escolas:",len(esc))
cod=esc[0][0].split("?")[1] if esc else ""
for path in [f"/fic/CatalogoCursos?{cod}", "/fic/Home/Duvidas", "/fic/Duvidas", "/fic/Regulamento", "/fic/FAQ", "/fic"]:
    try:
        t=baixa("https://fundacao.bradesco"+path)
        txt=re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"(?s)<(script|style).*?</\1>"," ",t))))
        print("==",path,len(t),"| cursos:",len(re.findall(r"Carga horária",txt)),"| gratuit:",[m for m in re.findall(r".{0,120}gratuit.{0,120}",txt,re.I)][:3])
        for href,tt in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>',t,re.S):
            tt=re.sub(r"<[^>]+>|\s+"," ",tt).strip()
            if re.search(r"d[úu]vid|regulament|perguntas|faq|edital|termo",tt+href,re.I): print("   link:",tt[:60],"|",href[:100])
    except Exception as e: print("ERR",path,e)
