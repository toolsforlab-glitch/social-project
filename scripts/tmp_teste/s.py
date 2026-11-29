import re, urllib.request, json
H = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, f"ERRO {type(e).__name__}: {e}"
s, b = get("https://faespsenar.com.br/wp-content/themes/faesp/functions/sicp/filter-courses.php?course_name=&city=&ocupational_area=&action_line=&technical_area=&limit=1000&offset=0")
print("FILTER", s, len(b), b[:600])
try:
    d = json.loads(b); lista = d.get("data") if isinstance(d, dict) else d
    print("n", len(lista), "chaves", list(lista[0])[:20]); print(lista[0])
except Exception as e:
    print("json falhou", e)
s, h = get("https://faespsenar.com.br/single-curso/?id=1931")
print("\nSINGLE", s, len(h), "S.R. SAO CARLOS" in h)
i = h.find("Próximas Turmas"); 
tab = re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S)
print("trs", len(tab))
for t in tab[:4]: print(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", t))[:400])
s, c = get("https://faespsenar.com.br/cursos/")
t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))
print("\nCURSOS", s, "oferecidos gratuitamente pelo Sistema FAESP/SENAR-AR-SP" in t)
