import sys, json, collections
sys.path.insert(0, "scripts")
from comum import baixar
d = json.loads(baixar("https://gorecife.recife.pe.gov.br/api/cursos?page=1", timeout=40).decode())
print("KEYS", list(d.keys()), "count", d.get("count"), "next", d.get("next"))
r = d.get("results") or []
print("MOD", collections.Counter(str(t.get("modality")) for t in r))
for t in r[:14]:
    print("C", {k: (str(v)[:60]) for k, v in t.items() if k in ("name","title","modality","registration_deadline","start_date","end_date","vacancies","school","status","is_active","type")})
print("CAMPOS", sorted(r[0].keys()) if r else None)
