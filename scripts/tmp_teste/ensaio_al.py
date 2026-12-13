"""Passo temporário (T8): ensaio sem gravar do Senac AL com a leitura nova. Apagado logo a seguir."""
import os, sys, subprocess
os.environ.update({"SECO": "1", "SO_FONTE": "Senac AL"})
sys.exit(subprocess.call([sys.executable, "senac_ma.py"], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
