# Temporário (T8): lê editais e páginas de PE a partir do GitHub.
import subprocess, urllib.request, re
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)"}
def baixa(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
for u in ["https://www.sescpe.org.br/wp-content/uploads/2026/10/Edital-PCG-EJA-e-EDA-assinado-2.pdf"]:
    print("=====",u)
    try:
        open("/tmp/e.pdf","wb").write(baixa(u))
        t=subprocess.run(["pdftotext","-layout","/tmp/e.pdf","-"],capture_output=True,text=True).stdout
        print(t[:30000] if t.strip() else "(sem texto)")
    except Exception as e: print("ERRO",e)
for u in ["https://www.ntcpe.org.br/","https://ntcpe.org.br/feed/","https://www.sescpe.org.br/feed/","https://www.sescpe.org.br/?s=EJA&orderby=date&feed=rss2"]:
    print("=====",u)
    try:
        h=baixa(u).decode("utf-8","replace")
        tit=re.findall(r"<title>(.*?)</title>",h,re.S)
        print(len(h), [x.strip()[:100] for x in tit[:15]])
        for m in re.findall(r'href="([^"]+)"[^>]*>([^<]{8,90})<',h)[:60]:
            if re.search(r"curso|inscri|vaga|qualifica|edital",m[1],re.I): print("  ",m[1].strip(),"|",m[0])
    except Exception as e: print("ERRO",e)
