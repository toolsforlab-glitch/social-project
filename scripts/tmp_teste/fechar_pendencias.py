"""Temporário (T8, 15/12/2026): junta numa só linha-resumo as pendências «a página não abriu a partir do GitHub» de
noticias_oficiais.py e fecha as linhas antigas; fecha também as três já resolvidas à mão. Apagar depois."""
import os, re, sys
sys.path.insert(0, os.getcwd())
from base import PENDENCIAS, Base, sim
from comum import gravar_json, ler_json
import noticias_oficiais as no

H = "2026-12-15"
base = Base()
linhas = base.tabela(PENDENCIAS)
estado = ler_json(no.ESTADO, {"vistas": {}})
falhas = estado.setdefault("falhas", {})
nomes = {f["nome"] for f in no.FONTES}
fechar = {}
for r in linhas:
    if sim(r.get("Feito")) or not (r.get("Problema") or "").strip():
        continue
    p = r["Problema"]
    if "a página não abriu a partir do GitHub" in p and (r.get("Origem") or "") == "noticias_oficiais.py":
        nome = p.split(": a página não abriu")[0]
        if nome in nomes:
            erro = (re.search(r"\(([^)]*)\)\.?$", p) or [None, ""])[1]
            falhas[nome] = {"desde": r.get("Aberta em") or H, "ultima": r.get("Visto pela última vez") or H,
                            "erro": erro, "link": (r.get("Link 1") or "").strip()}
        fechar[r["_linha"]] = (f"{H}: fechada ao juntar as falhas «não abriu a partir do GitHub» numa só linha-resumo "
                               "(noticias_oficiais.py refaz a lista todo dia; a fonte que volta a abrir sai sozinha).")
    elif "Edital FAIFSul nº 173/2026" in p:
        fechar[r["_linha"]] = (f"{H}: edital lido por OCR pelo GitHub: gratuidade («oferecerá, gratuitamente»), sorteio "
                               "público eletrônico, inscrições até 02/02/2027 e início a 08/03/2027 conferidos; "
                               "C-b0ed62d1 e C-4abb5c58 passaram a Publicado.")
    elif "Informativo Dezembro/2026" in p and "PMQER" in p:
        fechar[r["_linha"]] = (f"{H}: lido no Chrome: o Informativo 12 traz os mesmos 4 cursos da Obra Pavoniana do "
                               "informativo de novembro (Trancista, Barbeiro, Design Gráfico, Inteligência Artificial; "
                               "inscrição até 29/01/2027), que já estão no site; o link dos 4 passou para o PDF de "
                               "dezembro. Nenhum curso novo.")
    elif "Montador e Reparador de Computadores" in p:
        fechar[r["_linha"]] = f"{H}: as inscrições terminaram a 04/12/2026; nada a criar."
alts = []
for r in linhas:
    if r["_linha"] in fechar:
        notas = ((r.get("Notas") or "").strip() + "\n" + fechar[r["_linha"]]).strip()
        alts.append((r["_linha"], {"Feito": "TRUE", "Visto pela última vez": H, "Notas": notas}))
base.atualizar(PENDENCIAS, alts)
print(f"fechadas: {len(alts)}; fontes na linha-resumo: {len(falhas)}")
no.atualizar_pendencia_falhas(base, estado, set(falhas))
gravar_json(no.ESTADO, estado)
