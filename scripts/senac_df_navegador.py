"""Turmas com bolsa de 100% do Senac DF (Programa Senac de Gratuidade), da oferta do trimestre em PDF, lida no Chrome.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê (5/12/2026): Brasília, a 3.ª maior cidade do país, tinha 2 cursos presenciais no site (regra T27). O site do
Senac DF recusa o GitHub («AFD - WAF Block»), mas abre no Chrome com IP do Brasil. O extrator
scripts/navegador/senac_df.js corre numa página de www.df.senac.br, lê a página /programa-de-bolsas/ (frases das regras e
o link «Ver as ofertas (PDF)»), lê o PDF com o leitor do repositório (T18) e grava estado/navegador/senac_df.txt:
«F|frase da página» e «L|linha do PDF». Este script interpreta o PDF:
- cronograma («Inscrições das Bolsas 17 de novembro a 10 de janeiro de 2027»; o PDF separa dígitos com espaços);
- blocos por unidade («CEP Responsável» … «Endereço» …) com as turmas «Nome C.H. Vagas Início Término Turno»;
- «DESCRIÇÃO DOS CURSOS OFERTADOS»: idade mínima, escolaridade e «Requisito/Conhecimento específico» de cada curso.

Regras:
- todas as unidades ficam no município de Brasília (as regiões administrativas não são municípios, M14); a região vai
  para a unidade («Senac Ceilândia»);
- inscrição pela plataforma do Senac DF, por ordem de inscrição, até ao fim do período do cronograma; depois disso as
  turmas ficam «Encerrada» (as vagas remanescentes do PDF são uma segunda chamada e vão nas informações);
- fora: cursos que exigem ser estudante ou profissional da área (regra de 23/11/2026: «ter cursado ou estar cursando»,
  «ter concluído o curso», certificado, diploma ou declaração de trabalho); conhecimentos (informática básica, costura
  básica) ficam nos requisitos;
- sem a frase da gratuidade na leitura, nada se publica; leitura com mais de MAX_DIAS dias abre uma pendência.
"""
import collections
import datetime
import os
import re
import sys
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "senac_df.txt")
MAX_DIAS = 45  # a oferta só muda de trimestre em trimestre; a situação das turmas vem das datas
PROGRAMA = "https://www.df.senac.br/programa-de-bolsas/"
PLATAFORMA = "https://sistemas.df.senac.br/"
ENTIDADE = "Senac Distrito Federal (Programa Senac de Gratuidade)"
FRASE_GRATUIDADE = ("As bolsas de 100% são oferecidas para pessoas de baixa renda, seguindo as regras do Programa Senac de "
                    "Gratuidade e a ordem de inscrição.")
FRASE_RENDA = "Sem taxa de matrícula, para quem tem renda familiar mensal de até 2 salários-mínimos federais por pessoa."
FRASE_ORDEM = ("O envio da inscrição não garante a bolsa, pois as vagas são limitadas e preenchidas por ordem de "
               "inscrição.")
FRASE_PRESENCIAL = "Os cursos são presenciais."
REQUISITO_RENDA = "Renda familiar de até 2 salários mínimos por pessoa"
MESES = {m: i for i, m in enumerate(["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
                                     "setembro", "outubro", "novembro", "dezembro"], 1)}
# regiões administrativas com unidade do Senac DF (nome sem espaços nem acentos, em maiúsculas → nome)
REGIOES = {"BRAZLANDIA": "Brazlândia", "CANDANGOLANDIA": "Candangolândia", "CEILANDIA": "Ceilândia", "GAMA": "Gama",
           "GUARA": "Guará", "NUCLEOBANDEIRANTE": "Núcleo Bandeirante", "PARANOA": "Paranoá", "PLANALTINA": "Planaltina",
           "RECANTODASEMAS": "Recanto das Emas", "RIACHOFUNDO": "Riacho Fundo", "SAMAMBAIA": "Samambaia",
           "SANTAMARIA": "Santa Maria", "SAOSEBASTIAO": "São Sebastião", "SOBRADINHO": "Sobradinho",
           "TAGUATINGA": "Taguatinga", "AGUASCLARAS": "Águas Claras", "ITAPOA": "Itapoã", "ESTRUTURAL": "Estrutural",
           "LAGONORTE": "Lago Norte", "LAGOSUL": "Lago Sul", "CRUZEIRO": "Cruzeiro", "SUDOESTE": "Sudoeste"}
