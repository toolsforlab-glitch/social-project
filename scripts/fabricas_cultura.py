"""Fábricas de Cultura (Governo de SP): cursos do semestre a partir da grade lida no Chrome (31/12/2026).

As grades de cursos das 7 unidades (Vila Curuçá, Sapopemba, Itaim Paulista, Parque Belém, Cidade Tiradentes,
São Bernardo do Campo e Santos) estão em PDF no site, que o GitHub nem sempre abre; foram lidas no Chrome com
scripts/navegador/ler_pdf.js e guardadas em estado/fabricas_cultura_grade_2027_1.txt (uma turma por linha, conferida
por soma de verificação contra o texto lido). Este passo cria um curso por curso e unidade (M8) e uma turma por linha
da grade, como «Por abrir» até à pré-inscrição (05/01/2027, 11h, a 10/01/2027, 22h).

Decisão do responsável (31/12/2026): entram todos os cursos da grade, inclusive os de arte («tem pessoas que podem
viver de arte também»). Só ficam fora as turmas só para menores de 14 anos (E15). Idempotente: não repete IDs.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
Na rotina diária (de 05/01 a 10/01/2027): no dia da abertura passa os cursos a «Aberto» e as turmas a «Aberta» (sem isso,
os cursos ficavam só no calendário, como inscrições futuras). Depois do prazo não faz nada (nem lê a planilha).
"""
import datetime
import hashlib
import os
import re
from zoneinfo import ZoneInfo

from base import Base

GRADE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "fabricas_cultura_grade_2027_1.txt")
HOJE = "2026-12-31"  # dia em que a grade foi lida
ABERTURA, PRAZO = "2027-01-05", "2027-01-10"  # pré-inscrição on-line (05/01 a partir das 11h, 10/01 até as 22h)
GERAL = "https://fabricadecultura.org.br/matriculas-online-1-semestre-2027"
PDF = "https://fabricadecultura.org.br/sites/default/files/2026-12/{}_GRADE_FAIXA_ET%C3%81RIA_20271.pdf"
ENTIDADE = "Fábricas de Cultura (Governo do Estado de São Paulo)"
# código: (nome, nome na grade, cidade, fim do endereço da página, nome do PDF)
UNIDADES = {
    "CU": ("Vila Curuçá", "FC Vila Curuçá", "São Paulo", "-curuca", "CURU%C3%87%C3%81"),
    "SA": ("Sapopemba", "FC Sapopemba", "São Paulo", "-sapopemba", "SAPOPEMBA"),
    "IT": ("Itaim Paulista", "FC Itaim Paulista", "São Paulo", "-itaim-paulista", "ITAIM"),
    "PB": ("Parque Belém", "FC Parque Belém", "São Paulo", "-parque-belem", "BEL%C3%89M"),
    "CT": ("Cidade Tiradentes", "FC Cid Tiradentes", "São Paulo", "-tiradentes", "TIRADENTES"),
    "SB": ("São Bernardo do Campo", "FC São Bernardo do Campo", "São Bernardo do Campo", "-sbc", "SBC"),
    "ST": ("Santos", "FC Santos", "Santos", "-santos", "SANTOS"),
}
LIMITE = {"SB": "São Bernardo do Campo: 1 curso"}
LIMITE_PADRAO = "Zona Leste e Santos: até 2 cursos"
# 31/12/2026: na página de Itaim Paulista, «Clique aqui para pré-inscrição» levava ao sistema de Sapopemba
AVISO = {"IT": "Em 31/12/2026, o link de pré-inscrição da página de Itaim Paulista levava ao sistema da unidade "
               "Sapopemba. Ao se inscrever, confira se a unidade escolhida é Itaim Paulista."}

