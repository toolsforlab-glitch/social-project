"""Passo temporário (T8, 10/12/2026): acerta nos cartões da Fundação Bradesco os nomes de cidade que a API escreve
sem acento ou abreviados (Jaboatão → Jaboatão dos Guararapes, Propria → Propriá, São Luis → São Luís) e separa os
títulos das duas escolas de Osasco. Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base

CIDADES = {"Jaboatão": "Jaboatão dos Guararapes", "Propria": "Propriá", "São Luis": "São Luís"}
OSASCO = {"Rua Doze de Outubro": "Osasco – Jardim Conceição", "Vila Campesina": "Osasco – Vila Campesina"}
base = Base()
alt = []
for r in base.tabela("Cursos"):
    if not (r.get("Entidade") or "").startswith("Fundação Bradesco (cursos FIC"):
        continue
    cid, tit, desc = r.get("Cidade") or "", r.get("Título") or "", r.get("Descrição") or ""
    novo = {}
    if cid in CIDADES:
        novo = {"Cidade": CIDADES[cid], "Título": tit.replace(f" em {cid} (", f" em {CIDADES[cid]} ("),
                "Descrição": desc.replace(f", {cid} (", f", {CIDADES[cid]} (")}
    if cid == "Osasco":
        for chave, nome in OSASCO.items():
            if chave in desc:
                novo = {"Título": tit.replace(" em Osasco (", f" em {nome} (")}
    if novo:
        alt.append((r["_linha"], novo)); print(r["ID"], novo.get("Cidade", cid), "|", novo.get("Título", tit)[:110])
base.atualizar("Cursos", alt)
base.guardar()
print(len(alt), "linhas acertadas")
