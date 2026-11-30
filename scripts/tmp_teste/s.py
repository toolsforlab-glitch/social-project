import os, subprocess
os.environ["SECO"] = "1"
r = subprocess.run(["python3", "senai_es.py"], capture_output=True, text=True, timeout=280)
linhas = r.stdout.splitlines()
print("\n".join(l for l in linhas if not l.startswith("  ") or "Aberta" in l or "AUDITORIA" in l or "data final" in l or "sem " in l))
print("total de linhas de turma:", sum(1 for l in linhas if l.startswith("  ")))
import collections
print(collections.Counter(l.split(" | ")[2] for l in linhas if l.startswith("  ") and l.count(" | ") > 5).most_common(40))
print("ERR:", r.stderr[-3000:])
