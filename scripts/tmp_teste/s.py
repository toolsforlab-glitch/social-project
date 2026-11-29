import re, urllib.request
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, f"ERRO {type(e).__name__}: {e}"
s, b = get("https://www.sistemafaep.org.br/cursos-busca/")
ets = sorted(set(re.findall(r"ETNumero=(\d+)", b)), key=int)
t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", b))
print("BUSCA", s, len(b), "ETs", len(ets), ets[:20], "frase gratis:", "todos de forma gratuita e certificada" in t)
s, d = get("https://www.sistemafaep.org.br/cursos-busca/cursos-detalhes/?ETNumero=400")
print("DETALHE", s, len(d), "Borrazópolis" in d, "Próximos locais" in d)
i = d.find("Próximos locais"); print(re.sub(r"\s+", " ", d[i:i+3000]))
print("APIS", sorted(set(re.findall(r"https://sisp\.senarpr\.org\.br/[^\"' ]+", d)))[:20])