CABECALHO = re.compile(r"^(?:=== página \d+ ===|EDITAL DE BOLSAS SENAC|OFERTAS \d|Página \d+ de \d+|Nome do C ?urso|"
                       r"N[º°] de$|Vagas$|Data de(?: Início)?$|Início$|Término$|Horário$|Turno$)")
_AREA = re.compile(r"cursad[oa] ou estar cursando|ter conclu[íi]do o curso|certifica[çd][ãa]o de|certificado de conclus|"
                   r"diploma de|declara[çc][ãa]o de trabalho|experi[êe]ncia|^atuar (?:em|na|no|como)|habilita[çc][ãa]o (?:t[ée]cnica|profissional)",
                   re.I)
_DIAS = re.compile(r"^(?:SEG|TER|QUA|QUI|SEX|S[ÁA]B|E|A|,)+$")
_TURMA = re.compile(r"(?P<nome>\S.*?)\s+(?P<ch>\d{2,4})\s+(?P<vagas>\d{1,3})\s+(?P<ini>\d{2}/\d{2}/\d{4})\s+"
                    r"(?P<fim>\d{2}/\d{2}/\d{4})(?:\s+(?P<turno>Matutino|Vespertino|Noturno|Integral))?")


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def chave_nome(s):
    return re.sub(r"[^a-z0-9]", "", sem_acento(s).lower())


def juntar_digitos(s):
    """O PDF separa dígitos («1 0 de janeiro de 202 7», «1 6 0h»)."""
    return re.sub(r"(?<=\d) (?=\d)", "", s)


def juntar_datas(s):
    """O PDF também parte datas («1 6 /02/2027 15 /0 4 /2027»): volta a juntá-las, só dentro de cada data."""
    return re.sub(r"\d ?\d ?/ ?\d ?\d ?/ ?\d ?\d ?\d ?\d", lambda m: m.group(0).replace(" ", ""), s)


def emendar(s):
    """O PDF parte palavras: «M édio», «T écnico», «T er», «Ensin o». Junta uma maiúscula solta (que não é palavra) à
    palavra seguinte."""
    return re.sub(r"\b([BCDFGHJKLMNPQRSTVWXYZ]) (?=[a-zà-ú])", r"\1", s)


def iso(d):
    return f"{d[6:10]}-{d[3:5]}-{d[0:2]}"


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def separar_dias(nome):
    """«Informática Windows e Office Fundamental – SEG QUA E SEX» → (nome, «SEG QUA E SEX»); também «… – TER – QUI E SEX»."""
    m = re.match(r"^(.*?)\s*[–-]\s*([A-ZÁ ,–-]+)$", nome)
    if m:
        dias = re.sub(r"\s*[–-]\s*", ", ", m.group(2).strip(" –-"))
        if _DIAS.match(dias.replace(" ", "")):
            return m.group(1).strip(), re.sub(r"\s+", " ", dias).strip()
    return nome.strip(), ""


def ler():
    if not os.path.exists(FICHEIRO):
        return None
    dia, pdf, frases, linhas = "", "", [], []
    for linha in open(FICHEIRO, encoding="utf-8").read().splitlines():
        if linha.startswith("#LIDO|"):
            p = linha.split("|")
            dia = p[1] if len(p) > 1 else ""
            m = re.search(r"pdf=(\S+)", linha)
            pdf = m.group(1) if m else ""
        elif linha.startswith("F|"):
            frases.append(linha[2:])
        elif linha.startswith("L|"):
            linhas.append(linha[2:].strip())
    return dia, pdf, "\n".join(frases), linhas


