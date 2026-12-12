"""Lê estado/navegador/sectet_pa.txt (Anexo II do Edital 008/2026 Sectet, palavras por página) -> ofertas."""
import os
import re
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
FICH = os.path.join(AQUI, "..", "..", "estado", "navegador", "sectet_pa.txt")
CAB = "MUNICÍPIO|REGIÃO|DE|INTEGRAÇÃO|ESCOLA|CURSOS|TÉCNICOS|EJATEC|INTEGRADO|SUBSEQUENTE/|CONCOMITANTE|TOTAL".split("|")
TURNOS = {"MANHÃ", "TARDE", "NOITE"}
REGIOES = ["LAGO DE TUCURUÍ", "BAIXO AMAZONAS", "RIO CAETÉ", "RIO CAPIM", "TOCANTINS", "XINGU", "GUAJARÁ", "MARAJÓ",
           "GUAMÁ", "TAPAJÓS", "ARAGUAIA", "CARAJÁS"]
INICIO_ESCOLA = re.compile(r"^(EETEPA|ESCOLA|CENTRO|COLÉGIO|INSTITUTO|EEEFM|EEEM|E\.M\.E\.F\.|E\.E\.E\.M\.|EEETM|POLO)$")
PRIMEIROS = {"ADMINISTRAÇÃO", "BIOECONOMIA DO AÇAÍ", "CUIDADOR DE IDOSOS", "APOIO ESCOLAR", "AUTOMAÇÃO INDUSTRIAL",
             "ARTES VISUAIS", "AGRICULTURA", "AGROECOLOGIA", "AGENTE COMUNITÁRIO DE SAÚDE", "AGROINDÚSTRIA", "ENFERMAGEM",
             "AGRONEGÓCIOS", "AGRONEGÓCIO"}


def valor(t):
    return t == "-" or t.isdigit()


def tokens():
    linhas = open(FICH, encoding="utf-8").read().splitlines()
    assert linhas[0].startswith("#LIDO|")
    toks = []
    for ln in linhas[1:]:
        if not ln.strip():
            continue
        p = ln.split(" ", 1)[1].split("|")
        # rodapé da secretaria
        while "Secretaria" in p:
            i = p.index("Secretaria")
            j = p.index("www.sectet.pa.gov.br", i)
            p = p[:i] + p[j + 1:]
        toks += [x for x in p if x.strip()]
    s = " ".join(toks).replace("AÇA Í", "AÇAÍ").replace("IGARAPÉ- MIRI", "IGARAPÉ-MIRI").replace("POLO SECTET - ALTOS", "POLO SECTET – ALTOS")
    return s.split(" ")


def blocos(t):
    """Divide pelos cabeçalhos; devolve (subcabeçalhos, resto)."""
    pos = [i for i in range(len(t)) if t[i:i + len(CAB)] == CAB]
    out = []
    for k, i in enumerate(pos):
        fim = pos[k + 1] if k + 1 < len(pos) else len(t)
        j = i + len(CAB)
        sub = []
        while t[j] in TURNOS:
            sub.append(t[j]); j += 1
        out.append((sub, t[j:fim]))
    return out


def corridas(r):
    """[(palavras, valores)] até TOTAIS."""
    out, nome, vals = [], [], []
    for x in r:
        if valor(x):
            vals.append(x)
        else:
            if vals:
                out.append((nome, vals)); nome, vals = [], []
            nome.append(x)
    if vals:
        out.append((nome, vals))
    return out


def ler():
    ofertas = []
    for sub, r in blocos(tokens()):
        cs = corridas(r)
        nomes = [" ".join(n) for n, _ in cs]
        tot_i = next(i for i, n in enumerate(nomes) if n == "TOTAIS" or n.endswith(" TOTAIS"))
        cab = cs[0][0]
        e = next(i for i in range(2, len(cab)) if INICIO_ESCOLA.match(cab[i]))
        antes = " ".join(cab[:e])
        reg = next(rg for rg in REGIOES if antes.endswith(" " + rg))
        mun = antes[: -len(reg) - 1]
        resto = cab[e:]
        corte = next(k for k in range(1, len(resto)) if " ".join(resto[k:]) in PRIMEIROS)
        escola = " ".join(resto[:corte])
        cursos = [(" ".join(resto[corte:]), cs[0][1])] + [(nomes[i], cs[i][1]) for i in range(1, tot_i)]
        col = ["EJATEC"] * 2 + ["INTEGRADO"] * 2 + ["SUBSEQUENTE/CONCOMITANTE"] * (len(sub) - 4)
        totais = cs[tot_i][1]
        assert len(totais) == len(sub) + 1, (mun, escola, totais)
        soma = 0
        for nome, vals in cursos:
            total = int(vals[-1])
            soma += total
            itens = []
            if len(vals) == len(sub) + 1:
                for c, tn, v in zip(col, sub, vals[:-1]):
                    if v != "-":
                        itens.append((c, tn, int(v)))
                assert sum(i[2] for i in itens) == total, (mun, escola, nome, vals)
            ofertas.append({"municipio": mun, "regiao": reg, "escola": escola, "curso": nome.replace(" (*)", ""),
                            "anexo_alter": "(*)" in nome, "itens": itens, "total": total, "valores": vals})
        assert soma == int(totais[-1]), (mun, escola, soma, totais)
    return ofertas


if __name__ == "__main__":
    o = ler()
    print(len(o), "ofertas;", sum(x["total"] for x in o), "vagas")
    print(len({(x["curso"], x["municipio"]) for x in o}), "curso×cidade")
    for x in o:
        if not x["itens"]:
            print("sem colunas:", x["municipio"], x["escola"], x["curso"], x["valores"])
    import collections
    print(collections.Counter(x["municipio"] for x in o))
    print(sorted({x["escola"] for x in o}))
    print(sorted({x["curso"] for x in o}))
