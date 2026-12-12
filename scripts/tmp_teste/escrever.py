"""Passo temporário (T8, 12/12/2026, M8): o cartão geral do PSA Sectet 2027/01 (Pará, Edital 008/2026, C-4cfefca5)
passa a um curso por linha, por cidade (M28: oportunidade = curso numa cidade). O quadro de vagas (Anexo II) foi lido no
navegador a 12/12/2026 e está em estado/navegador/sectet_pa.txt (273 ofertas por escola, 16.145 vagas, igual ao edital).
Os campos comuns (link, datas, passos de inscrição, documentos, evidência da notícia) vêm do cartão geral. O cartão
geral fica Oculto. Apagar logo a seguir."""
import json
import os
import re
import sys
import unicodedata
from collections import OrderedDict

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from sectet_ler import ler

HOJE = "2026-12-12"
PAI = "C-4cfefca5"
EDITAL = "https://www.sectet.pa.gov.br/sites/default/files/Edital%20de%20Alunos%20N%C2%B0%20008.2026_09.12.2026.docx.pdf"
LIMPAR = ["Turmas abertas (cartão geral)", "Turmas contadas em", "O que se contou", "Impressão da página",
          "Página mudou em", "Próxima verificação", "Revisto por pessoa", "Aviso no site"]
CURSO_FIX = {"AGRONEGÓCIOS": "AGRONEGÓCIO", "CUIDADOR DE IDOSO": "CUIDADOR DE IDOSOS",
             "MANUTENÇÃO E SUPORTE A INFORMÁTICA": "MANUTENÇÃO E SUPORTE EM INFORMÁTICA"}
SIGLAS = {"EETEPA", "CIET", "CIEBT", "IEEP", "ETEMB", "CEPC", "EEEFM", "EEEM", "EEETM", "E.M.E.F.", "E.E.E.M.", "SECTET",
          "MEST"}
MIUDAS = {"DE", "DA", "DO", "DAS", "DOS", "E", "EM", "PARA", "A"}
TEC = re.compile(r"informática|sistemas|dados|redes|computa|jogos|multimídia|automação|eletrônica", re.I)
TURNO_TXT = {"MANHÃ": "de manhã", "TARDE": "à tarde", "NOITE": "à noite"}
FORMA_TXT = {"INTEGRADO": "integrado ao ensino médio", "SUBSEQUENTE/CONCOMITANTE": "subsequente ou concomitante",
             "EJATEC": "EJATEC (EJA com curso técnico)"}


def titulo_caso(t, siglas=True):
    out = []
    for i, w in enumerate(t.split()):
        if siglas and w.strip("()") in SIGLAS:
            out.append(w)
        elif i and w in MIUDAS:
            out.append(w.lower())
        elif w.startswith("(") and w.endswith(")"):
            out.append("(" + w[1:-1].capitalize() + ")")
        else:
            out.append("-".join(p[:1] + p[1:].lower() for p in w.split("-")))
    return " ".join(out)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").upper()


def municipios_pa():
    m = json.load(open(os.path.join(AQUI, "..", "..", "conteudo", "municipios.json"), encoding="utf-8"))["municipios"]["PA"]
    return {sem_acento(c): c for c in m}


def lista_e(xs):
    xs = list(xs)
    return ", ".join(xs[:-1]) + (" e " + xs[-1] if len(xs) > 1 else "".join(xs))


NO = {"COLÉGIO", "CENTRO", "INSTITUTO", "POLO"}
FORMA_CURTA = {"INTEGRADO": "integrado", "SUBSEQUENTE/CONCOMITANTE": "subsequente ou concomitante", "EJATEC": "EJATEC"}


def frase_escola(o):
    nome = titulo_caso(o["escola"].replace(" (*)", ""))
    art = "no" if o["escola"].split()[0] in NO else "na"
    extra = " (aulas no anexo em Alter do Chão)" if o["anexo_alter"] else ""
    if not o["itens"]:
        return f"{art} {nome}{extra}, {o['total']} vagas (o quadro não diz o turno nem a forma)"
    por_forma = OrderedDict()
    for forma, turno, v in o["itens"]:
        por_forma.setdefault(forma, []).append(f"{TURNO_TXT[turno].split()[-1]} {v}")
    partes = [f"{FORMA_CURTA[f]} ({', '.join(ts)})" for f, ts in por_forma.items()]
    return f"{art} {nome}{extra}: " + ", ".join(partes)