def cronograma(linhas):
    """Período de inscrição e vagas remanescentes do cronograma do PDF.
    19/12/2026: desde a V.6 (15/12/2026) o PDF escreve o ano também na data de início («17 de novembro de 2026 a 10 de
    janeiro de 2027») e chama «Início da convocação para vagas remanescentes» ao que era «Abertura de Vagas
    Remanescentes». As duas formas valem; os nomes comparam-se sem espaços, porque o PDF parte palavras («v agas»)."""
    out = {}
    for l in linhas[:60]:
        s = juntar_digitos(l)
        m = re.search(r"Inscrições das Bolsas (\d{1,2}) de (\w+)(?: de (\d{4}))? a (\d{1,2}) de (\w+) de (\d{4})", s)
        if m:
            ano = int(m.group(6))
            mi, mf = MESES.get(m.group(2).lower()), MESES.get(m.group(5).lower())
            if mi and mf:
                ai = int(m.group(3)) if m.group(3) else ano - 1 if mi > mf else ano
                out["inicio"] = f"{ai}-{mi:02d}-{int(m.group(1)):02d}"
                out["fim"] = f"{ano}-{mf:02d}-{int(m.group(4)):02d}"
        m = re.search(r"(\d{1,2}) de (\w+) de (\d{4})", s)
        if m and MESES.get(m.group(2).lower()) and re.match(
                r"(?:aberturade|iniciodaconvocacaopara)vagasremanescentes", chave_nome(s[:m.start()])):
            out["remanescentes"] = f"{m.group(3)}-{MESES[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    return out


def regiao_de(texto):
    k = re.sub(r"[^A-Z]", "", sem_acento(texto).upper())
    if k.startswith("PLANOPILOTO"):
        return "Plano Piloto"
    for r, nome in REGIOES.items():
        if r in k:
            return nome
    # 19/12/2026: endereços do Plano Piloto sem o título por perto («SCS Q.07 … Asa Sul»: a V.6 repete um bloco sem título)
    if k.startswith("SCS") or "ASASUL" in k or "ASANORTE" in k:
        return "Plano Piloto"
    return ""


def turmas_por_unidade(linhas):
    """Lista de turmas {regiao, endereco, nome, dias, ch, vagas, ini, fim, turno}."""
    fim = next((i for i, l in enumerate(linhas) if l.startswith("DESCRIÇÃO DOS CURSOS")), len(linhas))
    paginas, atual = [], None
    for l in linhas[:fim]:
        if l.startswith("=== página"):
            atual = {"titulos": [], "blocos": []}
            paginas.append(atual)
            continue
        if atual is None:
            continue
        k = re.sub(r"[^A-Z]", "", sem_acento(l).upper())
        maiusculas = l == l.upper() and len(k) >= 4
        if l.upper().startswith("PLANO PILOTO") or (maiusculas and k in REGIOES):
            atual["titulos"].append(regiao_de(l))
            continue
        if l.startswith("CEP Responsável"):
            atual["blocos"].append({"endereco": "", "linhas": [], "regiao": ""})
            continue
        if not atual["blocos"]:
            # turmas que continuam da página anterior
            anterior = next((p["blocos"][-1] for p in reversed(paginas[:-1]) if p["blocos"]), None)
            if anterior is None:
                continue
            atual["blocos"].append({"endereco": anterior["endereco"], "linhas": [], "regiao": anterior["regiao"] or "?",
                                    "continua": anterior})
        b = atual["blocos"][-1]
        if re.match(r"^Endereço\s*:", l):
            b["endereco"] = re.sub(r"^Endereço\s*:\s*", "", l)
        elif re.match(r"^(Telefone|E - mail|E-mail)", l) or CABECALHO.match(l):
            continue
        else:
            b["linhas"].append(l)
    # região de cada bloco: pelo endereço; os que sobram ficam com os títulos da página que sobram, pela ordem
    for p in paginas:
        livres = list(p["titulos"])
        for b in p["blocos"]:
            if b.get("continua"):
                continue
            r = regiao_de(b["endereco"])
            if r and r in livres:
                b["regiao"] = r
                livres.remove(r)
            elif r:
                b["regiao"] = r
        for b in p["blocos"]:
            if not b["regiao"] and livres:
                b["regiao"] = livres.pop(0)
        for b in p["blocos"]:
            if b.get("continua"):
                b["regiao"] = b["continua"]["regiao"]
    turmas = []
    for p in paginas:
        for b in p["blocos"]:
            texto = juntar_datas(" ".join(b["linhas"]))
            for m in _TURMA.finditer(texto):
                nome, dias = separar_dias(re.sub(r"\s+", " ", m.group("nome")))
                turmas.append({"regiao": b["regiao"], "endereco": b["endereco"], "nome": nome, "dias": dias,
                               "ch": m.group("ch"), "vagas": m.group("vagas"), "ini": iso(m.group("ini")),
                               "fim": iso(m.group("fim")), "turno": m.group("turno") or ""})
    return turmas


