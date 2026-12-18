"""Temporário (tarefa 13, 18/12/2026): grava na aba Cursos os registos preparados em JSON (dicionários pelo nome da coluna). Apagar depois de usar."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from base import Base

regs = json.load(open(os.path.join(os.path.dirname(__file__), sys.argv[1]), encoding="utf-8"))
b = Base()
tab = b.tabela("Cursos")
cab = b.cabecalho("Cursos")
falta = [k for r in regs for k in r if k not in cab]
assert not falta, set(falta)
links = {r.get("Link", "") for r in tab}
novos = [r for r in regs if r["Link"] not in links]
for r in regs:
    print("OK" if r in novos else "JÁ EXISTE", r["ID"], r["Título"])
print("total", len(novos))
if "--gravar" in sys.argv and novos:
    b.acrescentar("Cursos", novos); print("GRAVADO", len(novos))
