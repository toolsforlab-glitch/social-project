import re, urllib.request, html
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return str(e)[:90], ""
def texto(t):
    t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", t)
    return [" ".join(l.split()) for l in html.unescape(re.sub(r"<[^>]+>", "\n", t)).splitlines() if l.strip()]
s, t = get("https://www.pe.senac.br/psg/partials/vagas.html"); print("===== PE vagas.html", s, len(t)); print("\n".join(texto(t))[:1500])
for h in re.findall(r'href="([^"]+)"', t)[:30]: print("  L:", h)
s, t = get("https://psg.rn.senac.br/"); print("===== RN", s); print("\n".join(texto(t))[:2500])
for h, a in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
    a = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", a)).split()); print("  L:", a[:60], "=>", h[:140])
s, j = get("https://psg.rn.senac.br/App_Themes/js/psg-landing.js?v=20261104-a5"); print("===== RN js", s, len(j))
for m in sorted(set(re.findall(r'["\'`]([^"\'`\s]*(?:api|ashx|aspx|json|svc)[^"\'`\s]{0,100})["\'`]', j)))[:40]: print("  RN:", m)
