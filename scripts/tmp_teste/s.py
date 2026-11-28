import re, urllib.request, collections, json
from concurrent.futures import ThreadPoolExecutor
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
def txt(p):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p)))
pdf = urllib.request.urlopen(urllib.request.Request("https://ead.senar.org.br/cursos-pdf", headers=H), timeout=60).read()
uris = list(dict.fromkeys(u.decode() for u in re.findall(rb"/URI\s*\(([^)]+)\)", pdf)))
print("URIS unicas", len(uris), collections.Counter(u.split("/")[3] for u in uris))
def ler(u):
    h = get(u); t = txt(h)
    g = lambda r: (re.search(r, t) or [None, ""])[1] if re.search(r, t) else ""
    return {"u": u, "tit": g(r"^(.*?) - Senar Play"), "turma": g(r"Pr[óo]xima turma (.{0,40}?) Aulas"),
            "grat": "Matricule-se gratuitamente" in t, "cert": g(r"(Com Certificado|Sem Certificado)"),
            "tipo": g(r"Curso (Sem tutoria|Com tutoria)"), "ch": g(r"Carga hor[áa]ria (\d+) horas"),
            "pub": g(r"P[úu]blico a que o curso [ée] destinado (.{0,200}?) Condi[çc][õo]es"),
            "cond": g(r"Condi[çc][õo]es pr[ée]vias para matr[íi]cula (.{0,250}?) Conte[úu]do"),
            "botao": g(r"(Matricule-se gratuitamente|Turmas encerradas|Inscri[çc][õo]es encerradas|Em breve|Matr[íi]culas encerradas)"),
            "len": len(h)}
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(ler, uris))
print(collections.Counter(r["turma"] for r in res).most_common(15))
print(collections.Counter((r["grat"], r["cert"], r["tipo"]) for r in res))
print(collections.Counter(r["pub"] for r in res).most_common(12))
print(collections.Counter(r["cond"] for r in res).most_common(12))
for r in res[40:52] + res[-6:]:
    print(json.dumps(r, ensure_ascii=False))
# página de um curso com turma em data: contexto
x = next((r for r in res if re.match(r"\d", r["turma"])), None)
if x:
    t = txt(get(x["u"])); i = t.find("Próxima turma"); print("\nDATA", x["u"], t[i-600:i+900])
