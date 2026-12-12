"""Passo temporário (T8, 12/12/2026, auditoria 9): Programa Trajetórias. A notícia oficial de 24/09/2026 diz que
«os selecionados terão vale-transporte e bolsa-auxílio vinculados à frequência». O cartão dizia «Quem participa recebe».
Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
IDS = {"C-f25357e6", "C-1c01cf9f"}
URL = "https://prefeitura.poa.br/smpg/noticias/poa-futura-investira-cerca-de-r-190-milhoes-em-formacao-profissional-e-tecnologia"
ANT = "Quem participa recebe bolsa-auxílio e vale-transporte."
NOVO = "Quem for selecionado recebe bolsa-auxílio e vale-transporte, que dependem da frequência às aulas."
base = Base()
alt = []
for r in base.tabela("Cursos"):
    if r.get("ID") not in IDS:
        continue
    d = r.get("Descrição", "")
    if ANT not in d:
        print("frase antiga não achada em", r["ID"]); continue
    alt.append((r["_linha"], {
        "Descrição": d.replace(ANT, NOVO),
        "Ajuda de custo ou transporte": "Bolsa-auxílio e vale-transporte para os selecionados, ligados à frequência (a página não diz os valores)",
        "Evidência": r.get("Evidência", "") + f" | ajuda: «os selecionados terão vale-transporte e bolsa-auxílio vinculados à frequência» ({URL})",
        "Notas": (r.get("Notas", "") + "\n2026-12-12: auditoria 9 (ChatGPT), conferida pelo Claude na notícia oficial de 24/09/2026: bolsa e vale-transporte só para os selecionados e ligados à frequência. O edital de 2027 não diz como os selecionados são escolhidos.").strip(),
    }))
base.atualizar("Cursos", alt); base.guardar(); print(len(alt), "linhas acertadas")
