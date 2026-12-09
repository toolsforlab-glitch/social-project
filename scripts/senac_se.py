"""Turmas do Programa Senac de Gratuidade em Sergipe, lidas da lista pública do portal do PSG, sem Claude (9/12/2026).

O portal https://psg.se.senac.br (aplicação Next.js) lê os cursos de uma lista pública em JSON:
https://psg.se.senac.br/api/course/filter?page=N&limit=50 («items» e «meta» com o total de páginas). Cada item é uma
turma: título, código (2027.28.12), unidade e cidade, turno, dias da semana, carga horária, vagas, idade mínima,
escolaridade, público, início e fim das aulas e o período das inscrições on-line. A página de cada turma é
https://psg.se.senac.br/cursos/<id>. O vigia do Senac SE (vigiar.py) achou as primeiras 22 turmas a 9/12/2026; a lista
abre a partir do GitHub.

As datas vêm em UTC («2027-01-04T02:59:00.000Z» é 23h59 de 03/01 em Sergipe): o leitor converte para o horário de
Brasília (UTC−3). A página da turma mostra a hora em UTC (ex.: «até 04/01/2027, 02:59»), por isso o aviso da turma
explica o prazo certo.

Regras (as mesmas das outras fontes de turmas):
- situação pelas datas: «Por abrir» antes do início das inscrições; Aberta dentro do período; senão Encerrada; turma
  que sai da lista fica Encerrada;
- gratuidade: frase dos Termos de Uso do portal do PSG (api/configuration/policies), conferida por código a cada
  leitura;
- requisitos copiados dos campos da turma (idade mínima, escolaridade, público), sem reescrever;
- AUDITORIA antes de publicar: nome, prazo, início, cidade e datas coerentes.
"""
import datetime
import json
import os
import re
import sys

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://psg.se.senac.br"
LISTA = SITE + "/cursos"
API = SITE + "/api/course/filter?page={p}&limit=50"
TERMOS = SITE + "/api/configuration/policies"
ENTIDADE = "Senac Sergipe (Programa Senac de Gratuidade)"
FRASE_GRATUIDADE = "O PSG é uma iniciativa de inclusão social integralmente gratuita."
FRASE_RENDA = ("tem como objetivo oferecer cursos livres e técnicos de forma totalmente gratuita para pessoas cuja renda "
               "familiar per capita atenda aos critérios estabelecidos nas normas do programa")
TURNOS = {"MANHA": "Manhã", "MANHÃ": "Manhã", "TARDE": "Tarde", "NOITE": "Noite", "INTEGRAL": "Integral"}
DIAS = {0: "domingo", 1: "segunda", 2: "terça", 3: "quarta", 4: "quinta", 5: "sexta", 6: "sábado"}


def local(utc):
    """«2027-01-04T02:59:00.000Z» → datetime no horário de Brasília (UTC−3); vazio se não houver data."""
    if not utc:
        return None
    try:
        d = datetime.datetime.strptime(str(utc)[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    return d - datetime.timedelta(hours=3)


def data(utc):
    d = local(utc)
    return d.date().isoformat() if d else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def dias_da_semana(lista):
    ds = sorted({int(x) for x in (lista or []) if str(x).isdigit()})
    if not ds:
        return ""
    if ds == [1, 2, 3, 4, 5]:
        return "segunda a sexta"
    if len(ds) > 2 and ds == list(range(ds[0], ds[-1] + 1)):
        return f"{DIAS[ds[0]]} a {DIAS[ds[-1]]}"
    return ", ".join(DIAS[d] for d in ds)


def descricao_curta(t):
    """Primeiras frases do «Sobre o Curso», até 500 letras, sem cortar no meio de uma frase."""
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t or "")).strip()
    if len(t) <= 500:
        return t
    corte = t[:500].rfind(". ")
    return t[:corte + 1] if corte > 120 else t[:500].rsplit(" ", 1)[0] + "…"


