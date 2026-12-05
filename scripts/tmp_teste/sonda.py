import sys, re, datetime
sys.path.insert(0, "scripts")
import noticias_oficiais as n
AMPLO = re.compile(r"\bcursos?\b|\boficinas?\b|qualifica[çc][ãa]o|capacita[çc][ãa]o|minicursos?|workshops?|treinamentos?|"
                   r"forma[çc][ãa]o\s+(?:inicial|profissional|continuada)|aprendiz|\bFIC\b|Qualifica\b", re.I)
hoje = datetime.date.today().isoformat()
tot_atual = tot_extra = 0
for f in n.FONTES:
    if not f.get("api"):
        continue
    try:
        a = n.noticias_da_api(f, hoje)
    except Exception as e:
        print(f"## {f['nome'][:60]}: ERRO {type(e).__name__}")
        continue
    inc = re.compile(f["incluir"], re.I) if f.get("incluir") else n.INCLUIR
    atual = {l: t for l, t in a.items() if inc.search(t) and not n.EXCLUIR.search(t)}
    extra = {l: t for l, t in a.items() if l not in atual and AMPLO.search(t) and not n.EXCLUIR.search(t)}
    fora = len(a) - len(atual) - len(extra)
    tot_atual += len(atual); tot_extra += len(extra)
    print(f"## {f['nome'][:60]}: {len(a)} resultados, filtro atual {len(atual)}, a mais com filtro largo {len(extra)}, resto {fora}")
    for t in list(extra.values())[:8]:
        print("   +", t[:130])
print(f"TOTAL: filtro atual {tot_atual}, a mais {tot_extra}")
