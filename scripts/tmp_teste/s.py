import os, subprocess
env = dict(os.environ, SECO="1", SO_FONTE="Senac PB")
r = subprocess.run(["python3", "senac_ma.py"], capture_output=True, text=True, timeout=1500, env=env)
print(r.stdout[-15000:]); print("ERR:", r.stderr[-4000:])