def ler_turmas():
    itens, p, paginas = [], 1, 1
    while p <= paginas and p <= 20:
        dado = json.loads(baixar(API.format(p=p), timeout=60).decode("utf-8", "replace"))
        itens += dado.get("items") or []
        paginas = int((dado.get("meta") or {}).get("totalPages") or 1)
        p += 1
    lidas = []
    for x in itens:
        u = x.get("unit") or {}
        cidade = (x.get("municipality") or u.get("city") or x.get("addr_city") or "").strip()
        if x.get("locationType") == "SENAC_UNIT":
            endereco = ", ".join(v for v in [u.get("street"), u.get("residence_number"), u.get("neighborhood")] if v)
            unidade = (u.get("unitName") or "").strip()
        else:
            endereco = ", ".join(v for v in [x.get("addr_street"), x.get("addr_number"), x.get("addr_neighborhood")] if v)
            unidade = ""
        lidas.append({
            "id": x.get("id", ""), "nome": (x.get("title") or "").strip(), "codigo": (x.get("code") or "").strip(),
            "cidade": cidade, "unidade": unidade, "endereco": endereco,
            "presencial": (x.get("type") or "").upper() == "PRESENCIAL",
            "turno": TURNOS.get((x.get("period_day") or "").upper(), (x.get("period_day") or "").title()),
            "dias": dias_da_semana(x.get("schooldays")), "ch": str(x.get("workload") or ""),
            "vagas": str(x.get("availablePosition") or ""), "idade": str(x.get("minAge") or ""),
            "escolaridade": (x.get("minimumEducation") or "").strip(), "publico": (x.get("targetAudience") or "").strip(),
            "ini": data(x.get("classPeriodStart")), "fim": data(x.get("classPeriodEnd")),
            "insc_ini": data(x.get("subscriptionStartDate")), "prazo": data(x.get("subscriptionEndDate")),
            "cancelada": bool(x.get("cancelledAt")), "descricao": descricao_curta(x.get("description")),
            "area": ((x.get("category") or {}).get("title") or "").strip(),
            "link": f"{LISTA}/{x.get('id', '')}"})
    return lidas


def auditar(c):
    p = []
    if not c["nome"]:
        p.append("a turma não tem nome")
    if not c["prazo"]:
        p.append("sem prazo de inscrição")
    if not c["ini"]:
        p.append("sem data de início")
    elif c["fim"] and c["fim"] < c["ini"]:
        p.append(f"a data final ({c['fim']}) é anterior ao início ({c['ini']})")
    if c["insc_ini"] and c["prazo"] and c["prazo"] < c["insc_ini"]:
        p.append("o fim das inscrições é antes do início")
    if c["prazo"] and c["ini"] and c["ini"] < c["prazo"]:
        p.append("as aulas começam antes do fim das inscrições")
    if not c["cidade"]:
        p.append("a turma não indica a cidade")
    if not c["presencial"]:
        p.append("a turma não é presencial (rever a modalidade)")
    return p