def main():
    from base import Base
    from cursos import id_curso
    mun = municipios_pa()
    grupos = OrderedDict()
    for o in ler():
        o["curso"] = CURSO_FIX.get(o["curso"], o["curso"])
        grupos.setdefault((o["curso"], o["municipio"]), []).append(o)
    base = Base()
    linhas = {r.get("ID"): r for r in base.tabela("Cursos")}
    pai = linhas[PAI]
    req = {l.split(":")[0].strip(): l for l in pai["Requisitos"].split("\n") if ":" in l}
    novas = []
    for (curso, m), ofs in grupos.items():
        cidade = mun.get(sem_acento(m)) or mun.get(sem_acento(m + " DO PARÁ"))
        assert cidade, m
        nome_curso = titulo_caso(curso, siglas=False)
        formas = {f for o in ofs for f, _, _ in o["itens"]}
        turnos = [t for t in ("MANHÃ", "TARDE", "NOITE") if any(t == tn for o in ofs for _, tn, _ in o["itens"])]
        total = sum(o["total"] for o in ofs)
        so_eja = formas == {"EJATEC"}
        faltam = [o for o in ofs if not o["itens"]]
        texto = (f"Curso técnico gratuito de nível médio do Governo do Pará (Sectet) em {cidade}, no Processo de Seleção "
                 f"de Alunos (PSA) 2027/01. São {total} vagas (forma e turno, com o número de vagas): " + "; ".join(frase_escola(o) for o in ofs) + ". "
                 "A pré-matrícula é pela internet, no portal da Sectet, de 14/12/2026 (a partir das 12h) a 10/01/2027, e "
                 "as vagas vão pela ordem de conclusão da pré-matrícula, sem prova. ")
        quem = []
        if "INTEGRADO" in formas:
            quem.append("o integrado é para quem terminou o ensino fundamental")
        if "SUBSEQUENTE/CONCOMITANTE" in formas:
            quem.append("o concomitante, para quem está no ensino médio, e o subsequente, para quem já terminou")
        if "EJATEC" in formas:
            quem.append("a EJATEC, para quem terminou o ensino fundamental e tem 18 anos ou mais")
        if quem:
            texto += "Quem pode: " + "; ".join(quem) + "."
        nreq = [req[k] for k, f in (("TÉCNICO INTEGRADO AO ENSINO MÉDIO", "INTEGRADO"),
                                     ("TÉCNICO CONCOMITANTE", "SUBSEQUENTE/CONCOMITANTE"),
                                     ("TÉCNICO SUBSEQUENTE", "SUBSEQUENTE/CONCOMITANTE"), ("EJA TEC", "EJATEC"))
                if f in formas and k in req] if not faltam else pai["Requisitos"].split("\n")
        nec = ["profissao", "emprego"] + (["escola"] if formas & {"INTEGRADO", "EJATEC"} or faltam else []) + \
              (["tecnologia"] if TEC.search(curso) else [])
        if faltam:
            esc = "Fundamental completo"
        elif formas & {"INTEGRADO", "EJATEC"}:
            esc = "Fundamental completo"
        else:
            esc = "Médio incompleto"
        quadro = " ; ".join(f"{o['municipio']} | {o['escola']} | {o['curso']} | {' '.join(o['valores'])}" for o in ofs)
        falta = ("A data de início das aulas está «a confirmar» no cronograma do edital. Há reservas de vagas (PcD, "
                 "pessoas negras, socioeducativo).")
        if faltam:
            falta += (" Neste curso, a linha do quadro de vagas tem uma coluna a menos: não se sabe o turno nem a forma "
                      "de oferta de " + lista_e(f"{o['total']} vagas" for o in faltam) + ".")
        d = {k: v for k, v in pai.items() if not k.startswith("_")}
        for k in LIMPAR:
            d[k] = ""
        d.update({
            "Título": f"Técnico em {nome_curso} – {cidade} (PSA Sectet 2027/01)", "Estado": "Publicado",
            "Cidade": cidade, "Descrição": texto[:1500], "Origem da descrição": "Resumo",
            "Turno": ", ".join(t.capitalize() for t in turnos), "Escolaridade mínima": esc,
            "Idade mínima": "18 anos" if so_eja else "", "Requisitos": "\n".join(nreq), "Necessidades": ", ".join(nec),
            "Primeiro visto": HOJE, "Última verificação": HOJE, "O que falta confirmar": falta,
            "Campos comprovados": "gratuito, abertura, data, vagas, escolaridade, idade, cidade",
            "Evidência": (pai["Evidência"] + f" | cidade e vagas: Anexo II, «{quadro}» ({EDITAL})")[:2500],
            "Notas": f"{HOJE}: criado pelo Claude a partir do cartão geral {PAI} (M8, M28: um curso por cidade; o site "
                     "junta os cursos da mesma inscrição). Escolas, formas, turnos e vagas do Anexo II do Edital 008/2026, "
                     "lido no navegador (estado/navegador/sectet_pa.txt).",
        })
        d["ID"] = id_curso(d["Link"], d["Título"])
        novas.append(d)
    ids = [d["ID"] for d in novas]
    assert len(set(ids)) == len(ids), "IDs repetidos"
    ja = [i for i in ids if i in linhas]
    if ja:
        print("já existem:", ja)
    novas = [d for d in novas if d["ID"] not in linhas]
    if os.environ.get("SECO"):
        for d in novas[:2]:
            print(json.dumps({k: d[k] for k in ("ID", "Título", "Cidade", "Turno", "Escolaridade mínima", "Idade mínima",
                                                "Necessidades", "Descrição", "Requisitos")}, ensure_ascii=False, indent=1))
        print(len(novas))
        return
    base.acrescentar("Cursos", novas)
    base.atualizar("Cursos", [(pai["_linha"], {"Estado": "Oculto", "Notas": (pai.get("Notas", "") + f"\n{HOJE}: Oculto; "
                     f"as 273 ofertas do Anexo II passaram a {len(novas)} cursos, um por cidade (M8), com a mesma "
                     "inscrição.").strip()})])
    base.guardar()
    print(len(novas), "cursos novos; cartão geral oculto")


if __name__ == "__main__":
    main()
