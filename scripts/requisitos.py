"""Requisitos de cada curso num formato curto, para o «Este curso é para mim?» da busca (1/12/2026, pedido do responsável).

Lê só o que a fonte oficial já disse e o site já guardou (campos idade_minima, escolaridade, renda, turnos, ajuda,
exclusivo_para, requisitos do curso e das turmas). Nunca deduz: uma frase só conta quando o padrão é claro («Ter 16
anos ou mais», «Ensino Fundamental completo», «renda familiar de até 1,5 salário mínimo por pessoa»). Quando o texto
fala do assunto mas não de forma clara, fica a marca «confira» (o site diz «confira na página do curso»).

resumo(c) devolve um dicionário só com o que se sabe:
  i   idade mínima (a mais baixa entre as turmas)          x   idade máxima
  e   escolaridade mínima (0..8, ver NIVEIS)               ec  1 = fala de escolaridade, mas não de forma clara
  r   renda máxima por pessoa, em salários mínimos          rc  1 = fala de renda, mas não de forma clara
  cad 1 = exige CadÚnico                                    rur 1 = só para quem trabalha no campo (produtor ou trabalhador rural)
  t   turnos conhecidos («m», «t», «n»)                     tp  1 = há turmas sem horário conhecido
  aj  ajuda de custo, como a fonte escreveu
"""
import re

# A pergunta do site usa os mesmos níveis (app.js, NIVEIS_ESCOLA)
NIVEIS = ["Não sei ler e escrever", "Sei ler e escrever", "Terminei o 5º ano", "Terminei o 7º ano",
          "Terminei o ensino fundamental (9º ano)", "Terminei o 1º ano do ensino médio",
          "Terminei o 2º ano do ensino médio", "Terminei o ensino médio", "Terminei a faculdade"]

NUM = {"meio": 0.5, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "três": 3, "quatro": 4}


def _n(t):
    t = (t or "").lower().strip()
    if t in NUM:
        return NUM[t]
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


def idades(texto):
    """(mínima, máxima) escritas de forma clara no texto; None quando não há."""
    t = re.sub(r"\([^)]*\)", " ", (texto or "").lower())  # «16 (dezesseis) anos»
    t = re.sub(r"\s+", " ", t)
    mins, maxs = [], []
    for a, b in re.findall(r"(?:entre|de)\s+(\d{2})\s+(?:e|a)\s+(\d{2})\s+anos", t):
        mins.append(int(a)); maxs.append(int(b))
    for pad in (r"(?:a partir de|maiores? de|m[íi]nim[oa] de|idade m[íi]nima(?: de)?|igual ou superior a|ter)\s+(\d{2})\s+anos",
                r"(\d{2})\s+anos\s+(?:ou mais|completos|de idade ou mais)"):
        mins += [int(x) for x in re.findall(pad, t)]
    if re.search(r"\bmaior(?:es)? de idade\b", t):
        mins.append(18)
    for m in re.finditer(r"(?:at[ée]|no m[áa]ximo|idade m[áa]xima(?: de)?)\s+(\d{2})\s+anos", t):
        if not re.search(r"filh|crian|dependent|neto", t[max(0, m.start() - 25):m.start()]):  # «mulheres com filhos até 11 anos»
            maxs.append(int(m.group(1)))
    for x in re.findall(r"menos de\s+(\d{2})\s+anos", t):
        maxs.append(int(x) - 1)
    mins = [x for x in mins if 10 <= x <= 80]
    maxs = [x for x in maxs if 14 <= x <= 99 and (not mins or x >= min(mins))]
    return (min(mins) if mins else None), (max(maxs) if maxs else None)


# «Ter concluído ou, pelo menos, estar cursando o 2º ano do ensino médio», «cursando, no mínimo, o 1º ano»: a fonte dá um
# piso claro (quem está no 2º ano já terminou o 1º; quem já concluiu também serve). Só para níveis gerais da escola;
# técnico, graduação ou curso de uma área («técnico em enfermagem», «superior em nutrição») e o fundamental 1 ficam «confira».
# Sem «pelo menos»/«no mínimo» («cursando o ensino médio», «matriculado») continua «confira»: pode exigir estar a estudar agora.
# (pedido do responsável, 7/12/2026, depois de testar todos os casos da base)
_PISO = re.compile(
    r"(?:(?:ter\s+)?conclu[íi]do(?:\s+o\s+ensino\s+m[ée]dio)?\s*,?\s*ou\s*,?\s*)?(?:deve\s*,?\s*)?(?:estar\s*,?\s*)?"
    r"(?:(?:pelo menos|no m[íi]nimo)\s*,?\s*(?:deve\s+)?(?:estar\s+)?cursando|cursando\s*,?\s*(?:pelo menos|no m[íi]nimo))\s*,?\s*"
    r"(?P<alvo>[^.;()]*)")
_MINIMO = re.compile(r"(?:pelo menos|no m[íi]nimo)\s*,?\s*(?:o\s+)?ensino\s+(m[ée]dio|fundamental\s+(?:2|ii))\s+incompleto")
_ORD = {"1": 1, "primeiro": 1, "2": 2, "segundo": 2, "3": 3, "terceiro": 3, "último": 3, "ultimo": 3}


