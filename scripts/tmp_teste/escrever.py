"""Passo temporário (T13/T8, 9/12/2026): junta à Evidência dos 4 cursos do Sesc PE a frase de gratuidade da notícia
oficial do Sesc PE (o edital só diz «perderá a gratuidade», que o código não aceita como prova). Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base, gratuidade_comprovada

FRASE = ("gratuito: «Sesc Pernambuco abre mais de 4 mil bolsas gratuitas no estado» "
         "(https://sescpe.org.br/2026/11/16/sesc-pernambuco-abre-mais-de-4-mil-bolsas-gratuitas-no-estado/)")
IDS = {"C-949ff4c3", "C-b9809494", "C-090472df", "C-a2626942"}
base = Base()
alt = []
for r in base.tabela("Cursos"):
    if r.get("ID") in IDS and "4 mil bolsas gratuitas" not in (r.get("Evidência") or ""):
        nova = FRASE + " | " + (r.get("Evidência") or "")
        alt.append((r["_linha"], {"Evidência": nova}))
        print(r["ID"], "antes:", gratuidade_comprovada(r), "depois:", gratuidade_comprovada({**r, "Evidência": nova}))
base.atualizar("Cursos", alt)
base.guardar()
print(len(alt), "linhas atualizadas")
