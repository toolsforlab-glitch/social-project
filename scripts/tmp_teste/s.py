import re, urllib.request, html
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
        return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except Exception as e:
        return str(e)[:80], u, ""
for u in ["https://www.pe.senac.br/psg", "https://www.go.senac.br/", "https://www.pb.senac.br/", "https://www.rn.senac.br/",
          "https://www.senaigo.com.br/", "https://www.fiepb.com.br/", "https://www.pb.senai.br/", "https://www.pi.senac.br/",
          "https://www.senacpi.com.br/"]:
    s, fin, t = get(u)
    print("=====", u, s, fin, len(t))
    vis = set()
    for h, a in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S):
        a = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", a)).split())
        if re.search(r"gratuid|psg|edital|vagas|bolsa|processo seletivo", h + " " + a, re.I) and h not in vis:
            vis.add(h); print("  ", a[:60], "=>", h[:140])
    for js in re.findall(r'src="([^"]+\.js[^"]*)"', t)[:12]:
        if re.search(r"main|app|chunk|bundle", js): print("   JS:", js[:140])
    for api in sorted(set(re.findall(r'https?://[a-z0-9.-]*(?:api|services?)[a-z0-9.-]*/[^"\'\s<]{0,80}', t)))[:8]:
        print("   API:", api)
