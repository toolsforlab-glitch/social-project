"""Temporário (tarefa 9, 18/12/2026): grava na aba Cursos as linhas preparadas em JSON (lista de listas na ordem das colunas). Apagar depois de usar."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from base import Base

linhas = json.load(open(os.path.join(os.path.dirname(__file__), sys.argv[1]), encoding="utf-8"))
b = Base()
tab = b.tabela("Cursos")
cab = [k for k in tab[0].keys() if k != "_linha"]
assert len(cab) == 57, len(cab)
links = {r.get("Link", "") for r in tab}
ids = {r.get("ID", "") for r in tab}
novos = []
for l in linhas:
    d = dict(zip(cab, l))
    if d["Link"] in links or d["ID"] in ids:
        print("JÁ EXISTE", d["ID"], d["Título"]); continue
    novos.append(d); print("OK", d["ID"], d["Duração"], d["Título"])
print("total", len(novos))
if "--gravar" in sys.argv and novos:
    b.acrescentar("Cursos", novos); print("GRAVADO", len(novos))
