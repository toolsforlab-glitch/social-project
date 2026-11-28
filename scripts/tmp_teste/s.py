import re, sys, collections
sys.path.insert(0, ".")
import senar_play as sp
from comum import baixar
pdf = baixar(sp.PDF, timeout=90)
urls = list(dict.fromkeys(u.decode() for u in re.findall(rb"/URI\s*\(([^)]+)\)", pdf) if re.match(rb"https://ead\.senar\.org\.br/(cursos|curso-whatsapp)/", u)))
print("urls", len(urls))
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(6) as ex:
    lidos = [r for r in ex.map(lambda u: sp._seguro(sp.ler_curso, u), urls) if r]
por = {}
for c in sorted(lidos, key=lambda c: c["whatsapp"]):
    if c["titulo"]: por.setdefault(sp.normal(c["titulo"]), c)
cs = list(por.values())
print("distintos", len(cs), "abertos", sum(c["gratis"] and c["aberto"] for c in cs), "fora", [c["titulo"] for c in cs if sp.exige_area(c)])
print("sem titulo", sum(not c["titulo"] for c in lidos), "sem descr", sum(not c["descricao"] for c in cs), "sem horas", sum(not c["horas"] for c in cs))
print(collections.Counter(sp.condicao_acesso(c["publico"])[:60] for c in cs).most_common(8))
for c in cs[:4] + [c for c in cs if c["whatsapp"]][:2] + [c for c in cs if not c["aberto"]][:3]:
    print({k: (v[:140] if isinstance(v, str) else v) for k, v in c.items()})