FRASE_GRATIS = "Cursos gratuitos para crianças a partir de 08 anos, jovens e adultos."
FRASE_PRE = "Pré-inscrição online: de 05/01/2027 (terça), a partir das 11h, até 10/01/2027 (domingo), às 22h"
FRASE_VAGAS = "As vagas são preenchidas por ordem de inscrição."
FRASE_INICIO = "Início das aulas: 16/02/2027"
FRASE_IDADE = "É obrigatório respeitar a faixa etária de cada curso."
FRASE_MATRICULA = ("Efetivação das matrículas – 1ª lista: de 14/01/2027 (quinta) a 21/01/2027 (quinta), "
                   "presencialmente na unidade escolhida")

TECNOLOGIA = {"Drones", "Fábrica de Games", "Laboratório de Criação (Maker)", "Robótica", "Robótica e Maker",
              "Robótica e Drones", "Criação de Games"}
DIGITAL = {"Informática", "Informática básica"}
DIA = r"(Segunda|Terça|Quarta|Quinta|Sexta|Sábado|Domingo)"


def ler_grade():
    turmas = []
    with open(GRADE, encoding="utf-8") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            if not linha or linha.startswith("#"):
                continue
            u, curso, mn, mx, horario = linha.split("|")
            turmas.append({"u": u, "curso": curso, "min": int(mn), "max": int(mx), "horario": horario})
    return turmas


def so_criancas(t):
    return t["max"] != 0 and t["max"] < 14  # E15


def partes(horario):
    return [(d, a, b) for d, a, b in re.findall(DIA + r" (\d\d:\d\d) às (\d\d:\d\d)", horario)]


def juntar(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1]


def horario_dias(horario):
    p = partes(horario)
    dias = juntar([d for d, _, _ in p])
    faixas = {(a, b) for _, a, b in p}
    if len(faixas) == 1:
        a, b = faixas.pop()
        return f"{a} às {b}", dias
    grupos = {}
    for d, a, b in p:
        grupos.setdefault((a, b), []).append(d)
    return "; ".join(f"{juntar(ds)}: {a} às {b}" for (a, b), ds in grupos.items()), dias


def quando(horario):
    hor, dias = horario_dias(horario)
    return hor if ";" in hor else f"{dias}, {hor}"


def turnos(horarios):
    t = set()
    for h in horarios:
        for _, a, _ in partes(h):
            hora = int(a[:2])
            t.add("manhã" if hora < 12 else "tarde" if hora < 18 else "noite")
    return ", ".join(x for x in ("manhã", "tarde", "noite") if x in t)


def idade_txt(t):
    return f"de {t['min']} a {t['max']} anos" if t["max"] else f"a partir de {t['min']} anos"


def linha_pdf(t):
    """A linha como está no PDF (o «Dia - das» que a grade guardada encurtou)."""
    h = re.sub(DIA + r" (\d\d:\d\d)", r"\1 - das \2", t["horario"])
    return f"{UNIDADES[t['u']][1]} {t['curso']} {t['min']} {t['max']} {h}"


def necessidades(curso):
    if curso in TECNOLOGIA:
        return "tecnologia, profissao"
    if curso in DIGITAL:
        return "digital"
    if curso == "Libras":
        return "linguas"
    if curso == "Xadrez":
        return ""
    return "profissao"


