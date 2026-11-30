# Sondagem temporária (30/11/2026): onde está hoje o Censo SUAS? Apagada logo a seguir.
import re, requests
from html import unescape
H = {"User-Agent": "Mozilla/5.0 (projeto social, dados abertos)"}
def p(*a): print(*a, flush=True)
def texto(h): return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", h))))
for u in ["http://aplicacoes.mds.gov.br/snas/vigilancia/index2.php",
          "https://www.gov.br/mds/pt-br/search?SearchableText=censo%20suas%20microdados",
          "https://www.gov.br/mds/pt-br/search?SearchableText=censo%20suas%202024",
          "http://aplicacoes.mds.gov.br/sagi/dicivip_datain/ckfinder/userfiles/files/Censo%20SUAS%202024.zip",
          "http://aplicacoes.mds.gov.br/sagi/mops/"]:
    try:
        r = requests.get(u, headers=H, timeout=60, allow_redirects=True)
        p("\n==", u, "->", r.url, r.status_code, r.headers.get("content-type"), len(r.content))
        if "html" in (r.headers.get("content-type") or ""):
            t = texto(r.text); k = t.find("Avisos"); p(t[max(0,k):k+1500] if k >= 0 else t[:1500])
            for h in sorted(set(re.findall(r'href=["\']([^"\']+)', r.text))):
                if re.search(r"censo|vigilancia|suas|\.zip|\.csv", h, re.I): p("   link:", requests.compat.urljoin(r.url, h))
    except Exception as e: p(u, "ERRO", repr(e)[:200])
