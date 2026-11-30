import os, subprocess
os.environ["SECO"] = "1"
r = subprocess.run(["python3", "senai_es.py"], capture_output=True, text=True, timeout=280)
print(r.stdout[-12000:]); print("ERR:", r.stderr[-3000:])