def slug(s):
    s = s.lower()
    for a, b in (("áàâã", "a"), ("éê", "e"), ("í", "i"), ("óôõ", "o"), ("ú", "u"), ("ç", "c")):
        for c in a:
            s = s.replace(c, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def montar():
    grupos = {}
    for t in ler_grade():
        if so_criancas(t):
            continue
        grupos.setdefault((t["u"], t["curso"]), []).append(t)
    cursos, turmas = [], []
    for (u, curso), ts in grupos.items():
        nome, nome_grade, cidade, fim, pdf_nome = UNIDADES[u]
        pagina = GERAL + fim
        pdf = PDF.format(pdf_nome)
        titulo = f"{curso} – Fábrica de Cultura {nome}"
        cid = "C-" + hashlib.sha1((pagina + "|" + titulo.lower()).encode("utf-8")).hexdigest()[:8]
        limite = LIMITE.get(u, LIMITE_PADRAO)
        n = len(ts)
        idades = "; ".join(f"{idade_txt(t)} ({quando(t['horario'])})" for t in ts)
        sem_max = any(t["max"] == 0 for t in ts)
        descricao = (f"Curso gratuito de {curso} na Fábrica de Cultura {nome} ({cidade}), no 1.º semestre de 2027, "
                     f"com aulas a partir de 16 de fevereiro. "
                     + ("Há uma turma" if n == 1 else f"Há {n} turmas") + ", cada uma com a sua faixa de idade e o seu horário.")
        como = (f"1. De 05/01/2027 (a partir das 11h) a 10/01/2027 (até as 22h), abra a página da Fábrica de Cultura "
                f"{nome} e clique em «Clique aqui para pré-inscrição».\n"
                f"2. Escolha este curso e uma turma da sua idade (é obrigatório respeitar a faixa etária). As vagas são "
                f"preenchidas por ordem de inscrição. Limite de cursos por pessoa: {limite}.\n"
                f"3. A 1.ª lista de contemplados sai em 14/01/2027, às 11h, na página da unidade, nas redes sociais e na "
                f"recepção. Quem for chamado faz a matrícula presencialmente na unidade, de 14/01 a 21/01/2027.\n"
                f"4. A 2.ª lista sai em 26/01/2027 (matrícula de 26/01 a 03/02/2027). Cursos sem lista de espera aceitam "
                f"matrícula a partir de 26/01/2027. As aulas começam em 16/02/2027.")
        evid = (f"gratuito: «{FRASE_GRATIS}» ({pagina}; lida no Chrome a {HOJE}) | abertura: «{FRASE_PRE}» ({pagina}) | "
                f"data: «{FRASE_PRE}» ({pagina}) | vagas: «{FRASE_VAGAS}» ({GERAL}) | início: «{FRASE_INICIO}» ({pagina}) | "
                f"idade: «{FRASE_IDADE}» ({GERAL}) e «{linha_pdf(ts[0])}» (grade em PDF, {pdf}; lida no Chrome a {HOJE}) | "
                f"matrícula: «{FRASE_MATRICULA}» ({pagina})")
        cursos.append({
            "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENTIDADE, "Link": pagina, "Local": "BR-SP",
            "Modalidade": "presencial", "País": "BR", "Região": "São Paulo", "Cidade": cidade, "Descrição": descricao,
            "Necessidades": necessidades(curso), "Perfis": "todos",
            "Requisitos": f"{FRASE_IDADE}\nIdade por turma, na grade da unidade: {idades}.\nLimite de cursos por pessoa: {limite}.",
            "Inscrições até": "2027-01-10", "Início": "2027-02-16", "Link verificado": "SIM", "Primeiro visto": HOJE,
            "Última verificação": HOJE, "Origem": "navegador (Chrome)",
            "Notas": (f"{HOJE}: criado pelo passo fabricas_cultura.py (decisão do responsável de 31/12/2026: entram todos "
                      f"os cursos da grade para 14 anos ou mais, inclusive os de arte). Grade: {pdf}, lida no Chrome. A página "
                      f"geral diz «Cursos gratuitos com certificado.», frase que o código ainda não aceita como prova do "
                      f"certificado (por isso a coluna Certificado fica vazia)."),
            "Como me inscrever": como,
            "Nota da verificação": f"{HOJE}: verificado no Chrome (VPN do Brasil): página da unidade (calendário, "
                                   f"pré-inscrição, gratuidade), página geral (vagas por ordem de inscrição, faixa etária, "
                                   f"limite de cursos) e grade em PDF (idade e horário de cada turma).",
            "Situação das inscrições": "Por abrir", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
            "Evidência": evid, "Campos comprovados": "gratuito, abertura, data, vagas, início, idade, turno",
            "Mudança a rever": "FALSE",
            "Onde se inscrever": f"Pré-inscrição on-line pelo link da página da unidade; depois, matrícula presencial na "
                                 f"Fábrica de Cultura {nome} ({cidade}).",
            "Idade mínima": str(min(t["min"] for t in ts)), "Turno": turnos([t["horario"] for t in ts]),
            "Precisa de internet": "Não", "Página do curso": pagina,
            "Idade máxima": "" if sem_max else str(max(t["max"] for t in ts)),
            "Destino do link": "curso", "Matrícula (como o edital diz)": FRASE_MATRICULA,
            "Inscrições abrem em": "2027-01-05", "Aviso no site": AVISO.get(u, ""),
        })
        for i, t in enumerate(ts, start=1):
            link = f"{pagina}#{slug(curso)}-{i}"
            hor, dias = horario_dias(t["horario"])
            turmas.append({
                "ID": "T-" + hashlib.sha1(link.encode("utf-8")).hexdigest()[:8], "Curso": cid, "Estado": "Publicado",
                "Título na fonte": curso, "Unidade na fonte": nome_grade, "Cidade": cidade, "Link da turma": link,
                "Início": "2027-02-16", "Horário": hor, "Dias": dias, "Prazo de inscrição": "2027-01-10",
                "Idade mínima": str(t["min"]),
                "Mais informações": f"Inscrições de 05/01/2027 a 10/01/2027 (pré-inscrição on-line). Idade: {idade_txt(t)}.",
                "Situação": "Por abrir", "Primeiro visto": HOJE, "Última verificação": HOJE, "Falhas seguidas": "0",
                "Evidência": f"idade e horário: «{linha_pdf(t)}» (grade em PDF, {pdf}; lida no Chrome a {HOJE}) | "
                             f"vagas: «{FRASE_VAGAS}» ({GERAL})",
                "Notas": f"{HOJE}: criada pelo passo fabricas_cultura.py.",
                "Local na fonte": f"Fábrica de Cultura {nome}, {cidade}", "Modo de inscrição": "online",
            })
    return cursos, turmas


def hoje_brasilia():
    return datetime.datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat()


def abrir(base, ids, ensaio):
    """No dia da abertura: «Por abrir» passa a «Aberto» (cursos) e «Aberta» (turmas)."""
    alt_c = [(r["_linha"], {"Situação das inscrições": "Aberto"}) for r in base.tabela("Cursos")
             if r.get("ID") in ids and (r.get("Situação das inscrições") or "").strip() == "Por abrir"]
    alt_t = [(r["_linha"], {"Situação": "Aberta"}) for r in base.tabela("Turmas")
             if r.get("Curso") in ids and (r.get("Situação") or "").strip() == "Por abrir"]
    print(f"Pré-inscrição aberta: {len(alt_c)} cursos e {len(alt_t)} turmas passam a abertos.")
    if not ensaio:
        base.atualizar("Cursos", alt_c)
        base.atualizar("Turmas", alt_t)


def main():
    hoje = hoje_brasilia()
    if hoje > PRAZO:
        print(f"Pré-inscrição das Fábricas de Cultura acabou a {PRAZO}: nada a fazer.")
        return 0
    cursos, turmas = montar()
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    print(f"Grade: {len(cursos)} cursos e {len(turmas)} turmas (sem as turmas só para menores de 14 anos).")
    if ensaio and not os.environ.get("GOOGLE_CREDENTIALS"):
        for c in cursos[:3]:
            print(" ", c["ID"], c["Título"], "|", c["Idade mínima"], c["Idade máxima"], c["Turno"])
        return 0
    base = Base()
    ids_c = {r.get("ID") for r in base.tabela("Cursos")}
    ids_t = {r.get("ID") for r in base.tabela("Turmas")}
    novos_c = [c for c in cursos if c["ID"] not in ids_c]
    novas_t = [t for t in turmas if t["ID"] not in ids_t]
    print(f"Novos: {len(novos_c)} cursos e {len(novas_t)} turmas (os outros já estavam na folha).")
    if not ensaio:
        base.acrescentar("Cursos", novos_c)
        base.acrescentar("Turmas", novas_t)
    if hoje >= ABERTURA:
        abrir(base, {c["ID"] for c in cursos}, ensaio)
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