def _piso(alvo, antes):
    a = alvo.strip()
    m = re.match(r"(?:o\s+)?(1|2|3|primeiro|segundo|terceiro|[úu]ltimo)º?\s+ano(\s+do\s+ensino\s+m[ée]dio)?\b", a)
    if m and (m.group(2) or re.search(r"m[ée]dio\s*(incompleto)?\s*$", antes.strip(" (,"))):
        return 3 + _ORD[m.group(1)]          # cursando o 1º ano do médio = terminou o fundamental (nível 4)
    if re.match(r"(?:o\s+)?ensino\s+m[ée]dio\b", a):
        return 4
    if re.match(r"(?:o\s+)?ensino\s+superior\s*(?:$|\be\b)", a):
        return 7
    if re.match(r"(?:o\s+)?ensino\s+fundamental\s+(?:2|ii)\b", a):
        return 2
    m = re.match(r"(?:o\s+)?([6-9])º?\s+ano\s+do\s+ensino\s+fundamental", a)
    if m:
        return {6: 2, 7: 2, 8: 3, 9: 3}[int(m.group(1))]
    return None


def escolaridade(texto):
    """Nível mínimo (0..8), 'confira' quando fala do assunto sem clareza, None quando não fala."""
    t = (texto or "").lower().replace("°", "º").replace("ª", "º")
    t = re.sub(r"\s+", " ", t)
    # «não ter concluído o ensino fundamental» (EJA) é o contrário de um mínimo: tira-se a frase negada antes de ler
    # (7/12/2026: a EJA de São Paulo aparecia a exigir o fundamental completo a quem não o tem)
    t = re.sub(r"\b(n[ãa]o|sem)\s+(ter\s+|tenha[m]?\s+|possuir\s+|possua[m]?\s+)?(conclu[íi]do|concluiu|conclu[íi]ram|terminado|terminou|completado|completou)"
               r"\b[^;,.]*?(fundamental|m[ée]dio|superior)(\s+(completo|incompleto))?", " ", t)
    t = re.sub(r"\bn[ãa]o\s+(alfabetizad[oa]s?|sabe[m]?\s+ler)", " ", t)
    # 28/12/2026 (aprovado pelo responsável, testado na base inteira):
    # «idade igual ou superior a 18 anos» fala de idade, não de ensino superior (Senar EAD caía em «confira»)
    t = re.sub(r"\bsuperior(?:es)?\s+a\s+\d+", " ", t)
    # «ter concluído o Nível Fundamental» (SENAI São Paulo) é o mesmo que «ensino fundamental»
    t = re.sub(r"\bn[íi]vel\s+(fundamental|m[ée]dio)\b", r"ensino \1", t)
    # «ter, pelo menos, o ensino médio incompleto» (Senac São Paulo): piso claro, como o «pelo menos cursando» de 7/12.
    # Médio incompleto = terminou o fundamental (4); fundamental 2 incompleto = terminou o 5.º ano (2). O fundamental 1
    # incompleto e o «fundamental incompleto» sem número continuam «confira».
    m = _MINIMO.search(t)
    if m and not _PISO.search(t):
        resto = _MINIMO.sub(" ; ", t)
        return (4 if m.group(1).startswith("m") else 2) if escolaridade(resto) is None else "confira"
    pisos = []
    for m in list(_PISO.finditer(t)):
        nivel = _piso(m.group("alvo"), t[:m.start()])
        if nivel is None:
            return "confira"
        pisos.append(nivel)
    if pisos:
        resto = _PISO.sub(" ; ", t)
        resto = re.sub(r"ensino\s+m[ée]dio\s+incompleto\s*;?", " ", resto)   # «ensino médio incompleto (cursando no mínimo o 2º ano)»
        resto = re.sub(r"\bescolaridade(\s+m[íi]nima)?\s*:", " ", resto)       # só o rótulo «Escolaridade:»
        # se o resto do texto fala de outra escolaridade (ex.: um edital com vários cursos, cada um com a sua), fica «confira»
        if escolaridade(resto) is None:
            return max(pisos)
        return "confira"
    if not re.search(r"escolar|fundamental|m[ée]dio|alfabetiz|superior|gradua|\bº?\s*ano\b", t):
        return None
    if re.search(r"cursando|matriculad|estar estudando|frequentando", t):
        return "confira"
    if re.search(r"superior completo|gradua[çc][ãa]o completa|curso superior completo", t):
        return 8
    if re.search(r"m[ée]dio completo|conclu[íi]do o ensino m[ée]dio|conclus[ãa]o do ensino m[ée]dio|terminado o ensino m[ée]dio", t):
        return 7
    if re.search(r"1º? ao 5º? ano|anos iniciais", t):  # «Ensino Fundamental completo (1º ao 5º ano)» = 5º ano
        return 2
    if re.search(r"m[ée]dio incompleto|\b[12]º? ano do ensino m[ée]dio|fundamental incompleto|\b[68]º? ano", t):
        return "confira"
    if re.search(r"fundamental completo|conclu[íi]do o ensino fundamental|conclus[ãa]o do ensino fundamental|\b9º? ano", t):
        return 4
    if re.search(r"\b7º? ano", t):
        return 3
    if re.search(r"\b5º? ano", t):
        return 2
    if re.search(r"alfabetizad|saber ler e escrever|sabe ler e escrever", t):
        return 1
    return "confira"


