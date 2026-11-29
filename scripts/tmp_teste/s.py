import os, sys, runpy
os.environ["SECO"] = "1"
sys.path.insert(0, ".")
runpy.run_path("senai_pe.py", run_name="__main__")
