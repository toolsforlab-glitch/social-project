"""Passo temporário (T8, 12/12/2026): códigos de área válidos nos dois cartões do Programa Trajetórias. Apagar a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
NOVO = {"C-f25357e6": "profissao, emprego, digital, linguas", "C-1c01cf9f": "profissao, emprego"}
base = Base()
alt = [(r["_linha"], {"Necessidades": NOVO[r["ID"]]}) for r in base.tabela("Cursos") if r.get("ID") in NOVO]
base.atualizar("Cursos", alt); base.guardar(); print(len(alt), "linhas acertadas")