def renda(texto):
    """Renda máxima por pessoa em salários mínimos; 'confira' quando fala de renda sem clareza; None quando não fala."""
    t = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", (texto or "").lower()))  # «02 (dois) salários»
    if not re.search(r"renda|sal[áa]rio", t):
        return None
    por_pessoa = re.search(r"por pessoa|per capita|por membro|por integrante", t)
    m = re.search(r"(?:at[ée]|inferior a|n[ãa]o superior a|igual ou inferior a|de at[ée]|n[ãa]o ultrapass\w+(?: a| o valor de)?)\s+(meio|uma?|duas?|dois|tr[êe]s|quatro|\d+(?:[.,]\d+)?)"
                  r"\s*(?:\([^)]*\)\s*)?sal[áa]rios?[\s-]+m[íi]nimos?", t)
    if not m:
        m = re.search(r"\b(meio|uma?|duas?|dois|tr[êe]s|\d+(?:[.,]\d+)?)\s*(?:\([^)]*\)\s*)?sal[áa]rios?[\s-]+m[íi]nimos?\s+(?:per capita|por pessoa)", t)
    v = _n(m.group(1)) if m else None
    if v is None or not por_pessoa or not (0.25 <= v <= 5):
        return "confira"
    return v


def turnos(textos):
    """Conjunto de turnos («m», «t», «n») escritos de forma clara (palavra ou horário de início)."""
    out = set()
    for t in textos:
        t = (t or "").lower()
        if "manh" in t:
            out.add("m")
        if "tarde" in t:
            out.add("t")
        if "noite" in t or "noturno" in t:
            out.add("n")
        for h in re.findall(r"\b(\d{1,2})\s*(?:h|:)\s*\d{0,2}\s*(?:às|as|a|-|–)\s*\d{1,2}\s*(?:h|:)", t):
            h = int(h)
            out.add("m" if h < 12 else "t" if h < 18 else "n")
    return out


def resumo(c):
    turmas = c.get("turmas") or []
    textos_req = [c.get("requisitos") or ""]
    out = {}

    # idade: campos das turmas e do curso; texto dos requisitos
    mins, maxs = [], []
    for v in [c.get("idade_minima")] + [t.get("idade_minima") for t in turmas]:
        try:
            if v not in (None, "", 0):
                mins.append(int(v))
        except (TypeError, ValueError):
            pass
    for v in [c.get("idade_maxima")]:
        try:
            if v not in (None, "", 0):
                maxs.append(int(v))
        except (TypeError, ValueError):
            pass
    a, b = idades(" ; ".join(textos_req))
    if a:
        mins.append(a)
    if b:
        maxs.append(b)
    if mins:
        out["i"] = min(mins)
    if maxs:
        out["x"] = max(maxs)

    # escolaridade: a mais baixa entre as turmas; se alguma não for clara, «confira»
    fontes = [t["escolaridade"] for t in turmas if t.get("escolaridade")]
    if not fontes and c.get("escolaridade"):
        fontes = [c["escolaridade"]]
    if not fontes:
        fontes = textos_req
    niveis = [escolaridade(x) for x in fontes]
    niveis = [x for x in niveis if x is not None]
    if niveis:
        if "confira" in niveis:
            out["ec"] = 1
        num = [x for x in niveis if x != "confira"]
        if num and "confira" not in niveis:
            out["e"] = min(num)

    # renda
    r = renda(c.get("renda") or "") if c.get("renda") else renda(" ; ".join(textos_req))
    if r == "confira":
        out["rc"] = 1
    elif r is not None:
        out["r"] = r

    # CadÚnico exigido; só para quem trabalha no campo
    exc = (c.get("exclusivo_para") or "").lower()
    txt = " ; ".join(textos_req + [exc]).lower()
    if re.search(r"(?:inscri\w*|cadastrad\w*|estar|ter|possuir)\s+(?:no|o|n[oa] )?\s*(?:cad[úu]nico|cadastro [úu]nico)", txt) \
            or re.search(r"cad[úu]nico|cadastro [úu]nico", exc):
        out["cad"] = 1
    if re.search(r"rura(?:l|is)|produtor|agricultor|trabalhadores do campo|do campo\b", exc):
        out["rur"] = 1

    # turnos: das turmas (horário) e do curso
    tt = turnos([c.get("turnos") if isinstance(c.get("turnos"), str) else " ".join(c.get("turnos") or [])])
    sem = 0
    for t in turmas:
        x = turnos([t.get("horario") or ""])
        if x:
            tt |= x
        else:
            sem += 1
    if tt:
        out["t"] = "".join(k for k in "mtn" if k in tt)
        if sem:
            out["tp"] = 1

    if c.get("ajuda"):
        out["aj"] = re.sub(r"\s*;;\s*", "; ", str(c["ajuda"]))[:160]
    return out
