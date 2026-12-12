"""Passo temporário (T8, 12/12/2026): os 6 cursos técnicos do Ceprocamp tinham na Cidade
«Campinas (Centro, Cidade Satélite Íris e Jardim Santa Clara/Campo Grande)»; a vírgula fazia o site contar 2 cidades
(«em 2 cidades») e repetir o local por baixo de cada curso. A Cidade passa a «Campinas»; os locais estão na descrição.
Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
base = Base()
alt = [(r["_linha"], {"Cidade": "Campinas"}) for r in base.tabela("Cursos")
       if r.get("Título", "").endswith("– Ceprocamp (Prefeitura de Campinas), 1.º semestre de 2027") and r.get("Estado") == "Publicado"]
base.atualizar("Cursos", alt); base.guardar(); print(len(alt), "linhas acertadas")
