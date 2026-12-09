"""Passo temporário (T13/T8, 9/12/2026): cria os 14 cursos do Sesc EAD EJA 2027 (um por estado) e esconde a linha
genérica criada pelas notícias oficiais. Apagar logo a seguir."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base

base = Base()
novos = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sesc_ead_eja.json"), encoding="utf-8"))
cursos = base.tabela("Cursos")
existentes = {r.get("ID") for r in cursos}
novos = [r for r in novos if r["ID"] not in existentes]
base.acrescentar("Cursos", novos)
print(f"{len(novos)} cursos do Sesc EAD EJA criados.")
alt = [(r["_linha"], {"Estado": "Oculto", "Notas": (r.get("Notas") or "") + " 2026-12-09: substituído pelos 14 cursos do Sesc EAD EJA 2027, um por estado (criados à mão pelo Claude)."})
       for r in cursos if r.get("ID") == "C-a20e081c"]
base.atualizar("Cursos", alt)
print(f"{len(alt)} linha genérica escondida.")
base.guardar()
