import re, urllib.request, html, ssl
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
        return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except Exception as e:
        return str(e)[:90], u, ""
s, f, t = get("https://www.go.senac.br/programa-senac-de-gratuidade")
for h, a in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
    a = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", a)).split())
    if re.search(r"consult", a, re.I): print("GO consultar:", a, "=>", h)
for m in re.findall(r'(?i)<form[^>]*action="([^"]*)"', t): print("GO form:", m)
s, f, t = get("https://www.pe.senac.br/psg/assets/js/appPSG.js"); print("===== PE appPSG.js\n", t[:2200])
s, f, t = get("https://www.pe.senac.br/psg/"); print("===== PE psg html (scripts)"); print("\n".join(re.findall(r'<script[^>]*src="([^"]+)"', t)))
s, f, t = get("https://psg.rn.senac.br/"); print("===== RN psg", s, len(t)); print("\n".join(re.findall(r'<script[^>]*src="([^"]+)"', t)))
js = [x for x in re.findall(r'<script[^>]*src="([^"]+)"', t) if "main" in x]
if js:
    s2, f2, j = get("https://psg.rn.senac.br/" + js[0].lstrip("/"))
    for m in sorted(set(re.findall(r'["\'`](https?://[^"\'`\s]*api[^"\'`\s]{0,100})["\'`]', j)))[:30]: print("  RN API:", m)
    for m in sorted(set(re.findall(r'["\'`](/?api/[^"\'`\s]{2,90})["\'`]', j)))[:40]: print("  RN rota:", m)
