"""Passo temporário (T8, 12/12/2026, M8 revista): os cartões gerais do SENAI DF (Edital 01/2027, 80 cursos) e do IFCE
(Seleção Complementar 2027.1, Edital 26/2026, 61 ofertas) passam a um curso por linha. As listas vêm das páginas
oficiais, lidas no navegador a 12/12/2026: a lista de cursos do SENAI DF (sistemafibra.org.br, filtro «PSGR – Cursos
Gratuitos»: os mesmos 80 cursos e 260 ofertas por escola e turno) e o quadro «Ofertas de vagas» do Q-Seleção do IFCE
(concurso 9642). Os campos comuns (link, datas, passos de inscrição, vagas, evidência do edital) vêm do cartão geral,
para o site juntar os cursos da mesma inscrição. Os cartões gerais ficam Ocultos. Apagar logo a seguir."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
from cursos import id_curso

HOJE = "2026-12-12"
AQUI = os.path.dirname(os.path.abspath(__file__))
LIMPAR = ["Turmas abertas (cartão geral)", "Turmas contadas em", "O que se contou", "Impressão da página",
          "Página mudou em", "Próxima verificação", "Revisto por pessoa", "Aviso no site"]
TURNO = {"Matutino": "Manhã", "Vespertino": "Tarde", "Noturno": "Noite", "Integral": "Integral"}
TURNO_TXT = {"Manhã": "de manhã", "Tarde": "à tarde", "Noite": "à noite", "Integral": "em tempo integral"}


def lista_e(xs):
    xs = list(xs)
    return ", ".join(xs[:-1]) + (" e " + xs[-1] if len(xs) > 1 else "".join(xs))


def limpo(t):
    return re.sub(r"\s+", " ", (t or "").replace("\n", " ")).strip().replace(" .", ".")


def filho(pai, extra, nota):
    d = {k: v for k, v in pai.items() if not k.startswith("_")}
    for k in LIMPAR:
        d[k] = ""
    d.update({"Primeiro visto": HOJE, "Última verificação": HOJE, "Origem da descrição": "Resumo", "Estado": "Publicado",
              "Notas": f"{HOJE}: criado pelo Claude a partir do cartão geral {pai['ID']} (regra M8 revista: um curso por "
                       f"linha; o site junta os cursos da mesma inscrição). {nota}"})
    d.update(extra)
    d["ID"] = id_curso(d["Link"], d["Título"])
    return d


# ------------------------------------------------------------------ SENAI DF
ESCOLA = {"Senai Gama": "Gama", "Senai Brasília": "Brasília (SIG)", "Senai Taguatinga": "Taguatinga",
          "Senai Sobradinho": "Sobradinho"}
TEC = re.compile(r"banco de dados|desenvolvedor|python|cloud|ciberné|hacker|linux|red hat|aws|análise de dados|jogos|"
                 r"computadores", re.I)
DIG = re.compile(r"computador com ia|photoshop|indesign|illustrator|adobe", re.I)
NEG = re.compile(r"^gestão|produtividade|comprador|recursos humanos|metodologias", re.I)


def idade(req):
    m = re.search(r"(\d{2})\s*anos", req)
    return f"{m.group(1)} anos" if m else ""


def escolaridade(req):
    t = req.lower()
    if re.search(r"t[ée]cnico ou forma[çc][ãa]o superior", t):
        return ""
    if re.search(r"m[ée]dio completo ou cursando|ensino m[ée]dio incompleto|cursando.{0,40}m[ée]dio|1º ano do ensino m[ée]dio|"
                 r"matr[íi]cula no ensino m[ée]dio", t):
        return "Médio incompleto"
    if re.search(r"conclu[íi]do o ensino m[ée]dio|ensino m[ée]dio completo", t):
        return "Médio completo"
    if re.search(r"fundamental (ii )?completo|conclu[íi]do (o )?ensino fundamental", t):
        return "Fundamental completo"
    if re.search(r"fundamental|[56]º ano|[56]ª série", t):
        return "Fundamental incompleto"
    return ""


def senai(pai):
    out = []
    for c in json.load(open(os.path.join(AQUI, "senai_df.json"), encoding="utf-8")):
        nome, req, desc = c["nome"].strip(), limpo(c["req"]), limpo(c["desc"])
        escolas, online = {}, False
        for esc, turno, ch in c["turmas"]:
            escolas.setdefault(ESCOLA[esc], [])
            if turno == "Online":
                online = True
                v = "on-line"
            else:
                v = TURNO_TXT[TURNO[turno]].replace("de manhã", "manhã").replace("à tarde", "tarde").replace("à noite", "noite")
            if v not in escolas[ESCOLA[esc]]:
                escolas[ESCOLA[esc]].append(v)
        ordem = ["manhã", "tarde", "noite", "on-line"]
        turmas_txt = "; ".join(f"{e} ({lista_e(sorted(v, key=ordem.index))})" for e, v in escolas.items())
        turnos = [TURNO[t] for t in ("Matutino", "Vespertino", "Noturno") if any(x[1] == t for x in c["turmas"])]
        cargas = sorted({x[2] for x in c["turmas"]}, key=int)
        tipo = "qualificação profissional" if c["tipo"].startswith("Qualifica") else "aperfeiçoamento profissional"
        texto = (f"Curso gratuito de {tipo} do SENAI DF para pessoas de baixa renda (Gratuidade Regimental, Edital 01/2027), "
                 f"com {' ou '.join(cargas)} horas-aula. {desc} Turmas: {turmas_txt}."
                 + (" Nas turmas on-line, as aulas são pela internet, mas a matrícula é feita na escola do SENAI." if online else "")
                 + (f" Requisitos do curso, segundo o SENAI: {req}" if req else ""))
        nec = ["profissao", "emprego"] + (["tecnologia"] if TEC.search(nome) else []) + (["digital"] if DIG.search(nome) else []) \
            + (["negocio"] if NEG.search(nome) else [])
        extra = {
            "Título": f"{nome} – SENAI DF (Gratuidade Regimental, Edital 01/2027)",
            "Descrição": texto[:1500], "Cidade": lista_e(escolas), "Modalidade": "misto" if online else "presencial",
            "Turno": ", ".join(turnos), "Duração": f"{' ou '.join(cargas)} horas-aula",
            "Idade mínima": idade(req), "Escolaridade mínima": escolaridade(req), "Necessidades": ", ".join(nec),
            "Destino do link": f"lista | procurar: «{nome}»",
            "Requisitos": "Renda familiar de até 1,5 salário mínimo por pessoa (autodeclaração)\n"
                          "Escolaridade e outros requisitos variam por curso (Anexo III do edital)",
            "Evidência": (pai["Evidência"] + f" | requisitos: «{req[:220]}» "
                          "(https://sistemafibra.org.br/senai/cursos_gratuidade/indexCursos.php)")[:1950],
        }
        out.append(filho(pai, extra, "Nome, descrição, requisitos, escolas, turnos e carga horária da lista oficial do "
                                     "SENAI DF, lida no navegador."))
    return out


# ------------------------------------------------------------------ IFCE
QSEL = "https://qselecao.ifce.edu.br/concurso.aspx?cod_concurso=9642"
NOME = re.compile(r"^Técnico (Integrado|Subsequente)\s*(- PROEJA)?\s*em (.+?)( - Modalidade EJA)? - campus (.+) \((\w+)\)$", re.I)
TEC_IF = re.compile(r"informática|redes|computação|geoprocessamento", re.I)


def ifce(pai):
    out = []
    req1, req2 = (pai["Requisitos"].split("\n") + [""])[:2]
    doc1, doc2 = (pai["Documentos pedidos"].split("\n") + [""])[:2]
    for cod, original in json.load(open(os.path.join(AQUI, "ifce.json"), encoding="utf-8")):
        m = NOME.match(original)
        assert m, original
        integ = m.group(1).lower() == "integrado"
        curso = m.group(3).strip()
        ead = "(EaD)" in curso
        curso = curso.replace("(EaD)", "").strip()
        eja = "PROEJA" if m.group(2) else ("EJA" if m.group(4) else "")
        campus, turno = m.group(5).strip(), TURNO[m.group(6)]
        cidade = "São Gonçalo do Amarante" if campus == "Pecém" else campus
        onde = "no campus Pecém, em São Gonçalo do Amarante" if campus == "Pecém" else f"no campus {campus}"
        titulo = (f"Técnico {'Integrado' if integ else 'Subsequente'} em {curso}" + (f" ({eja})" if eja else "")
                  + (" (EaD)" if ead else "") + f" – IFCE campus {campus} (Seleção Complementar 2027.1)")
        if integ and eja:
            ini = (f"Curso técnico gratuito do IFCE {onde}, integrado ao ensino médio na Educação de Jovens e Adultos "
                   f"({eja}): a pessoa faz o ensino médio e o curso técnico juntos, {TURNO_TXT[turno]}.")
        elif integ:
            ini = (f"Curso técnico gratuito do IFCE {onde}, integrado ao ensino médio (a pessoa faz o ensino médio e o "
                   f"curso técnico juntos), {TURNO_TXT[turno]}. É para quem terminou o ensino fundamental.")
        else:
            ini = (f"Curso técnico gratuito do IFCE {onde}, para quem já terminou o ensino médio"
                   + (f", a distância (EaD), no turno da {turno.lower()}." if ead else f", {TURNO_TXT[turno]}."))
        texto = (ini + " São vagas que sobraram (Seleção Complementar 2027.1, Edital 26/2026). A inscrição é pela internet, "
                       "de 7 a 21 de dezembro de 2026, e a seleção é por sorteio eletrônico, sem prova.")
        nec = (["escola", "profissao"] if integ else ["profissao", "emprego"]) + (["tecnologia"] if TEC_IF.search(curso) else [])
        extra = {
            "Título": titulo, "Descrição": texto, "Cidade": cidade, "Modalidade": "misto" if ead else "presencial",
            "Turno": turno, "Escolaridade mínima": "Fundamental completo" if integ else "Médio completo",
            "Requisitos": req1 if integ else req2, "Documentos pedidos": doc1 if integ else doc2,
            "Necessidades": ", ".join(nec), "Situação das inscrições": "Aberto",
            "O que falta confirmar": "O número de vagas deste curso e o início das aulas estão no Anexo I do edital, que não "
                                     "foi lido. A notícia não diz se há certificado. Há vagas para preenchimento imediato e "
                                     "cadastro de reserva.",
            "Evidência": (pai["Evidência"] + f" | curso: «{cod} {original}» ({QSEL})")[:1950],
        }
        out.append(filho(pai, extra, f"Nome, campus e turno do quadro «Ofertas de vagas» do Q-Seleção ({QSEL}), lido no "
                                     "navegador; o campus Pecém fica em São Gonçalo do Amarante."))
    return out


base = Base()
linhas = {r.get("ID"): r for r in base.tabela("Cursos")}
novas, alts = [], []
for pid, fazer, n in (("C-6cbf89e6", senai, 80), ("C-2f885012", ifce, 61)):
    pai = linhas[pid]
    filhos = fazer(pai)
    assert len(filhos) == n, (pid, len(filhos))
    novas += filhos
    alts.append((pai["_linha"], {"Estado": "Oculto", "Notas": (pai.get("Notas", "") + f"\n{HOJE}: Oculto; os {n} cursos "
                 "passaram a uma linha cada (M8 revista), com a mesma inscrição.").strip()}))
ids = [d["ID"] for d in novas]
assert len(set(ids)) == len(ids), "IDs repetidos"
repetidos = [i for i in ids if i in linhas]
if repetidos:
    print("já existem:", repetidos)
novas = [d for d in novas if d["ID"] not in linhas]
if os.environ.get("SECO"):
    for d in novas[:3] + novas[80:83]:
        print(json.dumps({k: d[k] for k in ("ID", "Título", "Cidade", "Modalidade", "Turno", "Idade mínima",
                                            "Escolaridade mínima", "Necessidades", "Descrição")}, ensure_ascii=False, indent=1))
    sys.exit(0)
base.acrescentar("Cursos", novas)
base.atualizar("Cursos", alts)
base.guardar()
print(len(novas), "cursos novos;", len(alts), "cartões gerais ocultos")
