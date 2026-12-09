# Temporário (T8): lê editais e páginas de PE a partir do GitHub.
import subprocess, urllib.request, re, html
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)"}
def baixa(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
def texto(h):
    h=re.sub(r"(?s)<(script|style|nav|footer|header).*?</\1>"," ",h)
    m=re.search(r"(?s)<article.*?</article>",h) or re.search(r"(?s)<main.*?</main>",h)
    if m: h=m.group(0)
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",h)))
for u in ["https://www.sescpe.org.br/wp-content/uploads/2026/10/Edital-PCG-EJA-e-EDA-assinado-2.pdf"]:
    print("=====",u)
    try:
        open("/tmp/e.pdf","wb").write(baixa(u))
        t=subprocess.run(["pdftotext","-layout","/tmp/e.pdf","-"],capture_output=True,text=True).stdout
        print(t[:40000] if t.strip() else "(sem texto)")
    except Exception as e: print("ERRO",e)
for u in ["https://sescpe.org.br/2026/11/30/sesc-abre-matriculas-para-cursos-de-cultura-em-16-unidades-de-pernambuco/",
          "https://sescpe.org.br/?s=4+mil+bolsas"]:
    print("=====",u)
    try: print(texto(baixa(u).decode("utf-8","replace"))[:6000])
    except Exception as e: print("ERRO",e)
print("===== NTCPE links")
h=baixa("https://www.ntcpe.org.br/").decode("utf-8","replace")
for href,t in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>',h,re.S):
    t=re.sub(r"<[^>]+>|\s+"," ",t).strip()
    if re.search(r"curso|ciclo|capacita|qualifica|inscri|forma",t+href,re.I): print("  ",t[:90],"|",href)
