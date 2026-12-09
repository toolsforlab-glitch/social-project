"""Passo temporário (T13/T8, 9/12/2026): cria os 4 cursos do Sesc PE (Edital PCG nº 03/2026: EJA e Educação Ampliada,
ano letivo 2027). Apagar logo a seguir."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base

base = Base()
novos = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sesc_pe.json"), encoding="utf-8"))
cursos = base.tabela("Cursos")
existentes = {r.get("ID") for r in cursos}
titulos = {(r.get("Título") or "").strip() for r in cursos}
novos = [r for r in novos if r["ID"] not in existentes and r["Título"] not in titulos]
base.acrescentar("Cursos", novos)
print(f"{len(novos)} cursos do Sesc PE criados.")
base.guardar()