def main():
    seco = bool(os.environ.get("SECO"))
    base = None if seco else Base()
    if base:
        carregar_config(base)
        garantir_aba(base)
    hoje = hoje_ceara()
    try:
        lidas = ler_turmas()
        termos = json.loads(baixar(TERMOS, timeout=60).decode("utf-8", "replace"))
        texto_termos = texto_de_html(" ".join(str((v or {}).get("text", "")) if isinstance(v, dict) else str(v)
                                              for v in termos.values()).encode())
    except Exception as e:  # noqa: BLE001
        print(f"Senac Sergipe: o portal do PSG não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if base:
            registar_pendencia(base, f"Senac Sergipe (PSG): a lista de cursos não abriu ({type(e).__name__}).",
                               "Se a página abre no seu navegador.", LISTA, origem="senac_se.py")
            base.guardar()
        return 0
    gratuito = citacao_valida(FRASE_GRATUIDADE, texto_termos)
    renda = FRASE_RENDA if citacao_valida(FRASE_RENDA, texto_termos) else ""
    for c in lidas:
        if c["cancelada"] or (c["prazo"] and hoje > c["prazo"]):
            c["situacao"] = "Encerrada"
        elif c["insc_ini"] and hoje < c["insc_ini"]:
            c["situacao"] = "Por abrir"
        else:
            c["situacao"] = "Aberta" if c["prazo"] else "Encerrada"
    print(f"Senac Sergipe: {len(lidas)} turmas na lista do PSG; gratuidade {'conferida' if gratuito else 'NÃO conferida'}; "
          f"renda {'conferida' if renda else 'não'}.")
    if seco:
        for c in lidas:
            print(f"  {c['nome'][:45]} | {c['cidade']} | inscrições {c['insc_ini']} a {c['prazo']} | aulas {c['ini']} a "
                  f"{c['fim']} | {c['situacao']} | {'; '.join(auditar(c)) or 'ok'}")
        return 0
    if not gratuito:
        registar_pendencia(base, "Senac Sergipe (PSG): a frase de gratuidade saiu dos Termos de Uso do portal do PSG; "
                                 "as turmas novas não são publicadas.", "Se o PSG continua gratuito.",
                           LISTA, origem="senac_se.py")

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(LISTA)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(LISTA)}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    # a aba Turmas não tem «Inscrições abrem em»: a data vem da leitura de hoje (turmas que saíram não contam)
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado", "")
                    for l, t in existentes.items()}
    abre_em = {}
    for c in lidas:
        k = chave(c["nome"])
        if not c["nome"] or k in ocultos or not c["id"]:
            continue
        link = c["link"]
        if link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(c)
        situacao = c["situacao"]
        # «Inscrições de dd/mm/aaaa a …» no começo: é daí que o site tira a data de abertura (abertura_da_turma)
        prazo_txt = (f"Inscrições de {br(c['insc_ini'])} a {br(c['prazo'])}, pela internet, na página da turma (até 23h59 "
                     f"de {br(c['prazo'])}; a página do Senac mostra a hora sem o fuso de Brasília)") if c["insc_ini"] else \
            f"Inscrições até {br(c['prazo'])}, pela internet, na página da turma"
        campos = {
            "Título na fonte": (f"{c['codigo']} – " if c["codigo"] else "") + c["nome"], "Unidade na fonte": c["unidade"],
            "Unidade": "", "Cidade": c["cidade"], "Link de matrícula": link, "Início": c["ini"], "Fim": c["fim"],
            "Horário": c["turno"], "Dias": c["dias"], "Carga horária": f"{c['ch']} horas" if c["ch"] else "",
            "Vagas": c["vagas"], "Prazo de inscrição": c["prazo"], "Idade mínima": c["idade"],
            "Escolaridade": c["escolaridade"][:400], "Documentos": "",
            "Mais informações": (f"{prazo_txt}."
                                 + (f" Público: {c['publico']}." if c["publico"] else "")),
            "Local na fonte": ", ".join(v for v in [c["unidade"], c["endereco"], c["cidade"]] if v)[:300],
            "Modo de inscrição": "online", "Situação": situacao, "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"PSG do Senac Sergipe ({link}): «{c['nome']}; código {c['codigo']}; {c['unidade']}, {c['cidade']}; "
                          f"inscrições on-line {br(c['insc_ini'])} a {br(c['prazo'])}; aulas {br(c['ini'])} a {br(c['fim'])}; "
                          f"{c['vagas']} vagas; idade mínima {c['idade']}; escolaridade {c['escolaridade']}»")[:900],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (nome, prazo, datas e cidade da lista oficial do PSG do Senac Sergipe).",
        }
        ex = existentes.get(link)
        if ex:
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            elif not problemas and ex.get("Estado") == "Rever" and not (ex.get("Notas") or "").strip():
                campos["Estado"] = "Publicado"
            alteracoes.append((ex["_linha"], campos))
            curso = ex.get("Curso", "")
            estado_final[link] = (curso, situacao, campos.get("Estado", ex.get("Estado")) == "Publicado", c["insc_ini"])
        elif situacao in ("Aberta", "Por abrir"):
            curso = cursos.get(k)
            if not curso:
                reqs = "; ".join(x for x in [
                    f"Idade mínima: {c['idade']} anos" if c["idade"] else "",
                    f"Escolaridade: {c['escolaridade']}" if c["escolaridade"] else "", renda] if x)
                novo = {
                    "ID": id_curso(LISTA, c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                    "Link": LISTA, "Local": "BR-SE", "Modalidade": "presencial", "País": "BR", "Região": "Sergipe",
                    "Cidade": "", "Descrição": c["descricao"], "Origem da descrição": link if c["descricao"] else "",
                    "Necessidades": necessidades(c["area"], c["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": reqs[:500], "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": f"{c['ch']} horas" if c["ch"] else "", "Link verificado": "SIM", "Primeiro visto": hoje,
                    "Última verificação": hoje, "Origem": "turmas", "Notas": "", "Como me inscrever": "",
                    "Nota da verificação": f"{hoje}: curso criado a partir de uma turma da lista do PSG do Senac Sergipe.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Por abrir",
                    "Inscrições abrem em": "" if situacao == "Aberta" else c["insc_ini"],
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({TERMOS})" if gratuito else "",
                        f"renda: «{renda}» ({TERMOS})" if renda else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "renda" if renda else ""] if x),
                    "Renda máxima": "",
                    "O que falta confirmar": "" if gratuito else "Os Termos de Uso do portal não dizem mais que o PSG é gratuito.",
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas, c["insc_ini"])
        print(f"  {'·' if ex else '+'} {c['nome'][:45]} | {c['cidade']} | inscrições {c['insc_ini']} a {c['prazo'] or '?'} "
              f"| {situacao}" + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))

    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu da lista de cursos do portal do PSG do Senac Sergipe."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False, "")

    por_curso = {}
    for curso, sit, visivel, abre in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)
            if sit == "Por abrir" and abre:
                abre_em[curso] = min(abre_em.get(curso, abre), abre)

    def pode_publicar(r):
        sits = por_curso.get(str(r.get("ID", "")).strip(), [])
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and ("Aberta" in sits or "Por abrir" in sits) and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma aberta ou a abrir, aprovada na auditoria, e gratuidade escrita "
            f"nos Termos de Uso do portal do PSG do Senac Sergipe.")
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
        nova = "Aberto" if "Aberta" in sits else "Por abrir" if "Por abrir" in sits else "Encerrado"
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        abre = abre_em.get(r["ID"].strip(), "") if nova == "Por abrir" else ""
        if abre != (r.get("Inscrições abrem em") or ""):
            campos["Inscrições abrem em"] = abre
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
    print(f"\nSenac Sergipe: {len(lidas)} turmas lidas; {len(novas)} turmas novas, {len(alteracoes)} atualizadas; "
          f"{len(cursos_novos)} cursos novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