def descricoes(linhas):
    """{chave do nome: {nome, idade, escolaridade, conhecimento}} da secção «DESCRIÇÃO DOS CURSOS OFERTADOS»."""
    ini = next((i for i, l in enumerate(linhas) if l.startswith("DESCRIÇÃO DOS CURSOS")), None)
    if ini is None:
        return {}
    limpas = [l for l in linhas[ini + 1:] if not CABECALHO.match(l) and not l.startswith("Página ")]
    texto = "\n".join(limpas)
    out = {}
    for parte in re.split(r"N[º°]\s*Curso/Carga Hor[áa]ria\s+Descrição do Curso", texto):
        ls = [x for x in parte.split("\n") if x.strip()]
        while ls and re.match(r"^(Requisito de|Acesso/Escolaridade)$", ls[0]):
            ls.pop(0)
        if not ls or not re.match(r"^\d{1,3}$", juntar_digitos(ls[0])):
            continue
        ls.pop(0)
        nome = []
        while ls and not re.match(r"^\d[\d ]*\s?h\.?$", juntar_digitos(ls[0]).strip()):
            nome.append(ls.pop(0))
            if len(nome) > 6:
                break
        if not ls:
            continue
        resto = " ".join(ls[1:])
        resto = re.sub(r"(?<!•)\s(Requisito/Conhecimento)", r" • \1", resto)
        balas = [re.sub(r"\s+", " ", b).strip(" ;.") for b in resto.split("•")[1:]]
        d = {"nome": re.sub(r"\s+", " ", " ".join(nome)).strip(), "idade": "", "escolaridade": "", "conhecimento": ""}
        for b in balas:
            bj = juntar_digitos(b)
            if re.match(r"^Idade", bj, re.I):
                m = re.search(r"(\d{2})", bj)
                d["idade"] = m.group(1) if m else ""
            elif re.match(r"^Escolaridade", b, re.I):
                d["escolaridade"] = emendar(re.sub(r"^Escolaridade\s*:\s*", "", b, flags=re.I))
            elif re.match(r"^Requisito", b, re.I):
                d["conhecimento"] = emendar(re.sub(r"^Requisito/Conhecimento\s+espec[íi]fico\s*:\s*", "", b, flags=re.I))
        out[chave_nome(d["nome"])] = d
    return out


_PEQUENAS = {"de", "da", "do", "das", "dos", "e", "em", "para", "o", "a", "no", "na", "com"}


def palavras(s):
    return {w for w in re.findall(r"[a-z0-9]+", sem_acento(s).lower()) if w not in _PEQUENAS}


