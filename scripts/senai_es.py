"""Turmas gratuitas do SENAI Espírito Santo (Gratuidade Regimental), lidas dos comunicados oficiais, sem Claude
(30/11/2026, pedido do responsável: mais cursos nos estados com pouca oferta).

A página https://senaies.com.br/editais/ lista o «Comunicado de Vagas – Cursos de Aperfeiçoamento e Qualificação
Profissional – Gratuidade Regimental» de cada ano (sai em dezembro; o de 2026 saiu a 19/12/2025) e os aditamentos que
acrescentam turmas ao longo do ano. Cada PDF tem o Anexo I – Quadro de Vagas: uma tabela por unidade com curso, carga
horária, período, vagas, modalidade, turno e município. O leitor lê as tabelas com pdfplumber (as colunas vêm certas,
mesmo com nomes em duas linhas). Abre a partir do GitHub (sonda de 30/11).

Regras, todas com a frase do comunicado conferida por código a cada leitura (citacao_valida):
- gratuidade: «As vagas gratuitas ofertadas neste Comunicado de Vagas são destinadas às pessoas de baixa renda»;
- escolha dos alunos por ordem de chegada (regra I5): «As vagas serão concedidas por ordem de chegada dos candidatos»;
- prazo: a inscrição on-line «ficará aberto até 04 (quatro) dias antes da data de início dos cursos»; por isso o prazo
  de cada turma é o início menos 4 dias; antes disso a turma está aberta (as vagas abrem com o comunicado);
- documentos: os do item 4.4 do comunicado.
As erratas não são lidas (podem mudar datas ou cancelar turmas): o site diz para confirmar na unidade. Os comunicados
«Mulheres na Indústria» ficam fora (são só para mulheres; entram pela ronda manual se for o caso).
Os PDFs já lidos ficam em estado/senai_es.json.
"""
import datetime
import html as _html
import io
import json
import os
import re
import sys
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from comum import baixar, caminho
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://senaies.com.br"
EDITAIS = SITE + "/editais/"
ENTIDADE = "SENAI Espírito Santo (Gratuidade Regimental)"
FRASE_GRATUIDADE = "As vagas gratuitas ofertadas neste Comunicado de Vagas são destinadas às pessoas de baixa renda"
FRASE_ORDEM = "As vagas serão concedidas por ordem de chegada dos candidatos"
FRASE_PRAZO = "O ambiente de inscrição on-line ficará aberto até 04 (quatro) dias antes da data de início dos cursos"
DIAS_ANTES = 4
FRASE_DOCUMENTOS = "Os documentos que obrigatoriamente deverão ser entregues para validação dos critérios de"
DOCUMENTOS = ("RG, CNH ou Carteira de Trabalho; comprovante de residência atualizado; CPF; autodeclaração de baixa renda; "
              "comprovação de escolaridade conforme o curso; laudo médico para pessoas com deficiência")
REQUISITO_RENDA = "Pessoas de baixa renda (autodeclaração na matrícula)"
ESTADO = caminho("estado", "senai_es.json")
DATA = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
TURNOS = re.compile(r"MATUTINO|VESPERTINO|NOTURNO|INTEGRAL|S[ÁA]BADO|DIURNO", re.I)
MODALIDADE = re.compile(r"PRESENCIAL|EAD|80\s*[/x]\s*20", re.I)
CIDADES = {"CACHOEIRO": "Cachoeiro de Itapemirim", "CACHOEIRO DE ITAPEMIRIM": "Cachoeiro de Itapemirim",
           "SAO MATEUS": "São Mateus", "VITORIA": "Vitória", "BAIXO GUANDU": "Baixo Guandu"}


