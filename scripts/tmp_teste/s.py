import os, sys, runpy
os.environ["SECO"] = "1"
sys.argv = ["senac_am.py"]
sys.path.insert(0, ".")
runpy.run_path("senac_am.py", run_name="__main__")
