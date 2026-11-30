import re, urllib.request, html, json
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return str(e)[:80], ""
def texto(t):
    t = re.sub(r"(?s)<(script|style|header|footer|nav)[^>]*>.*?</\1>", " ", t)
    return [" ".join(l.split()) for l in html.unescape(re.sub(r"<[^>]+>", "\n", t)).splitlines() if l.strip()]
def links(t, pat=r"gratuid|psg|edital|vagas|curso|inscri|turma|pdf"):
    out = []
    for h, a in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S):
        a = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", a)).split())
        if re.search(pat, h + " " + a, re.I): out.append(f"{a[:60]} => {h[:150]}")
    return list(dict.fromkeys(out))
for u in ["https://www.go.senac.br/programa-senac-de-gratuidade", "https://pb.senac.br/programa-senac-de-gratuidade/",
          "https://psg.pi.senac.br/", "https://www.fiepb.com.br/senai/oportunidades"]:
    s, t = get(u); print("=====", u, s, len(t))
    L = texto(t); i = next((k for k, l in enumerate(L) if re.search("gratuid|vagas|PSG", l, re.I)), 0)
    print("\n".join(L[i:i+45]))
    for l in links(t)[:40]: print("  L:", l)
for u in ["https://www.pe.senac.br/psg/assets/js/appPSG.js", "https://www.rn.senac.br/main-4CJS6CFR.js"]:
    s, t = get(u); print("=====", u, s, len(t))
    for m in sorted(set(re.findall(r'["\'`]((?:https?://[^"\'`\s]+)?/?api/[^"\'`\s]{2,90})["\'`]', t)))[:60]: print("  API:", m)
    for m in sorted(set(re.findall(r'https?://[a-z0-9.-]+\.(?:senac|fecomercio)[a-z0-9.-]*[^"\'`\s]{0,60}', t)))[:30]: print("  URL:", m)
