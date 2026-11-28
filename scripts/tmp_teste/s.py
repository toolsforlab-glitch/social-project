import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))
import senai_sc as S
from comum import baixar
p = baixar(S.LISTA, timeout=90).decode("utf-8", "replace")
ls = S.ler_tabela(p)
ab = [l for l in ls if re.search(r"Qualifica", l["modalidade"], re.I) and S.iso(l["ate"]) >= "2026-11-28"]
print(len(ls), len(ab))
for l in ab:
    print("==", l["unidade"], "|", l["cursos"], "|", l["ate"], "| cidade:", S.cidade_da_unidade(l["unidade"]), "|", [a for a, u in l["anexos"]])
    ed = next((u for a, u in l["anexos"] if re.search(r"edital", u.rsplit("/",1)[-1], re.I) and not re.search(r"errata|adendo|aprovad|resultado", u.rsplit("/",1)[-1], re.I)), "")
    print("   edital:", ed)
    if "Lab 365" in l["unidade"] or not ed: continue
    t = S.pdf_texto(baixar(ed, timeout=60))
    print("   grat:", S.citacao_valida(S.FRASE_GRATUIDADE, t), "geral:", S.citacao_valida(S.FRASE_GERAL, t))
    print("  ", S.ler_edital(t))
# teste com os editais antigos de vários cursos e um de um curso já fechado
for u in ["https://sc.senai.br/sites/default/files/inline-files/001_122_2026_Edital_de_Gratuidade_v1.pdf", "https://sc.senai.br/sites/default/files/Edital%20-%20EGR.0153_26_0.PDF", "https://sc.senai.br/sites/default/files/Edital%20-%20EGR.0144_26_0.PDF"]:
    try:
        e = S.ler_edital(S.pdf_texto(baixar(u, timeout=60))); print("TESTE", u.rsplit('/',1)[-1], e)
    except Exception as x: print("TESTE erro", u, x)
