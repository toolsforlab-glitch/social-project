"""Temporário (T8): o que o servidor do Senar SC devolve ao GitHub. Apagar depois."""
import os, re, sys
sys.path.insert(0, os.getcwd())
import senar_sc as s
h = s.regiao("oeste")
print("tamanho", len(h), "| blocos", len(re.findall(r'<div class="row bg-(?:white|green-100)\s+text-black', h)),
      "| sindicatos", len(re.findall(r"sindicato-\d+", h)))
print(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))[:700])
print("eventos", len(s.ler_regiao(h, "oeste")))
