import sys, collections, datetime
sys.path.insert(0, ".")
import senar_sc as ss
cat = ss.ler_catalogo()
print("catalogo", len(cat), "exclusivos", [(v["titulo"][:35], v["exclusivo"][:50]) for v in cat.values() if v["exclusivo"]][:20])
print("ex", list(cat.values())[0])
ev = []
for r in ss.REGIOES:
    ev += ss.ler_regiao(ss.regiao(r), r)
hoje = datetime.date.today().isoformat()
print("eventos", len(ev), "futuros", sum(e["ini"] > hoje for e in ev), "match catalogo", sum(ss.normal(e["evento"]) in cat for e in ev))
print("sem match (amostra)", list(collections.Counter(e["evento"] for e in ev if ss.normal(e["evento"]) not in cat))[:25])
print("titulos distintos", len(set(e["evento"] for e in ev)), "municipios", len(set(e["municipio"] for e in ev)))
for e in ev[:3]: print(e)
print("datas", min(e["ini"] for e in ev), max(e["ini"] for e in ev))
