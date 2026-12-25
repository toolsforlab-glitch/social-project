"""Trava da publicação (pedido do responsável, 25/12/2026): se a auditoria automática achou link interno quebrado,
o site novo não é publicado e fica no ar a versão anterior. Na madrugada de 25/12, 1.635 links quebrados foram
publicados porque a auditoria só avisava."""
import json
import os
import sys

TRAVAS = ("link interno quebrado",)
caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "auditoria_site.json")
try:
    with open(caminho, encoding="utf-8") as f:
        graves = json.load(f).get("graves") or {}
except (OSError, ValueError):
    sys.exit(0)  # sem auditoria não há o que travar (o teste do navegador continua a valer)
achados = {k: len(graves.get(k) or []) for k in TRAVAS if graves.get(k)}
if achados:
    print("Publicação travada: " + "; ".join(f"{k}: {n}" for k, n in achados.items()))
    for k in achados:
        for x in graves[k][:10]:
            print("   ", x)
    sys.exit(1)
print("Trava da publicação: nenhum link interno quebrado.")
