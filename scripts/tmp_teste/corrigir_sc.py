"""Temporário: tira o «: » do início dos títulos do SENAI SC criados em 28/11/2026."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from base import Base
b = Base()
P = "https://sc.senai.br/sites/default/files/"
cur = [(r["_linha"], {"Título": r["Título"].lstrip(": ").strip()}) for r in b.tabela("Cursos") if (r.get("Link") or "").startswith(P) and r.get("Título", "").startswith(":")]
tur = [(r["_linha"], {"Título na fonte": r["Título na fonte"].lstrip(": ").strip()}) for r in b.tabela("Turmas") if (r.get("Link da turma") or "").startswith(P) and r.get("Título na fonte", "").startswith(":")]
b.atualizar("Cursos", cur); b.atualizar("Turmas", tur); b.guardar()
print("corrigidos", len(cur), "cursos e", len(tur), "turmas")
