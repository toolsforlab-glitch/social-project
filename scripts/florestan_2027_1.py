"""Fundação Florestan Fernandes (Diadema): completar os 37 cursos do 1.º ciclo de 2027 com o Edital n.º 01/2027 (31/12/2026).

Os cursos foram criados a 16/12/2026 com a notícia da Prefeitura e as páginas dos cursos. O edital saiu a 30/12/2026
(https://florestan.org.br/wp-content/uploads/2026/12/Edital-01-2027-OFICIAL.pdf, ligado à notícia
https://florestan.org.br/fernandes-publica-edital-no-01-2027-com-novas-vagas-para-cursos-profissionalizantes-gratuitos/)
e foi lido no Chrome com scripts/navegador/ler_pdf_xy.js: o quadro de cursos e vagas (item 1.1) e a tabela das datas de
matrícula (item 6.13, lida pelas bordas das células, porque cada data vale para um grupo de cursos). O que se leu está em
estado/florestan_edital_01_2027.txt (conferido por soma de verificação, 373371343).

Para cada curso: vagas, dias, horário e datas de cada turma na descrição; turno; requisitos, idade e escolaridade como o
edital diz; o dia e a hora da matrícula (cada curso tem um dia só, item 6.14); os documentos (item 6.1); e «Dá
certificado» (item do edital sobre a certificação: «fará jus ao certificado», sem dizer se tem custo; regra M9).
Ficam fora as turmas que começam a 19/04/2027: têm outra inscrição, de 12/03 a 04/04/2027 (Anexo II do edital).
Idempotente: refaz os mesmos campos. ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import os
import re
import unicodedata

from base import Base, certificado_da_frase

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado")
LISTA = os.path.join(PASTA, "florestan_edital_01_2027.txt")
HOJE = "2026-12-31"
ENTIDADE = "Fundação Florestan Fernandes (Prefeitura de Diadema)"
EDITAL = "https://florestan.org.br/wp-content/uploads/2026/12/Edital-01-2027-OFICIAL.pdf"
NOTICIA = "https://florestan.org.br/fernandes-publica-edital-no-01-2027-com-novas-vagas-para-cursos-profissionalizantes-gratuitos/"
FRASE_CERT = ("O aluno que concluir cada etapa, atendendo aos critérios de frequência e aproveitamento estabelecidos pela "
              "instituição, fará jus ao certificado correspondente à etapa cursada.")
FRASE_DOCS = ("Os candidatos inscritos no Processo Seletivo deverão apresentar, no ato da matrícula, os seguintes documentos "
              "originais, acompanhados das respectivas cópias (xerox simples)")
FRASE_UM_DIA = "ele terá apenas UM DIA para a matrícula no seu curso"
FRASE_VAGAS = ("O preenchimento das vagas será realizado por meio de Chamada Pública dos candidatos inscritos, obedecendo à "
               "ordem de chegada para matrícula, sujeita às vagas disponíveis.")
FRASE_MODULOS = ("A conclusão da primeira etapa não assegura matrícula automática na segunda etapa, devendo o candidato "
                 "observar os critérios de inscrição, seleção e disponibilidade de vagas estabelecidos no edital do "
                 "respectivo ciclo.")
# Auditoria de 01/01/2027 (conferida no edital, no Chrome): o que faltava ou estava a mais nos cartões.
REPETIR = ("Quem já foi aprovado neste mesmo curso na Fundação só pode se matricular nele de novo 18 meses depois de "
           "concluir.")  # item 2.10
PCD = ("Pessoa com deficiência (inclui autismo): informe isso na inscrição e leve o laudo no dia da matrícula. O edital "
       "reserva 5% das vagas de cada turma.")  # itens 4.1 e 4.2
CERT_BELEZA = ("Leve também o certificado do curso anterior que este curso pede. Só vale certificado da própria Fundação "
               "ou de curso presencial, com pelo menos 60 horas. Certificado de oficina ou de curso só pela internet não "
               "vale.")  # item 6.1, alínea e


def documentos(t0, imin):
    """Item 6.1 do edital, como ele diz: o que é geral e o que só vale para alguns cursos."""
    d = ["documento oficial de identidade e CPF (originais e cópias)",
         "comprovante de que mora em Diadema (comprovante de residência dos últimos 90 dias ou título de eleitor de "
         "Diadema com documento com foto ou cartão de acompanhamento de saúde atualizado de uma UBS de Diadema)"]
    if t0["esc"] != "Não há":
        d.append("comprovante da escolaridade pedida (diploma ou histórico escolar ou declaração; quem tem 50 anos ou "
                 "mais e não consegue comprovar pode entregar uma declaração escrita à mão)")
    if beleza_com_curso_anterior(t0):
        d.append("certificado do curso anterior pedido (da Fundação ou de curso presencial com pelo menos 60 horas; "
                 "oficina ou curso só pela internet não vale)")
    d.append("protocolo da inscrição on-line")
    if imin and int(imin) < 18:
        d.append("quem tem 16 ou 17 anos vai com um responsável legal, que leva documento oficial que prove o parentesco "
                 "ou a tutela")
    return ", ".join(d)


def beleza_com_curso_anterior(t0):
    return t0["area"] == "Beleza" and bool(re.search(r"Ter curso de|Certificado de curso", t0["req"]))
DIAS = {"2ª": "segundas", "3ª": "terças", "4ª": "quartas", "5ª": "quintas", "6ª": "sextas"}


def chave(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def casa(a, b):
    """O nome da planilha e o do edital são o mesmo curso quando um começa pelo outro (pelo menos 7 letras)."""
    n = min(len(a), len(b))
    return n >= 7 and a[:n] == b[:n]


ESCOLARIDADE = {"Ensino Fundamental I (até o 5º ano) completo": "5º ano do Ensino Fundamental",
                "Ensino Fundamental II (até o 9º ano) completo": "Fundamental completo",
                "Ensino Médio, completo ou cursando a partir do 2º ano": "2º ano do Ensino Médio",
                "Ensino Médio, completo ou cursando a partir do 2º": "2º ano do Ensino Médio",
                "Não há": "ser alfabetizado"}


def ler():
    turmas, matr, parte = [], [], "t"
    with open(LISTA, encoding="utf-8") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            if not linha or linha.startswith("# "):
                continue
            if linha == "#MATRICULA":
                parte = "m"
                continue
            if parte == "t":
                n, area, curso, vagas, ch, ini, fim, dias, hor, esc, req = linha.split("|")
                turmas.append({"n": int(n), "area": area, "curso": curso, "vagas": int(vagas), "ch": int(ch), "ini": ini,
                               "fim": fim, "dias": dias, "hor": hor, "esc": esc, "req": req})
            else:
                curso, dia, h1, h2 = linha.split("|")
                matr.append({"curso": curso, "dia": dia, "h1": h1, "h2": h2})
    return turmas, matr


def hora(h):
    hh, mm = h.split(":")
    return f"{int(hh)}h" + (mm if mm != "00" else "")


def turno(hor):
    h = int(hor.split(":")[0])
    return "Manhã" if h < 12 else "Tarde" if h < 18 else "Noite"


def dias_txt(d):
    return " e ".join(DIAS[x.strip()] for x in d.split(" e "))


def nome_turma(t):
    m = re.search(r"Turma (\d)", t["curso"])
    return f"turma {m.group(1)}" if m else ""


def requisitos_txt(t):
    req = re.sub(r"\s*●\s*", "\n", t["req"]).strip().replace(";\n", "\n").rstrip(";")
    req = "\n".join(x.strip().rstrip(";") + ("" if x.strip().endswith(".") else ".") for x in req.split("\n") if x.strip())
    e = re.sub(r"a partir do 2º$", "a partir do 2º ano", t["esc"])  # no quadro, algumas linhas cortam o «ano»
    esc = "Não há escolaridade mínima." if e == "Não há" else f"Escolaridade mínima: {e}."
    return (f"Morar em Diadema (com comprovante).\n{req}\n{esc}\nUma pessoa só pode fazer um curso da Fundação de cada "
            f"vez.\n{REPETIR}")


def idades(req):
    faixa = re.search(r"entre (\d{2}) e (\d{2}) anos", req)
    if faixa:
        return faixa.group(1), faixa.group(2)
    m = re.search(r"A partir de (\d{2}) anos", req)
    return (m.group(1) if m else ""), ""


def montar(rows):
    turmas, matr = ler()
    meus = [r for r in rows if (r.get("Entidade") or "").strip() == ENTIDADE]
    alteracoes, faltam = [], []
    for r in meus:
        k = chave(r.get("Título"))
        ts = [t for t in turmas if casa(k, chave(re.sub(r"\s*-\s*(Turma \d|Módulo\.? ?\d)$", "", t["curso"])))]
        ms = [m for m in matr if casa(k, chave(m["curso"]))]
        if not ts or len(ms) != 1:
            faltam.append((r.get("ID"), r.get("Título"), len(ts), len(ms)))
            continue
        m = ms[0]
        t0 = ts[0]
        partes = []
        for t in ts:
            nt = nome_turma(t)
            partes.append(f"{nt + ': ' if nt else ''}{dias_txt(t['dias'])}, das {hora(t['hor'].split(' - ')[0])} às "
                          f"{hora(t['hor'].split(' - ')[1])}, de {t['ini'][:5]} a {t['fim'][:5]}/2027, {t['vagas']} vagas")
        dia_m = f"{m['dia']}/2027, das {hora(m['h1'])} às {hora(m['h2'])}"
        bloco = (f" No 1.º semestre de 2027: {'; '.join(partes)}. A matrícula deste curso é só no dia {dia_m}, na "
                 f"sede da Fundação.")
        desc = re.sub(r" No 1\.º semestre de 2027:.*$", "", r.get("Descrição") or "").rstrip()
        modulo = bool(re.search(r"Módulo\.? ?1", t0["curso"]))
        if modulo:
            # O edital oferece só o módulo 1 (60 horas); as horas das páginas dos cursos somam os dois módulos (item 14).
            desc = re.sub(r"São \d+ horas, presenciais e gratuitas",
                          f"Este é o módulo 1, de {t0['ch']} horas. O módulo 2 tem outra inscrição e outra matrícula, sem "
                          f"vaga garantida. São aulas presenciais e gratuitas", desc)
        desc += bloco
        imin, imax = idades(t0["req"])
        turnos = []
        for t in ts:
            x = turno(t["hor"])
            if x not in turnos:
                turnos.append(x)
        como = ("1. De 04/01/2027 (a partir das 10h) a 24/01/2027 (até as 23h59), faça a inscrição no site da Fundação "
                "(florestan.org.br), no link da página inicial. Salve ou imprima o protocolo.\n"
                f"2. A inscrição não garante a vaga. A matrícula é presencial, por ordem de chegada, e para este curso só "
                f"no dia {dia_m}, na Rua Manoel da Nóbrega, 1.149, Centro, Diadema.\n"
                "3. Leve os originais e as cópias: identidade e CPF, comprovante de que mora em Diadema"
                + ("" if t0["esc"] == "Não há" else " e comprovante da escolaridade pedida") + ", e o protocolo da inscrição."
                + (" Quem tem 16 ou 17 anos vai com um responsável legal, que leva documento que prove o parentesco ou a "
                   "tutela." if imin and int(imin) < 18 else "")
                + (f" {CERT_BELEZA}" if beleza_com_curso_anterior(t0) else "") + "\n"
                f"4. {PCD}\n"
                "5. Se sobrarem vagas, a lista sai no site a 05/02/2027. A matrícula dessas vagas é a 11 e 12/02/2027, das "
                "8h30 às 15h, por ordem de chegada. Pode ir também quem não fez a inscrição.")
        linhas_quadro = " / ".join(f"{t['curso']} {t['vagas']} {t['ch']} {t['ini']} {t['fim']} {t['dias']} {t['hor']} "
                                   f"{t['esc']} {t['req']}" for t in ts)
        evid = (r.get("Evidência") or "")
        evid = " | ".join(p for p in evid.split(" | ") if not re.match(r"(turno|vagas por turma|vagas|matrícula|documentos|"
                                                                       r"certificado|idade|escolaridade|módulos) ?(do edital)?:", p))
        extra = [f"vagas: «{FRASE_VAGAS}» ({EDITAL}, item 2.1)",
                 f"turno: «{linhas_quadro}» (Edital n.º 01/2027, item 1.1, {EDITAL}; lido no Chrome a {HOJE})",
                 f"idade: «{t0['req']}» ({EDITAL}, item 1.1)",
                 f"escolaridade: «{t0['esc']}» ({EDITAL}, item 1.1)",
                 f"matrícula: «{m['curso']} {m['dia']} Das {m['h1']} às {m['h2']}» e «{FRASE_UM_DIA}» ({EDITAL}, itens "
                 f"6.13 e 6.14)",
                 f"documentos: «{FRASE_DOCS}» ({EDITAL}, item 6.1)",
                 f"certificado: «{FRASE_CERT}» ({EDITAL})"]
        if modulo:
            extra.append(f"módulos: «{FRASE_MODULOS}» ({EDITAL}, item 14.6)")
        evid = (evid + " | " if evid else "") + " | ".join(extra)
        campos = [c.strip() for c in (r.get("Campos comprovados") or "").split(",") if c.strip()]
        for c in ["turno", "idade", "escolaridade", "documentos", "certificado"] + (["idade máxima"] if imax else []):
            if c not in campos:
                campos.append(c)
        cert = "sim" if certificado_da_frase("sim", FRASE_CERT) == "sim" else ""
        notas = re.sub(r"\n?2026-12-31: completado pelo passo florestan_2027_1\.py[^\n]*", "", r.get("Notas") or "")
        notas = (notas + "\n" if notas else "") + (f"{HOJE}: completado pelo passo florestan_2027_1.py com o Edital n.º "
                                                   f"01/2027 ({EDITAL}). Revisto a 2027-01-01 depois da auditoria "
                                                   f"(módulo 1, documentos, pessoas com deficiência, vagas que sobram).")
        mud = {"Descrição": desc, "Turno": ", ".join(turnos), "Requisitos": requisitos_txt(t0), "Idade mínima": imin,
               "Idade máxima": imax, "Escolaridade mínima": ESCOLARIDADE[t0["esc"]],
               "Duração": f"{t0['ch']} horas", "Início": "2027-02-16", "Inscrições até": "2027-01-24",
               "Inscrições abrem em": "2027-01-04",
               "Matrícula (como o edital diz)": f"{m['curso']} {m['dia']} Das {m['h1']} às {m['h2']} (item 6.13)",
               "Documentos pedidos": documentos(t0, imin), "Certificado": cert, "Como me inscrever": como, "Evidência": evid,
               "Campos comprovados": ", ".join(campos), "Última verificação": HOJE, "Notas": notas,
               "Nota da verificação": (f"{HOJE}: Edital n.º 01/2027 lido no Chrome (VPN do Brasil): quadro de cursos, "
                                       f"datas de matrícula, documentos e certificado.")}
        alteracoes.append((r, mud, ts, m))
    return alteracoes, faltam, len(meus)


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    alt, faltam, total = montar(base.tabela("Cursos"))
    print(f"Cursos da Fundação na planilha: {total}. Completados: {len(alt)}. Sem par no edital: {len(faltam)}.")
    for f in faltam:
        print("  sem par:", f)
    for r, mud, ts, m in alt[:3]:
        print(" ", r["ID"], r["Título"], "|", mud["Turno"], "|", mud["Matrícula (como o edital diz)"], "|", len(ts), "turma(s)")
    if faltam:
        print("::error::Há cursos sem par no edital; nada gravado.")
        return 1
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    base.atualizar("Cursos", [(r["_linha"], mud) for r, mud, _, _ in alt])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
