import sys, re, json, html, collections
sys.path.insert(0, ".")
import senar_mg as m
from base import citacao_valida, texto_de_html
from comum import baixar
print("gratis:", citacao_valida(m.FRASE_GRATIS, texto_de_html(baixar(m.PAGINA_SENAR, timeout=90))))
import time; t0=time.time(); total, ts = m.ler_agenda(); print("segundos", int(time.time()-t0))
print("total", total, "lidas", len(ts))
fora = collections.Counter(); dentro = []
for t in ts:
    mo = m._AREA_FORA.search(t["area"]) or m._FORA.search(t["nome"] + " " + t["nome_cbo"])
    if mo: fora[(mo.group(0), t["nome"][:60])] += 1
    elif t["nome"]: dentro.append(t)
print("fora:", sum(fora.values())); [print("  ", k, v) for k, v in fora.most_common(25)]
cur = collections.Counter(t["nome_cbo"] for t in dentro)
print("dentro", len(dentro), "cursos", len(cur), "municipios", len({t["municipio"] for t in dentro}))
print("areas", collections.Counter(t["area"] for t in dentro).most_common())
print("datas", min(t["ini"] for t in dentro), max(t["ini"] for t in dentro))
print("sem tel", sum(1 for t in dentro if not t["telefone"]), "com email", sum(1 for t in dentro if t["email"]))
for t in dentro[:5]: print(t)
for nome in list(cur)[:4]:
    h = baixar(m.link_curso(nome), timeout=60).decode("utf-8", "replace")
    x = re.search(r'id="results"[^>]*data-results="([^"]*)"', h)
    print("q", nome[:50], json.loads(html.unescape(x.group(1)))["total"] if x else None)
