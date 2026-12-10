# Temporário (T8, 10/12): texto de duas notícias novas e frase de gratuidade no edital da FADEX.
import urllib.request, re, html, subprocess
UA={"User-Agent":"Mozilla/5.0 (EstudarDeGraca sonda)"}
def baixa(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
def texto(h):
    h=re.sub(r"(?s)<(script|style|nav|footer|header|aside).*?</\1>"," ",h)
    m=re.search(r"(?s)<article.*?</article>",h) or re.search(r'(?s)<div class="[^"]*(?:entry-content|post-content|td-post-content)[^"]*".*?</div>\s*</div>',h)
    if m: h=m.group(0)
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",h)))
for u in ["https://www.pmvc.ba.gov.br/inscricoes-para-curso-de-panificacao-avancada-vao-ate-a-sexta-feira-11/",
          "https://camaragibe.pe.gov.br/curso-de-extensao-de-cilios-oferece-qualificacao-profissional-e-oportunidades-de-geracao-de-renda-em-camaragibe/"]:
    print("=====",u)
    try:
        h=baixa(u).decode("utf-8","replace")
        d=re.findall(r'"datePublished":"([^"]+)"',h)[:1] or re.findall(r'<time[^>]*datetime="([^"]+)"',h)[:1]
        print("data:",d); print(texto(h)[:5000])
    except Exception as e: print("ERRO",e)
u="https://www.fadex.org.br/api/arquivos/publico/editais/antigos/88f8ead18afd21344d8247b62bbb7c074c670dbd98906db487874c068f4d0b5c.pdf"
print("===== FADEX")
open("/tmp/f.pdf","wb").write(baixa(u))
t=subprocess.run(["pdftotext","/tmp/f.pdf","-"],capture_output=True,text=True).stdout
t=re.sub(r"\s+"," ",t)
for m in re.finditer(r"[^.;]{0,250}(?:gratuit|sem custo|sem ônus|sem qualquer custo|custo)[^.;]{0,250}",t,re.I): print(" *",m.group(0).strip())
