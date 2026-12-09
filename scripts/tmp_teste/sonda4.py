# Temporário (T8): sonda de fontes de PE, BA e MA a partir do GitHub.
import urllib.request, re, html, json
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)"}
def baixa(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read().decode("utf-8","replace")
URLS = [
 "https://cursos.ntcpe.org.br/", "https://cursos.ntcpe.org.br/wp-json/wp/v2/posts?per_page=5",
 "https://www.sesipe.org.br/", "https://www.pe.sesi.org.br/", "https://sesipe.org.br/feed/",
 "https://www.fieb.org.br/sesi/", "https://www.sesiba.org.br/", "https://www.fiema.org.br/sesi/",
 "https://www.lauroflorestas.ba.gov.br/", "https://www.laurodefreitas.ba.gov.br/feed/", "https://www.laurodefreitas.ba.gov.br/",
 "https://www.itabuna.ba.gov.br/feed/", "https://www.itabuna.ba.gov.br/",
 "https://garanhuns.pe.gov.br/feed/", "https://www.garanhuns.pe.gov.br/",
 "https://timon.ma.gov.br/feed/", "https://www.timon.ma.gov.br/",
 "https://ijcpm.org.br/", "https://www.ijcpm.org.br/feed/",
 "https://escoladeeletricistas.neoenergia.com/", 
 "https://fundacao.bradesco/", "https://www.fb.org.br/",
 "https://www.vitoriadaconquista.ba.gov.br/feed/", "https://www.pmvc.ba.gov.br/feed/",
 "https://www.caxias.ma.gov.br/feed/", "https://estudenoifma.ifma.edu.br/", "https://portal.ifma.edu.br/feed/",
 "https://www.paulista.pe.gov.br/", "https://cabo.pe.gov.br/feed/", "https://www.cabo.pe.gov.br/feed/",
 "https://www.camaragibe.pe.gov.br/feed/", "https://www.camacari.ba.gov.br/feed/",
 "https://www.sjr.ma.gov.br/feed/", "https://saojosederibamar.ma.gov.br/feed/",
]
for u in URLS:
    try:
        h=baixa(u)
        tit=[re.sub(r"\s+"," ",html.unescape(x)).strip()[:90] for x in re.findall(r"<title[^>]*>(.*?)</title>",h,re.S)][:8]
        print("OK ",u,len(h),tit)
        for href,t in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>',h,re.S):
            t=re.sub(r"<[^>]+>|\s+"," ",html.unescape(t)).strip()
            if re.search(r"curso|inscri|vagas|qualifica|edital|matr[ií]cula",t,re.I) and len(t)>8: print("     ",t[:100],"|",href[:120])
    except Exception as e: print("ERR",u,type(e).__name__,str(e)[:80])
