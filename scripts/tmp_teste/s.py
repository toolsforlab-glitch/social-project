import re, urllib.request, html
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
        return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except Exception as e:
        return str(e)[:90], u, ""
for u in ["https://www.ifpb.edu.br/processosseletivos", "https://www.ifpb.edu.br/processosseletivos/cursos-fic",
          "https://www.ifpe.edu.br/campus/recife/cursos/fic", "https://processoseletivo.ifpe.edu.br/",
          "https://www.ifg.edu.br/processoseletivo", "https://selecao.ifg.edu.br/", "https://www.ifpi.edu.br/processos-seletivos",
          "https://www.ifgoiano.edu.br/home/index.php/processos-seletivos.html", "https://www2.ifal.edu.br/processoseletivo",
          "https://www.ifs.edu.br/processos-seletivos", "https://portal.ifto.edu.br/ifto/processos-seletivos"]:
    s, f, t = get(u)
    fic = len(re.findall(r"(?i)\bFIC\b|forma[çc][ãa]o inicial", t))
    print("=====", u, s, f[:80], len(t), "FIC:", fic)
    vis = []
    for h, a in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S):
        a = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", a)).split())
        if re.search(r"\bFIC\b|forma[çc][ãa]o inicial|qualifica[çc][ãa]o|extens[ãa]o|mulheres mil", a, re.I) and h not in vis:
            vis.append(h); print("  ", a[:70], "=>", h[:130])
        if len(vis) > 12: break
