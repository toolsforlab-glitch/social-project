import sys, collections
sys.path.insert(0, ".")
import senar_pr as sp
from comum import baixar
pag = baixar(sp.BUSCA, timeout=120).decode("utf-8", "replace")
nomes = sp.lista_cursos(pag)
print("cursos", len(nomes), list(nomes.items())[:5])
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(6) as ex:
    lidos = [c for c in ex.map(lambda kv: sp.seguro(*kv), list(nomes.items())) if c]
print("lidos", len(lidos), "com turmas", sum(bool(c["turmas"]) for c in lidos), "turmas", sum(len(c["turmas"]) for c in lidos))
print("fora", [c["nome"] for c in lidos if c["turmas"] and sp._FORA.search(c["nome"]+" "+c["publico"]+" "+c["requisitos"])][:15])
print(collections.Counter(c["publico"][:80] for c in lidos).most_common(6))
print("cidades", len({t["cidade"] for c in lidos for t in c["turmas"]}))
for c in [c for c in lidos if c["turmas"]][:3]:
    print({k: (v[:160] if isinstance(v, str) else v[:2]) for k, v in c.items()})
