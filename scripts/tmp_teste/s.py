import os, subprocess, collections
os.environ["SECO"] = "1"
r = subprocess.run(["python3", "firjan_senai.py"], capture_output=True, text=True, timeout=280)
linhas = r.stdout.splitlines()
print(linhas[0])
print("problemas:", collections.Counter(l.rsplit(" | ", 1)[-1][:60] for l in linhas if l.startswith("  ")).most_common(8))
print(collections.Counter(l.split(" | ")[2] for l in linhas if l.startswith("  ")).most_common(40))
print("cursos distintos:", len({l.split(" | ")[0].strip() for l in linhas if l.startswith("  ")}))
print("ERR:", r.stderr[-2000:])
