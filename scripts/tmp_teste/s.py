import os, subprocess, collections
os.environ["SECO"] = "1"
for prog in ("firjan_senai.py",):
    r = subprocess.run(["python3", prog], capture_output=True, text=True, timeout=280)
    linhas = r.stdout.splitlines()
    print("\n".join(l for l in linhas if not l.startswith("  ") or "ok" not in l.rsplit("|", 1)[-1])[:9000])
    print("primeiras:"); print("\n".join(l for l in linhas if l.startswith("  "))[:2500])
    print(collections.Counter(l.split(" | ")[2] for l in linhas if l.startswith("  ") and l.count(" | ") > 5).most_common(40))
    print("ERR:", r.stderr[-3000:])
