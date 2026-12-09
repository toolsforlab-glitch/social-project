# Temporário (T8): testa as fontes novas do noticias_oficiais a partir do GitHub, sem escrever na planilha.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import noticias_oficiais as n
for f in n.FONTES if hasattr(n,"FONTES") else []:
    if "Rodada" in f.get("nome","") or f.get("cidade") in ("Garanhuns","Camaragibe","Vitória da Conquista","Lauro de Freitas","Itabuna","Timon","Caxias"):
        try:
            a = n.noticias_da_pagina(f)
            inc = n.INCLUIR
            print("==", f["nome"], len(a))
            for l,t in list(a.items())[:400]:
                if inc.search(t): print("   +", t[:120], "|", l[:110])
            for l,t in list(a.items())[:6]: print("   .", t[:100])
        except Exception as e: print("ERR", f["nome"], e)