def achar_descricao(nome, desc):
    """O nome da turma e o da descrição nem sempre batem («Camareira(O) em…» / «Camareira em…», «Sommelier: vinhos» /
    «Sommelier de Vinhos»): exato, depois um contido no outro, depois as palavras em comum."""
    k = chave_nome(nome)
    if k in desc:
        return desc[k]
    for kd, d in desc.items():
        if len(kd) >= 8 and (kd in k or k in kd):
            return d
    pn, melhor, nota = palavras(nome), None, 0.0
    for d in desc.values():
        pd = palavras(d["nome"])
        if pn and pd:
            j = len(pn & pd) / len(pn | pd)
            if j > nota:
                melhor, nota = d, j
    return melhor if nota >= 0.6 else {}


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    lido = ler()
    if lido is None:
        print("Senac DF: ainda não há leitura do Chrome (estado/navegador/senac_df.txt).")
        return 0
    dia, pdf, frases, linhas = lido
    try:
        idade_leitura = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(dia)).days
    except ValueError:
        idade_leitura = 999
    crono = cronograma(linhas)
    gratuito = citacao_valida(FRASE_GRATUIDADE, frases)
    renda = citacao_valida(FRASE_RENDA, frases)
    ordem = citacao_valida(FRASE_ORDEM, frases)
    presencial = citacao_valida(FRASE_PRESENCIAL, frases)
    turmas = turmas_por_unidade(linhas)
    desc = descricoes(linhas)
    print(f"Senac DF: leitura de {dia} ({idade_leitura} dias), {len(turmas)} turmas no PDF, {len(desc)} descrições; "
          f"inscrições {br(crono.get('inicio', ''))} a {br(crono.get('fim', ''))}; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'}; renda {'sim' if renda else 'não'}; ordem {'sim' if ordem else 'não'}.")
    if idade_leitura > MAX_DIAS:
        registar_pendencia(base, f"Senac DF (bolsas do PSG): a leitura no Chrome está atrasada (última: {dia or '?'}).",
                           "Ler de novo a oferta do trimestre com scripts/navegador/senac_df.js.", PROGRAMA, origem="senac_df_navegador.py")
    if not gratuito:
        registar_pendencia(base, "Senac DF (bolsas do PSG): a frase das bolsas de 100% não apareceu na leitura do Chrome.",
                           "Se o programa continua gratuito para baixa renda.", PROGRAMA, origem="senac_df_navegador.py")
    if not crono.get("fim"):
        registar_pendencia(base, "Senac DF (bolsas do PSG): não achei o período de inscrição no cronograma do PDF.",
                           "O cronograma da oferta do trimestre.", pdf or PROGRAMA, origem="senac_df_navegador.py")
    if not crono.get("fim") or not turmas:
        # T34: sem prazo ou sem turmas, a leitura falhou; não se encerra nada (a 16/12/2026, sem prazo, as 70 saíram do site)
        if not turmas:
            registar_pendencia(base, "Senac DF (bolsas do PSG): a leitura do PDF não deu nenhuma turma.",
                               "Se o PDF da oferta mudou de formato.", pdf or PROGRAMA, origem="senac_df_navegador.py")
        base.guardar()
        print("Senac DF: leitura sem prazo ou sem turmas; nada foi alterado na base (T34).")
        return 0
    sem_regiao = sorted({t["endereco"][:60] for t in turmas if not t["regiao"] or t["regiao"] == "?"})
    if sem_regiao:
        print("  ! unidades sem região: " + "; ".join(sem_regiao))
    # nome de cada curso: a grafia mais frequente (o PDF parte palavras ao acaso: «Windo ws», «F undamental»)
    grafias = collections.defaultdict(collections.Counter)
    for t in turmas:
        grafias[chave_nome(t["nome"])][t["nome"]] += 1
    for k, d in desc.items():
        grafias[k][d["nome"]] += 0
    nome_de = {k: c.most_common(1)[0][0] for k, c in grafias.items()}
    prazo = crono.get("fim", "")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(PROGRAMA)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        k = chave_nome(r.get("Título", ""))
        if r.get("Estado") == "Oculto":
            ocultos.add(k)
        else:
            cursos.setdefault(k, r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(PROGRAMA)}
    novas, alteracoes, historico, cursos_novos, vistos, fora = [], [], [], [], set(), {}
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    para_criar = gratuito and idade_leitura <= MAX_DIAS
    for t in turmas:
        k = chave_nome(t["nome"])
        nome = nome_de.get(k, t["nome"])
        d = achar_descricao(nome, desc)
        if k in ocultos:
            continue
        exige = _AREA.search(d.get("conhecimento", "")) or _AREA.search(d.get("escolaridade", ""))
        if exige:
            fora[nome] = d.get("conhecimento") or d.get("escolaridade")
            continue
        link = f"{PROGRAMA}#t-{id_turma('|'.join([k, t['regiao'], t['ini'], t['fim'], t['turno'], t['dias'], t['vagas'], t['ch']]))[2:]}"
        if link in vistos:
            continue
        vistos.add(link)
        aberta = bool(prazo) and hoje <= prazo and t["ini"] > hoje
        situacao = "Aberta" if aberta else "Encerrada"
        problemas = []
        if not t["regiao"] or t["regiao"] == "?":
            problemas.append("a unidade não tem região reconhecida")
        if not d:
            problemas.append("o curso não está na descrição dos cursos do PDF (sem requisitos)")
        unidade = f"Senac {t['regiao']}" if t["regiao"] and t["regiao"] != "?" else "Senac DF"
        horario = t["turno"] + (f" ({t['dias']})" if t["dias"] else "")
        requisitos_txt = "; ".join(x for x in [f"idade mínima: {d['idade']} anos" if d.get("idade") else "",
                                               f"escolaridade: {d['escolaridade']}" if d.get("escolaridade") else "",
                                               f"conhecimento: {d['conhecimento']}" if d.get("conhecimento") else ""] if x)
        campos = {
            "Título na fonte": t["nome"], "Unidade na fonte": unidade, "Unidade": "", "Cidade": "Brasília",
            "Link de matrícula": PLATAFORMA, "Início": t["ini"], "Fim": t["fim"], "Horário": horario,
            "Dias": t["dias"], "Carga horária": t["ch"], "Vagas": t["vagas"], "Prazo de inscrição": prazo,
            "Idade mínima": d.get("idade", ""), "Escolaridade": d.get("escolaridade", "")[:400], "Documentos": "",
            "Mais informações": (f"{unidade} ({t['endereco']}). {t['ch']} horas, {t['vagas']} vagas com bolsa de 100%, "
                                 f"de {br(t['ini'])} a {br(t['fim'])}, turno {t['turno'].lower() or '—'}"
                                 + (f", {t['dias']}" if t["dias"] else "") + ". "
                                 f"Inscrição na plataforma do Senac DF de {br(crono.get('inicio', ''))} a {br(prazo)}, por "
                                 "ordem de inscrição; encontro preparatório obrigatório antes das aulas."
                                 + (f" Vagas remanescentes a partir de {br(crono['remanescentes'])}." if crono.get("remanescentes") else "")
                                 + (f" Requisitos: {requisitos_txt}." if requisitos_txt else ""))[:1000],
            "Local na fonte": t["regiao"], "Modo de inscrição": "online", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Oferta de bolsas do trimestre do Senac DF ({pdf}), {unidade}: «{t['nome']} {t['ch']} "
                          f"{t['vagas']} {br(t['ini'])} {br(t['fim'])} {t['turno']}»; cronograma: inscrições de "
                          f"{br(crono.get('inicio', ''))} a {br(prazo)}" + (f"; requisitos: «{requisitos_txt}»" if requisitos_txt else ""))[:1500],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (turma da oferta oficial de bolsas de 100%, com datas, vagas e requisitos no PDF).",
        }
        ex = existentes.get(link)
        if ex:
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            elif not problemas and ex.get("Estado") == "Rever" and not (ex.get("Notas") or "").strip():
                campos["Estado"] = "Publicado"
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
        elif situacao == "Aberta" and para_criar:
            curso = cursos.get(k)
            if not curso:
                reqs = "\n".join(x for x in [REQUISITO_RENDA if renda else "",
                                             f"Idade mínima: {d['idade']} anos" if d.get("idade") else "",
                                             f"Escolaridade: {d['escolaridade']}" if d.get("escolaridade") else "",
                                             d.get("conhecimento", "")] if x)
                novo = {
                    "ID": id_curso(PROGRAMA, nome), "Estado": "Novo", "Título": nome[:200], "Entidade": ENTIDADE,
                    "Link": PROGRAMA, "Local": "BR-DF", "Modalidade": "presencial", "País": "BR", "Região": "Distrito Federal",
                    "Cidade": "Brasília", "Descrição": "", "Origem da descrição": "", "Necessidades": necessidades("", nome),
                    "Perfis": "todos", "Condição de acesso": "", "Requisitos": reqs, "Certificado": "desconhecido",
                    "Inscrições até": prazo, "Início": "", "Duração": f"{t['ch']} horas", "Link verificado": "SIM",
                    "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas", "Notas": "",
                    "Como me inscrever": ("1. Abra a página do Programa de Bolsas do Senac DF e veja a oferta do trimestre (PDF).\n"
                                          "2. Faça o cadastro na plataforma do Senac DF (sistemas.df.senac.br) e envie RG, CPF e comprovante de residência.\n"
                                          "3. Escolha a turma e inscreva-se com o comprovante de escolaridade que o curso pede.\n"
                                          "4. A vaga é por ordem de inscrição: acompanhe o resultado na plataforma e vá ao encontro preparatório obrigatório."),
                    "Nota da verificação": f"{hoje}: curso criado a partir da oferta oficial de bolsas do Senac DF (leitura no Chrome).",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                    "Idade mínima": d.get("idade", ""), "Escolaridade mínima": d.get("escolaridade", "")[:200],
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({PROGRAMA})" if gratuito else "",
                        f"renda: «{FRASE_RENDA}» ({PROGRAMA})" if renda else "",
                        f"vagas: «{FRASE_ORDEM}» ({PROGRAMA})" if ordem else "",
                        f"data: «Inscrições das Bolsas … a {br(prazo)}» ({pdf})" if prazo else "",
                        f"idade: «Idade mínima: {d['idade']} anos» ({pdf})" if d.get("idade") else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "renda" if renda else "",
                                                                "vagas" if ordem else "", "data" if prazo else "",
                                                                "idade" if d.get("idade") else ""] if x),
                    "Renda máxima": REQUISITO_RENDA if renda else "",
                    "O que falta confirmar": "" if gratuito else "A leitura não trouxe a frase da gratuidade.",
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)
    for nome, req in sorted(fora.items()):
        print(f"  - fora (exige ser da área): {nome[:50]} — «{req[:90]}»")
    # turmas que saíram da oferta (outro trimestre): encerram
    if idade_leitura <= MAX_DIAS:
        for link, t in existentes.items():
            if link not in vistos and t.get("Situação") != "Encerrada":
                alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                                 "Notas": "Saiu da oferta de bolsas do trimestre do Senac DF."}))
                estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas"
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma aberta da oferta oficial de bolsas de 100% do Senac DF, aprovada na auditoria."
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        n_abertas = por_curso.get(r["ID"].strip(), []).count("Aberta")
        campos = {}
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        nova = "Aberto" if n_abertas else "Encerrado"
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        if n_abertas:
            campos.update({"Última verificação": hoje, "Inscrições até": prazo})
        if campos:
            alteracoes_cursos.append((r["_linha"], campos))
    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    if historico and HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    regioes = collections.Counter(t["regiao"] for t in turmas)
    print(f"Senac DF: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); turmas por região: "
          + ", ".join(f"{r} {n}" for r, n in regioes.most_common()) + (f"; presencial {'conferido' if presencial else 'não'}."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
