import sys, time, collections
sys.path.insert(0, ".")
import senar_mg as m
t0 = time.time(); total, ts = m.ler_agenda(); print("segundos", int(time.time() - t0), "total", total, "lidas", len(ts))
print("ids unicos", len({(t["id"], t["municipio"], t["ini"]) for t in ts}))
print("Educação:", sorted({t["nome"] for t in ts if t["area"] == "Educação"}))
print("Saúde:", sorted({t["nome"] for t in ts if t["area"] == "Saúde"})[:20])