def sem_acentos(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", sem_acentos(s)).strip("-")[:60]


def limpo(s):
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def iso(m):
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def cidade_propria(s):
    s = limpo(s)
    if sem_acentos(s).upper() in CIDADES:
        return CIDADES[sem_acentos(s).upper()]
    pequenas = {"da", "de", "do", "das", "dos", "e"}
    return " ".join(w if w in pequenas else w.capitalize() for w in s.lower().split())


def nome_proprio(s):
    s = limpo(s).strip(" -–:")
    s = re.sub(r"\bINTERMEDI[ÁA]RIIO\b", "INTERMEDIÁRIO", s)  # erro de digitação no aditamento 005/2026
    if s.upper() != s:
        return s
    t = s[:1] + s[1:].lower()
    # siglas que ficam em maiúsculas
    return re.sub(r"\b(nr|ead|cnc|clp|plc|cad|bim|ti|ia|sql)\b", lambda m: m.group(1).upper(), t)


def comunicados():
    """[(texto do link, url do PDF)] dos comunicados de vagas e aditamentos da Gratuidade Regimental, dos últimos
    13 meses (a data vem do caminho do ficheiro, /AAAA/MM/)."""
    pag = baixar(EDITAIS, timeout=60).decode("utf-8", "replace")
    limite = (datetime.date.today() - datetime.timedelta(days=400)).strftime("%Y/%m")
    out = []
    for href, texto in re.findall(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', pag, re.S | re.I):
        t = limpo(_html.unescape(re.sub(r"<[^>]+>", " ", texto))).upper()
        m = re.search(r"/uploads/(\d{4}/\d{2})/", href)
        if not m or m.group(1) < limite:
            continue
        # 01/01/2027 (aprovado pelo responsável): o de 2027 chama-se «EDITAL VAGAS CURSOS DE APERFEIÇOAMENTO E
        # QUALIFICAÇÃO PROFISSIONAL 2027», sem «COMUNICADO DE VAGAS»; valem os dois nomes.
        vagas = "COMUNICADO DE VAGAS" in t or re.search(r"EDITAL\s+(?:DE\s+)?VAGAS", t)
        if "ERRATA" in t or "MULHERES" in t or not vagas or "APERFEI" not in t:
            continue
        out.append((t, _html.unescape(href)))
    return list(dict.fromkeys(out))


def ler_pdf(dados):
    """(texto, [linhas das tabelas]) do PDF."""
    import pdfplumber
    texto, linhas = [], []
    with pdfplumber.open(io.BytesIO(dados)) as pdf:
        for p in pdf.pages:
            texto.append(p.extract_text() or "")
            for t in p.extract_tables():
                linhas += [[limpo(c) for c in row] for row in t]
    return "\n".join(texto), linhas


def turmas_das_tabelas(linhas):
    """[turma] a partir das linhas das tabelas. Linha de turma: tem uma célula com data (o período); antes dela vêm o
    nome e a carga horária; depois, as vagas, a modalidade, o turno e o município. As linhas com «SENAI …» marcam a
    unidade das turmas que vêm a seguir."""
    out, unidade = [], ""
    for row in linhas:
        cel = [c for c in row if c]
        if not cel:
            continue
        if len(cel) == 1 and re.match(r"SENAI\b", cel[0], re.I):
            unidade = cel[0]
            continue
        p = next((i for i, c in enumerate(cel) if DATA.search(c)), None)
        if p is None or p < 2 or not re.fullmatch(r"\d{1,4}", cel[p - 1]):
            continue
        datas = [iso(m) for m in DATA.finditer(cel[p])]
        resto = cel[p + 1:]
        vagas = resto[0] if resto and re.fullmatch(r"\d{1,4}", resto[0]) else ""
        resto = resto[1:] if vagas else resto
        modalidade = next((c for c in resto if MODALIDADE.search(c)), "")
        turno = next((c for c in resto if TURNOS.search(c) and c != modalidade), "")
        municipio = next((c for c in reversed(resto) if c not in (modalidade, turno)), "")
        out.append({"nome": nome_proprio(" ".join(cel[:p - 1])), "carga": f"{int(cel[p - 1])} horas",
                    "ini": datas[0], "fim": datas[-1], "vagas": vagas, "modalidade": modalidade,
                    "turno": turno.capitalize() if turno.upper() == turno else turno,
                    "cidade": cidade_propria(municipio), "unidade": cidade_propria(unidade).replace("Senai", "SENAI"),
                    "linha": " | ".join(cel)[:300]})
    return out


def auditar(c):
    p = []
    if len(c["nome"]) < 4:
        p.append("a turma não tem nome")
    if not c["ini"]:
        p.append("sem data de início")
    elif c["fim"] < c["ini"]:
        p.append(f"a data final ({c['fim']}) é anterior ao início ({c['ini']})")
    if not c["cidade"]:
        p.append("a turma não indica o município")
    if not c["prazo"]:
        p.append("sem prazo de inscrição (a frase do prazo não está no comunicado)")
    return p


def ler_estado():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    seco = bool(os.environ.get("SECO"))
    base = None if seco else Base()
    if base:
        carregar_config(base)
        garantir_aba(base)
    hoje = hoje_ceara()
    estado = ler_estado()
    try:
        lista = comunicados()
    except Exception as e:  # noqa: BLE001
        print(f"SENAI ES: a página de editais não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if base:
            registar_pendencia(base, f"SENAI ES: a página de editais não abriu ({type(e).__name__}).",
                               "Se a página abre no seu navegador.", EDITAIS, origem="senai_es.py")
            base.guardar()
        return 0
    principal, regras = None, {}
    lidos = []
    for titulo, url in lista:
        try:
            if url not in estado:
                texto, linhas = ler_pdf(baixar(url, timeout=90))
                estado[url] = {"titulo": titulo, "lido": hoje, "turmas": turmas_das_tabelas(linhas),
                               "regras": {"gratuito": citacao_valida(FRASE_GRATUIDADE, texto),
                                          "ordem": citacao_valida(FRASE_ORDEM, texto),
                                          "prazo": citacao_valida(FRASE_PRAZO, texto),
                                          "documentos": citacao_valida(FRASE_DOCUMENTOS, texto)},
                               "matricula": (re.findall(r"https://(?:cursosgratuitos|loja)\.senaies\.com\.br/?", texto)
                                             or [""])[0]}
        except Exception as e:  # noqa: BLE001
            print(f"  ! {url}: {type(e).__name__}: {e}")
            continue
        info = estado[url]
        lidos.append((url, info))
        # as regras vêm do comunicado principal mais recente (os aditamentos só acrescentam turmas)
        if "ADITAMENTO" not in titulo and (principal is None or url > principal):
            principal, regras = url, info["regras"]
    estado = {u: v for u, v in estado.items() if u in {x[1] for x in lista}}
    if not seco:
        with open(ESTADO, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=1)
    gratuito, ordem, com_prazo = regras.get("gratuito"), regras.get("ordem"), regras.get("prazo")
    matricula_padrao = next((i["matricula"] for u, i in sorted(lidos, reverse=True) if i.get("matricula")), "")
    turmas = []
    for url, info in lidos:
        for c in info["turmas"]:
            prazo = ""
            if com_prazo and c["ini"]:
                prazo = (datetime.date.fromisoformat(c["ini"]) - datetime.timedelta(days=DIAS_ANTES)).isoformat()
            situacao = "Aberta" if prazo and hoje <= prazo else "Encerrada"
            turmas.append(dict(c, pdf=url, prazo=prazo, situacao=situacao,
                               matricula=info.get("matricula") or matricula_padrao))
    abertas = [t for t in turmas if t["situacao"] == "Aberta"]
    print(f"SENAI ES: {len(lista)} comunicados e aditamentos; {len(turmas)} turmas lidas, {len(abertas)} abertas; "
          f"comunicado principal: {principal or 'nenhum'}; gratuidade {'conferida' if gratuito else 'NÃO conferida'}; "
          f"ordem de chegada {'conferida' if ordem else 'não'}; prazo {'conferido' if com_prazo else 'não'}.")
    if seco:
        for t in turmas:
            print(f"  {t['nome'][:45]} | {t['unidade']} | {t['cidade']} | {t['carga']} | aulas {t['ini']} a {t['fim']} | "
                  f"prazo {t['prazo'] or '?'} | {t['situacao']} | {t['vagas'] or '?'} vagas | {t['modalidade']} | "
                  f"{t['turno']} | {'; '.join(auditar(t)) or 'ok'}")
        return 0
    if not gratuito or not ordem:
        registar_pendencia(base, "SENAI ES: a frase de gratuidade ou a de ordem de chegada não está no comunicado principal; "
                                 "as turmas novas não são publicadas.",
                           "Se saiu um comunicado novo com outro texto (o de 2027 sai em dezembro).",
                           principal or EDITAIS, origem="senai_es.py")

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(EDITAIS)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(SITE + "/wp-content/uploads/")}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    for c in turmas:
        k = chave(c["nome"])
        if k in ocultos:
            continue
        link = f"{c['pdf']}#{slug(c['nome'])[:40]}-{c['ini']}-{slug(c['turno'])}-{slug(c['cidade'])}"
        if link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(c)
        situacao = c["situacao"]
        semi = re.search(r"EAD|80", c["modalidade"], re.I)
        campos = {
            "Título na fonte": c["nome"], "Unidade na fonte": c["unidade"], "Unidade": "", "Cidade": c["cidade"],
            "Link de matrícula": c["matricula"] or EDITAIS, "Início": c["ini"], "Fim": c["fim"], "Horário": c["turno"],
            "Dias": "", "Carga horária": c["carga"], "Vagas": c["vagas"], "Prazo de inscrição": c["prazo"],
            "Idade mínima": "", "Escolaridade": "", "Documentos": DOCUMENTOS if regras.get("documentos") else "",
            "Mais informações": (f"Inscrição pela internet ({c['matricula'] or 'site do SENAI ES'}) até {br(c['prazo'])}, "
                                 f"ou presencial na secretaria do {c['unidade'] or 'SENAI'}; vagas por ordem de chegada."
                                 + (" Curso a distância com encontros presenciais obrigatórios na unidade (cerca de 20% "
                                    "da carga horária)." if semi else "")
                                 + " A escolaridade exigida depende do curso: confirme na unidade."),
            "Local na fonte": c["unidade"] or c["cidade"], "Modo de inscrição": "ambos", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": f"quadro de vagas ({c['pdf']}): «{c['linha']}»"[:900],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (nome, datas, município e prazo do comunicado oficial do SENAI ES).",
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
        elif situacao == "Aberta":
            curso = cursos.get(k)
            if not curso:
                novo = {
                    "ID": id_curso(EDITAIS, c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                    "Link": EDITAIS, "Local": "BR-ES", "Modalidade": "presencial", "País": "BR",
                    "Região": "Espírito Santo", "Cidade": "", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades("", c["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": REQUISITO_RENDA if gratuito else "",
                    "Certificado": "desconhecido", "Inscrições até": "", "Início": "", "Duração": c["carga"],
                    "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                    "Notas": "", "Como me inscrever": "",
                    "Nota da verificação": f"{hoje}: curso criado a partir de uma turma do comunicado de vagas da "
                                           f"Gratuidade Regimental do SENAI ES.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto",
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({principal})" if gratuito else "",
                        f"ordem de chegada: «{FRASE_ORDEM}» ({principal})" if ordem else "",
                        f"prazo: «{FRASE_PRAZO}» ({principal})" if com_prazo else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "",
                                                                "renda" if gratuito else ""] if x),
                    "Renda máxima": REQUISITO_RENDA if gratuito else "",
                    "O que falta confirmar": "" if gratuito else "O comunicado oficial não diz que o curso é gratuito.",
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)
        if situacao == "Aberta" or ex:
            print(f"  {'·' if ex else '+'} {c['nome'][:45]} | {c['cidade']} | aulas {c['ini']} | prazo {c['prazo'] or '?'} "
                  f"| {situacao}" + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))

    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu dos comunicados de vagas do SENAI ES."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)

    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or "") and ordem)
    nota = (f"{hoje}: publicado automaticamente: turma aberta aprovada na auditoria, gratuidade e ordem de chegada "
            f"escritas no comunicado oficial do SENAI ES.")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        sits = por_curso.get(r["ID"].strip(), [])
        campos = {}
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        nova = "Aberto" if "Aberta" in sits else "Encerrado"
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        if sits:
            campos["Última verificação"] = hoje
        if campos:
            alteracoes_cursos.append((r["_linha"], campos))

    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    if historico and HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    print(f"\nSENAI ES: {len(turmas)} turmas lidas; {len(novas)} turmas novas, {len(alteracoes)} atualizadas; "
          f"{len(cursos_novos)} cursos novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
