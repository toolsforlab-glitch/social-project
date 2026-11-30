import os, subprocess, sys
env = dict(os.environ, SECO="1", SO_FONTE="Senac PB", PYTHONUNBUFFERED="1")
subprocess.run(["python3", "-u", "senac_ma.py"], stdout=sys.stdout, stderr=subprocess.STDOUT, timeout=1650, env=env)
