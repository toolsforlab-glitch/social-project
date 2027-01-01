"""SEEDF (Secretaria de Educação do DF): cursos técnicos e de qualificação profissional do 1.º semestre de 2027 (31/12/2026).

O Edital n.º 48/2026 (DODF de 11/12/2026) e a retificação, Edital n.º 49/2026 (DODF de 17/12/2026), estão em PDF no
site da SEEDF, que o GitHub não abre; foram lidos no Chrome com scripts/navegador/ler_pdf_xy.js (posição de cada texto,
porque as colunas Matutino/Vespertino/Noturno têm células vazias). A transcrição bruta está em
estado/seedf_edital48_bruto.txt (soma de verificação 350826043) e a lista já corrigida pelo Edital 49 em
estado/seedf_ept_2027_1.txt: uma linha por curso e escola. Este passo cria:
- uma organização por escola (aba Organizações, estado «Novo»; a verificação das organizações publica-a quando o
  endereço bate com o quadro do item 1.1 do edital, cópia em estado/navegador/paginas/seedf_edital48_quadro_1_1.txt);
- um curso por linha da lista (M8), «Por abrir» até 11/01/2027 (inscrições de 11 a 17/01/2027, só pelo site da SEEDF),
  com as vagas por turno na descrição, os requisitos como o edital os escreve e «matricula: <organização>» em «Onde se
  inscrever» (a inscrição é pela internet; a matrícula, na secretaria da escola);
- e esconde o cartão geral C-eba6f1e5 (M8: quando os cursos entram um a um, o cartão geral fica Oculto).
Ficam fora os cursos da Escola de Música de Brasília com teste prático (E3); entram os três da EMB por sorteio.
Os cursos sem turmas passam a «Aberto» sozinhos no dia da abertura (construir_site.situacao_do_curso).
Idempotente: não repete IDs nem organizações (pelo nome). ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os
import re

from base import Base

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado")
LISTA = os.path.join(PASTA, "seedf_ept_2027_1.txt")
HOJE = "2026-12-31"
ABERTURA, PRAZO = "2027-01-11", "2027-01-17"
NOTICIA = ("https://www.educacao.df.gov.br/w/rede-publica-do-df-abre-inscricoes-em-janeiro-para-cursos-tecnicos-e-de-"
           "qualificacao-profissional-1")
EDITAL48 = "https://www.educacao.df.gov.br/documents/d/seedf/edital-n-48-ept-11dezembro2026-1-1-pdf"
EDITAL49 = "https://www.educacao.df.gov.br/documents/d/seedf/edital-ept-17dez-retificado-pdf"
ENTIDADE = "Secretaria de Educação do Distrito Federal (SEEDF)"
CARTAO_GERAL = "C-eba6f1e5"

# código: (nome completo, sigla, nome curto no título, região administrativa, endereço do quadro 1.1 do Edital 48)
ESCOLAS = {
    "E0": ("Centro de Educação Profissional – Escola Técnica Deputado Juarezão", "CEP – ETDJ",
           "Escola Técnica Deputado Juarezão (Brazlândia)", "Brazlândia", "Quadra 34 AE 34 Vila São José – Brazlândia"),
    "E1": ("Centro de Educação Profissional – Escola Técnica de Ceilândia", "CEP – ETC",
           "Escola Técnica de Ceilândia", "Ceilândia", "EQNN 14, Área Especial SN – Ceilândia Sul"),
    "E2": ("Centro de Ensino Médio Integrado à Educação Profissional do Gama", "CEMI Gama",
           "CEMI Gama", "Gama", "SOE EQ 12/16, Ponte Alta Norte - Gama"),
    "E3": ("Centro de Educação Profissional – Escola Técnica do Guará Professora Teresa Ondina Maltese", "CEP – ETG",
           "Escola Técnica do Guará", "Guará", "EQ 17/19, Lote A – Guará II"),
    "E4": ("Centro de Educação Profissional – Escola Técnica Leste Sérgio Damaceno", "CEP – ETLSD",
           "Escola Técnica Leste Sérgio Damaceno (Paranoá)", "Paranoá",
           "Quadra 01 - Conjunto \"A\" – Área Especial 1 – RA VII - Paranoá"),
    "E5": ("Centro de Educação Profissional – Escola Técnica de Planaltina", "CEP – ETP",
           "Escola Técnica de Planaltina", "Planaltina", "Entre Avenidas Contorno e Independência, SN – Planaltina"),
    "E6": ("Centro Educacional Stella dos Cherubins Guimarães Trois", "CED Stella",
           "CED Stella dos Cherubins (Planaltina)", "Planaltina",
           "Rua Hugo Lobo, S/N, Setor Sul, Setor Tradicional - Planaltina"),
    "E7": ("Centro de Educação Profissional – Escola Técnica de Santa Maria", "CEP – ETSM",
           "Escola Técnica de Santa Maria", "Santa Maria", "QR 119 – Conjunto A – Lote 01 – Santa Maria"),
    "E8": ("Centro Educacional 310 de Santa Maria", "CED 310 de Santa Maria",
           "CED 310 de Santa Maria", "Santa Maria", "QR 310 / CL 310 - Santa Maria"),
    "E9": ("Centro de Educação Profissional – Escola Técnica de Brasília", "CEP – ETB",
           "Escola Técnica de Brasília (Taguatinga)", "Taguatinga", "QS 07, Lotes 02/08, Avenida Águas Claras – Vila Areal"),
    "E10": ("Centro de Ensino Médio Integrado à Educação Profissional de Taguatinga", "CEMI Taguatinga",
            "CEMI Taguatinga", "Taguatinga", "EQNM 36/38, Área Especial S/N, Setor M Norte - Taguatinga"),
    "E11": ("Centro de Educação de Jovens e Adultos Asa Sul", "CESAS",
            "CESAS (Asa Sul)", "Brasília (Asa Sul)", "SGAS 602 – Asa Sul"),
    "E12": ("Centro Educacional 02 do Cruzeiro", "CED 02 do Cruzeiro",
            "CED 02 do Cruzeiro", "Cruzeiro", "SHCES 805, Lote 02, Área Especial SN – Cruzeiro Novo"),
    "E13": ("Escola de Música de Brasília", "EMB",
            "Escola de Música de Brasília", "Brasília (Asa Sul)", "SGA/Sul, Quadra 602, Projeção D, Parte A – Asa Sul"),
    "E14": ("Centro de Educação Profissional - Escola de Sabores Oscar", "CEP - ESO",
            "Escola de Sabores Oscar (Asa Sul)", "Brasília (Asa Sul)", "SGAS 907 - Asa Sul"),
    "E15": ("Centro de Ensino Médio Integrado à Educação Profissional do Cruzeiro", "CEMI Cruzeiro",
            "CEMI Cruzeiro", "Cruzeiro", "SRES, Área Especial - Cruzeiro Velho"),
}

FRASE_GRATIS = ("Edital oferece formação gratuita em diferentes áreas, com oportunidades em escolas técnicas e centros de "
                "ensino de várias regiões administrativas do DF")
FRASE_DATAS = ("As inscrições são gratuitas e deverão ser realizadas exclusivamente pelo site oficial da Secretaria de "
               "Educação do DF, entre os dias 11 e 17 de janeiro, das 8h do primeiro dia às 23h59 do último dia.")
FRASE_DATAS_49 = "Inscrições exclusivamente pelo site oficial da SEEDF 11 a 17/01/2027"
FRASE_SORTEIO = "Para a maioria dos cursos, a seleção será realizada por sorteio eletrônico e auditado"
FRASE_SORTEIO_EMB = ("Os Cursos de Qualificação Profissional em Instrumento Musical cujo ingresso ocorre por sorteio "
                     "eletrônico e auditado, via SEEDF")
FRASE_EMB_SEM_PROVA = "Para ingresso nos cursos que oferecem vagas para sorteio, não há necessidade de conhecimento musical prévio."
FRASE_EAD = "A oferta inclui formações presenciais e a distância (EaD), além de cursos integrados ao ensino médio."
FRASE_DOCS = "No ato da efetivação da matrícula, o candidato contemplado deverá apresentar os seguintes documentos"
FRASE_MATRICULA = "Efetivação das matrículas da primeira chamada 25 a 29/01/2027 Horário de funcionamento da Secretaria Escolar"
DOCUMENTOS = ("declaração de escolaridade (original), histórico escolar (original e cópia), documento de identidade com "
              "foto (original e cópia), CPF (original e cópia), duas fotos 3x4 coloridas e recentes, comprovante de "
              "residência atualizado (original e cópia) ou declaração de residência, documento com o tipo sanguíneo e "
              "o fator RH, laudo médico (original e cópia) para quem concorre às vagas de pessoas com deficiência; quem tem "
              "autismo (TEA) pode levar a carteira Ciptea válida no lugar do laudo; o laudo tem de ser dos últimos 180 "
              "dias, a não ser o de deficiência permanente emitido pela saúde pública do DF, que não perde a validade")
# Auditoria de 01/01/2027, conferida nos editais (Chrome, VPN do Brasil): itens 7.4 a 7.5.2 e 7.7.1 do Edital 48 e item
# 5.3 do Anexo X na redação do Edital 49 (a matrícula da Escola de Música é por e-mail).
FRASE_CIPTEA = ("Os candidatos com Transtorno do Espectro Autista (TEA) contemplados deverão apresentar laudo médico ou "
                "Carteira de Identificação da Pessoa com Transtorno do Espectro Autista (Ciptea), válida")
FRASE_NOITE = "No caso de matrícula no turno noturno, o responsável legal deverá assinar uma autorização."
FRASE_EMB_EMAIL = ("No ato da efetivação da matrícula, o candidato contemplado deverá encaminhar os documentos exigidos "
                   "neste Edital, em formato PDF, para o endereço eletrônico matriculacepemb@se.df.gov.br, observados os "
                   "períodos estabelecidos nos respectivos cronogramas.")
TURNO = {"M": ("manhã", "Manhã", "Matutino"), "V": ("tarde", "Tarde", "Vespertino"), "N": ("noite", "Noite", "Noturno"),
         "I": ("integral", "Integral", "Integral")}


def ler_lista():
    linhas = []
    with open(LISTA, encoding="utf-8") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            if not linha or linha.startswith("#"):
                continue
            e, curso, modal, forma, vagas, req, pagina, nota = linha.split("|")
            turnos = []
            for parte in vagas.split(","):
                t, n = parte.split(":")
                ac, pcd = n.split("+")
                turnos.append((t, int(ac), int(pcd)))
            linhas.append({"e": e, "curso": curso, "modal": modal, "forma": forma, "turnos": turnos, "req": req,
                           "pagina": pagina, "nota": nota})
    return linhas


def tecnico(o):
    return bool(re.match(r"(Curso )?Técnico|Especialização Técnica", o["curso"])) or o["e"] in ("E10", "E15")


def nome_curso(o):
    c = o["curso"].replace("lnformação", "Informação").replace("lnstalação", "Instalação")
    c = re.sub(r"^Curso de [Qq]ualificação [Pp]rofissional(?: em|:) ", "", c)
    c = re.sub(r"^(Curso )?Técnico (de Nível Médio )?(em|de|-) ", "Técnico em ", c)
    c = re.sub(r"^Técnico em - ", "Técnico em ", c)
    c = re.sub(r" Integrad[oa]s? à Educação de Jovens e Adultos", " integrado à EJA", c)
    c = c.replace(" Integrado ao Ensino Médio", " integrado ao ensino médio")
    c = c.replace("Especialização Técnica", "Especialização técnica")
    c = re.sub(r"Língua Brasileira de Sinais \(LIBRAS\) intermediário", "Libras intermediário", c)
    c = re.sub(r"Língua Brasileira de Sinais \(LIBRAS - (\w+)\)", lambda m: "Libras " + m.group(1).lower(), c)
    c = re.sub(r"^Libras (Básico|Intermediário|Avançado)", lambda m: "Libras " + m.group(1).lower(), c)
    if o["e"] == "E10":
        c = "Técnico em Computação Gráfica integrado ao ensino médio"
    if o["e"] == "E15":
        c = "Técnico em Informática para Internet integrado ao ensino médio"
    if o["e"] == "E13":
        c = "Instrumento musical: " + c
    return c


def idades(req, turnos=()):
    noturno = re.search(r"(\d{2}) anos para (?:vagas no |o )?turno noturno", req)
    if noturno and turnos and all(t == "N" for t, _, _ in turnos):
        return noturno.group(1), ""  # só turno da noite, com idade própria (ex.: EMB, 16 anos à noite)
    nums = [int(x) for x in re.findall(r"(?:a partir de|mínimo,|[Ii]dade mínima(?: de)?|maior de|Ter) (\d{2})(?: \(\w+\))? anos", req)]
    faixa = re.search(r"de (\d{2}) a (\d{2}) anos", req)
    if faixa:
        nums.append(int(faixa.group(1)))
    return (str(min(nums)) if nums else ""), (faixa.group(2) if faixa else "")


def necessidades(o):
    c = o["curso"]
    n = []
    if re.search(r"Integrad|Educação de Jovens", c) or o["e"] in ("E10", "E15"):
        n.append("escola")
    if re.search(r"Operador de Computador", c):
        n.append("digital")
    elif re.search(r"Informática|Sistemas|Redes|Programador|Programação|Jogos|Computação|Computadores|Robótica|"
                   r"Eletrônica|Telecomunicações|Convergência Digital|Segurança|Animação|Visual Gráfico", c):
        n.append("tecnologia")
    if re.search(r"Libras|LIBRAS", c):
        n.append("linguas")
    else:
        n.append("profissao")
    return ", ".join(n)


def vagas_txt(turnos):
    quando = {"M": "de manhã", "V": "à tarde", "N": "à noite", "I": "em tempo integral"}
    # Com mais de um turno, as vagas de pessoas com deficiência vão turno a turno, como no quadro do edital
    # (auditoria de 01/01/2027: só o total não deixava escolher o turno).
    varios = len(turnos) > 1
    partes = [(f"{ac + pcd} {quando[t]}" if t in quando else f"{ac + pcd} (o edital não diz o turno)")
              + (f" ({pcd} para pessoas com deficiência)" if varios and pcd else "") for t, ac, pcd in turnos]
    txt = partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " e " + partes[-1]
    pcd = sum(p for _, _, p in turnos)
    return txt + (f"; {pcd} delas são para pessoas com deficiência" if pcd and not varios else "")


def linha_quadro(turnos):
    """As vagas como estão no quadro do edital (ampla concorrência e pessoas com deficiência por turno)."""
    partes = []
    for t, ac, pcd in turnos:
        nome = TURNO[t][2] if t in TURNO else "Ampla concorrência / PcD (sem turno)"
        partes.append(f"{nome}: {ac} + {pcd} (PcD)")
    return "; ".join(partes) + f"; total {sum(a + b for _, a, b in turnos)}"


def montar(orgs):
    cursos = []
    for o in ler_lista():
        nome, sigla, curto, ra, _ = ESCOLAS[o["e"]]
        titulo = f"{nome_curso(o)} – {curto}"
        cid = "C-" + hashlib.sha1((NOTICIA + "|" + titulo.lower()).encode("utf-8")).hexdigest()[:8]
        tec, ead, emb = tecnico(o), o["modal"] == "online", o["e"] == "E13"
        fonte_quadro = EDITAL49 if o["pagina"] == "Ed49" else EDITAL48
        imin, imax = idades(o["req"], o["turnos"])
        com_turno = [t for t, _, _ in o["turnos"] if t in TURNO]
        tipo = ("curso técnico de nível médio" if not o["curso"].startswith("Especialização") else
                "especialização técnica de nível médio") if tec else "curso de qualificação profissional"
        jeito = " a distância (EaD)" if ead else ""
        integ = (", integrado ao ensino médio" if "ensino médio" in nome_curso(o) else
                 ", integrado à EJA" if "EJA" in nome_curso(o) else "")
        descricao = (f"{tipo[:1].upper() + tipo[1:]} gratuito{jeito}{integ}, da rede pública do Distrito Federal, no "
                     f"1.º semestre de 2027. Escola: {nome} ({sigla}), em {ra}. Vagas: {vagas_txt(o['turnos'])}. A vaga é "
                     f"por sorteio eletrônico entre quem se inscrever de 11 a 17 de janeiro de 2027.")
        requisitos = o["req"]
        if emb:
            requisitos += f"\n{FRASE_EMB_SEM_PROVA}"
        requisitos += "\nCada pessoa só pode se inscrever em um curso deste edital."
        como = (f"1. O botão abre a página oficial da Secretaria de Educação do DF, com os editais n.º 48/2026 e n.º 49/2026 "
                f"(retificação). Confira lá este curso, o turno e os requisitos.\n"
                f"2. De 11/01/2027 (a partir das 8h) a 17/01/2027 (até as 23h59), faça a inscrição só pelo site oficial da "
                f"SEEDF (www.educacao.df.gov.br). Na inscrição, escolha a regional de ensino, a escola ({sigla}, {ra}), "
                f"este curso e o turno. Só é possível se inscrever em um curso deste edital.\n"
                f"3. Quem tem deficiência e quer concorrer às vagas reservadas deve declarar isso na inscrição.\n"
                f"4. O sorteio eletrônico é em 19/01/2027 e o resultado da 1.ª chamada sai em 20/01/2027, a partir das 18h, "
                f"no site da SEEDF.\n"
                + ("5. Se for sorteado, faça a matrícula de 25 a 29/01/2027 por e-mail: envie os documentos pedidos no "
                   "edital, em PDF, para matriculacepemb@se.df.gov.br. " if emb else
                   "5. Se for sorteado, faça a matrícula na secretaria da escola, de 25 a 29/01/2027, com os documentos "
                   "pedidos no edital. ")
                + "Menores de 18 anos fazem a matrícula com o responsável legal."
                + (" No turno da noite, o responsável também assina uma autorização." if "N" in com_turno else "")
                + " A lista do cadastro reserva sai em 1.º/02/2027 (matrículas de 3 a 5/02/2027).")
        fonte_vagas = EDITAL49 if emb else NOTICIA
        evid = [f"gratuito: «{FRASE_GRATIS}» ({NOTICIA}; lida no Chrome a {HOJE})",
                f"abertura: «{FRASE_DATAS}» ({NOTICIA}) e «{FRASE_DATAS_49}» ({EDITAL49}, item 1)",
                f"data: «{FRASE_DATAS}» ({NOTICIA})",
                f"vagas: «{FRASE_SORTEIO_EMB if emb else FRASE_SORTEIO}» ({fonte_vagas})",
                f"turno: «{linha_quadro(o['turnos'])}» (quadro do curso, {fonte_quadro}; lido no Chrome a {HOJE})",
                f"documentos: «{FRASE_DOCS}» ({EDITAL48}, item 7.3); «{FRASE_CIPTEA}» (item 7.5)",
                f"matrícula: «{FRASE_MATRICULA}» ({EDITAL49}, item 2)"
                + (f"; «{FRASE_EMB_EMAIL}» ({EDITAL49}, item 5.3 do Anexo X)" if emb else "")
                + (f"; «{FRASE_NOITE}» ({EDITAL48}, item 7.7.1)" if "N" in com_turno else "")]
        campos = ["gratuito", "abertura", "data", "vagas", "documentos"]
        if com_turno:
            campos.append("turno")
        if imin:
            evid.append(f"idade: «{o['req']}» ({fonte_quadro})")
            campos.append("idade")
        if imax:
            campos.append("idade máxima")
        if ead:
            evid.append(f"internet: «{FRASE_EAD}» ({NOTICIA})")
            campos.append("internet")
        falta = ["8.1 do Edital 48: a realização do curso depende do número mínimo de estudantes previsto nos anexos."]
        if not com_turno:
            falta.append("O quadro do edital não diz o turno.")
        if not imin:
            falta.append("O quadro do edital não diz a idade mínima.")
        aviso = ""
        if o["nota"].startswith("soma"):
            aviso = ("O edital diz 266 vagas no total deste curso, mas as colunas do quadro dão 213 na ampla concorrência "
                     "e 43 para pessoas com deficiência (256). Confira na escola.")
        cursos.append({
            "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENTIDADE, "Link": NOTICIA, "Local": "BR-DF",
            "Modalidade": o["modal"], "País": "BR", "Região": "Distrito Federal", "Cidade": ra, "Descrição": descricao,
            "Necessidades": necessidades(o), "Perfis": "todos", "Requisitos": requisitos,
            "Inscrições até": PRAZO, "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE,
            "Origem": "navegador (Chrome)",
            "Notas": (f"{HOJE}: criado pelo passo seedf_ept.py a partir do Edital n.º 48/2026 ({EDITAL48}) e da retificação, "
                      f"Edital n.º 49/2026 ({EDITAL49}), lidos no Chrome (lista em estado/seedf_ept_2027_1.txt, quadro da "
                      f"página {o['pagina']}). Substitui o cartão geral {CARTAO_GERAL} (M8)."),
            "Como me inscrever": como,
            "Nota da verificação": (f"{HOJE}: verificado no Chrome (VPN do Brasil): página da SEEDF (gratuidade, datas, "
                                    f"sorteio, EaD) e editais 48 e 49 em PDF (vagas por turno, requisitos, documentos, "
                                    f"matrícula)."),
            "Situação das inscrições": "Por abrir", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
            "Evidência": " | ".join(evid), "Campos comprovados": ", ".join(campos), "Mudança a rever": "FALSE",
            "O que falta confirmar": " ".join(falta),
            "Onde se inscrever": f"matricula: {orgs[o['e']]}" if orgs.get(o["e"]) else "",
            "Idade mínima": imin, "Idade máxima": imax,
            "Turno": ", ".join(TURNO[t][1] for t in "MVNI" if t in com_turno),
            "Precisa de internet": "Sim" if ead else "", "Documentos pedidos": DOCUMENTOS, "Página do curso": NOTICIA,
            "Destino do link": "pagina", "Matrícula (como o edital diz)": FRASE_MATRICULA,
            "Inscrições abrem em": ABERTURA, "Aviso no site": aviso,
        })
    return cursos


def organizacoes(existentes):
    """Uma linha por escola na aba Organizações (estado «Novo»); devolve ({código: ID}, linhas novas)."""
    por_nome = {(r.get("Nome") or "").strip(): r.get("ID") for r in existentes}
    nums = [int(m.group(1)) for r in existentes for m in [re.match(r"O-(\d+)$", r.get("ID") or "")] if m]
    prox = max(nums or [0]) + 1
    ids, novas = {}, []
    for e, (nome, sigla, _, ra, morada) in ESCOLAS.items():
        nome_org = f"{nome} ({sigla})"
        if nome_org in por_nome:
            ids[e] = por_nome[nome_org]
            continue
        oid = f"O-{prox:04d}"
        prox += 1
        ids[e] = oid
        novas.append({
            "ID": oid, "Estado": "Novo", "Nome": nome_org, "Tipo": "Escola pública (rede de ensino do DF)",
            "Entidade responsável": ENTIDADE, "Papéis": "oferece", "Local": "BR-DF", "País": "BR", "Município": ra,
            "Morada": morada, "Site": NOTICIA, "Fonte": EDITAL48, "Origem": "claude",
            "Notas": (f"{HOJE}: endereço do quadro do item 1.1 do Edital n.º 48/2026 da SEEDF (cópia do Chrome em "
                      f"estado/navegador/paginas/seedf_edital48_quadro_1_1.txt). Lugar da matrícula dos cursos do edital "
                      f"(«matricula:» em «Onde se inscrever»)."),
        })
    return ids, novas


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    if ensaio and not os.environ.get("GOOGLE_CREDENTIALS"):
        cursos = montar({})
        print(f"Lista: {len(cursos)} cursos.")
        for c in cursos[:5]:
            print(" ", c["ID"], c["Título"], "|", c["Idade mínima"], c["Turno"], "|", c["Necessidades"])
        return 0
    base = Base()
    orgs, novas_o = organizacoes(base.tabela("Organizações"))
    cursos = montar(orgs)
    titulos = [c["Título"] for c in cursos]
    assert len(set(titulos)) == len(titulos), "títulos repetidos"
    ids_c = {r.get("ID") for r in base.tabela("Cursos")}
    novos_c = [c for c in cursos if c["ID"] not in ids_c]
    print(f"Lista: {len(cursos)} cursos de {len(ESCOLAS)} escolas. Novos: {len(novos_c)} cursos e {len(novas_o)} organizações.")
    geral = [(r["_linha"], {"Estado": "Oculto", "Notas": (r.get("Notas") or "") + f"\n{HOJE}: Oculto: os cursos do edital "
                            f"entraram um a um pelo passo seedf_ept.py (M8)."})
             for r in base.tabela("Cursos") if r.get("ID") == CARTAO_GERAL and (r.get("Estado") or "") != "Oculto"]
    # Linhas já gravadas: os textos seguem a versão atual do passo (auditoria de 01/01/2027).
    por_id = {c["ID"]: c for c in cursos}
    textos = []
    for r in base.tabela("Cursos"):
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Documentos pedidos", "Evidência")
                   if k in c and (r.get(k) or "") != c[k]}
            if mud:
                textos.append((r["_linha"], mud))
    print(f"Textos a atualizar em {len(textos)} curso(s) já gravado(s).")
    if ensaio:
        for c in novos_c[:4]:
            print(" ", c["ID"], c["Título"], "|", c["Onde se inscrever"])
        print(f"Cartão geral a esconder: {len(geral)}. ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    base.acrescentar("Organizações", novas_o)
    base.acrescentar("Cursos", novos_c)
    if novos_c:
        base.atualizar("Cursos", geral)
    if textos:
        base.atualizar("Cursos", textos)
    base.guardar()
    print(f"Gravado. Cartão geral escondido: {len(geral) if novos_c else 0}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
