"""Qualifica Paraná (SENAI PR e Governo do Paraná; cursos gratuitos nas Escolas Móveis), lido da lista pública, sem
Claude (15/12/2026).

A página https://www.senaipr.org.br/qualifica-parana/ lê as turmas de uma lista pública em JSON:
https://back-projetoseducacionais.azurewebsites.net/courses/details (a mesma do vigia). Cada item é uma turma: curso,
cidade, carga horária, idade mínima, horário, vagas, texto «about» e as datas. Atenção: os campos «registrationStart»
e «registrationEnd» são as datas das AULAS (a página da turma escreve «Datas e Horários das aulas: 27/01 a 05/03»),
não as da inscrição. A página de cada turma é
https://senaiprojetoseducacionais.sistemafiep.org.br/course-information/pre/<id>.

Regras (decisão do responsável, 12/12/2026, ver HISTORICO.md):
- um curso por curso e cidade (M8, M28); o link do curso é a página da primeira turma;
- o botão «Cadastre-se agora» da página da turma vale como prova de inscrição aberta (I3); o prazo é a véspera do
  início das aulas;
- a página não diz como as vagas são preenchidas: vai em «O que falta confirmar» (I5);
- gratuidade: frase da página do programa, conferida por código a cada leitura; sem ela, nada novo é publicado.
Curso que sai da lista fica com as inscrições «Encerrado». Cursos Ocultos ou revistos por uma pessoa não são mexidos.
"""
import datetime
import json
import os
import re
import sys

from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, com_turno, registar_pendencia, sim, texto_de_html
from comum import baixar
from cursos import id_curso

API = "https://back-projetoseducacionais.azurewebsites.net/courses/details"
PROGRAMA = "https://www.senaipr.org.br/qualifica-parana/"
TURMA = "https://senaiprojetoseducacionais.sistemafiep.org.br/course-information/pre/"
ENTIDADE = "SENAI Paraná (Qualifica Paraná)"
FRASE_GRATUIDADE = "Sim. Os cursos oferecidos pelo Qualifica Paraná, são totalmente gratuitos."
REGRAS_FIXAS = ["Não serão aceitas pré-inscrições de servidores públicos ocupantes de cargos comissionados ou estatutários.",
                "Por enquanto é possível participar apenas de um curso do Qualifica Paraná e caso você já tenha "
                "participado de algum curso do projeto em anos anteriores não é possível se inscrever."]


def norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def data(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10])
    except ValueError:
        return None


def br(d):
    return d.strftime("%d/%m") if d else ""


def turno(hora):
    try:
        h = int(str(hora).split(":")[0])
    except ValueError:
        return ""
    return "Manhã" if h < 12 else "Tarde" if h < 18 else "Noite"


def texto_limpo(t):
    return re.sub(r"\s+", " ", re.sub(r"\*+", "", t or "")).strip()


def apresentacao(about):
    """Os parágrafos do «about» antes das regras (servidores, idade, vagas, convocação)."""
    partes = []
    for p in re.split(r"\n\s*\n", about or ""):
        p = texto_limpo(p)
        if not p or re.search(r"servidores p[úu]blicos|idade m[íi]nima|vagas ofertadas|convocad|inscreva-se", p, re.I):
            continue
        partes.append(p if p.endswith((".", "!", "?")) else p + ".")
    return " ".join(partes)[:420]


def ler():
    itens = json.loads(baixar(API, timeout=60).decode("utf-8", "replace"))
    grupos = {}
    for x in itens:
        if x.get("isDeleted"):
            continue
        nome, cidade = (x.get("courseName") or "").strip(), (x.get("courseCity") or "").strip()
        # «Curitiba  (Bairro CIC)», «Curitiba (Tatuquara)»: a cidade é a parte antes dos parênteses; o bairro fica
        # na descrição
        bairro = (re.search(r"\((?:Bairro\s+)?([^)]+)\)", cidade) or [None, ""])[1].strip()
        cidade = re.sub(r"\s*\(.*?\)\s*", " ", cidade).strip()
        x["_bairro"] = bairro
        if not nome or not cidade or not x.get("id"):
            continue
        grupos.setdefault((nome, cidade), []).append(x)
    return itens, grupos


def resumo(nome, cidade, turmas, hoje):
    turmas = sorted(turmas, key=lambda t: (str(t.get("registrationStart")), str(t.get("startTime"))))
    t0 = turmas[0]
    ini = data(t0.get("registrationStart"))
    fins = [d for d in (data(t.get("registrationEnd")) for t in turmas) if d]
    m = re.search(r"Vagas ofertadas:\s*(\d+)\s*por turno", texto_limpo(t0.get("about")), re.I)
    horarios = []
    for t in turmas:
        h = f"{turno(t.get('startTime'))}, das {t.get('startTime')} às {t.get('endTime')}"
        d1, d2 = data(t.get("registrationStart")), data(t.get("registrationEnd"))
        h += f", de {br(d1)} a {br(d2)}" if d1 and d2 else ""
        if h not in horarios:
            horarios.append(h)
    return {
        "nome": nome, "cidade": cidade, "turmas": turmas, "link": TURMA + t0["id"], "ini": ini,
        "fim": max(fins) if fins else None, "prazo": (ini - datetime.timedelta(days=1)) if ini else None,
        "ch": t0.get("courseWorkload") or "", "idade": t0.get("minAge") or "", "vagas_turno": m.group(1) if m else "",
        "horarios": horarios, "turnos": sorted({turno(t.get("startTime")) for t in turmas if turno(t.get("startTime"))}),
        "bairro": t0.get("_bairro", ""), "texto": apresentacao(t0.get("about")), "bolsa": bool((t0.get("project") or {}).get("hasFinancialAid")),
    }


def auditar(c, hoje):
    p = []
    if not c["ini"]:
        p.append("sem data de início das aulas")
    elif c["prazo"] < hoje:
        p.append("as aulas já começaram ou começam amanhã")
    if c["fim"] and c["ini"] and c["fim"] < c["ini"]:
        p.append("o fim das aulas é antes do início")
    if not c["ch"]:
        p.append("sem carga horária")
    return p


def curso_novo(c, hoje, gratuito):
    h = f"{c['ch']} horas" if c["ch"] else ""
    descricao = (f"Curso gratuito do SENAI Paraná pelo Qualifica Paraná, em {c['cidade']}"
                 + (f" (bairro {c['bairro']})" if c["bairro"] else "") + ", nas Escolas Móveis (carretas). "
                 f"{c['texto']} " + (f"São {h}. " if h else "")
                 + ("Turmas: " if len(c["horarios"]) > 1 else "Turma: ") + "; ".join(c["horarios"]) + ". "
                 + (f"A partir de {c['idade']} anos. " if c["idade"] else "")
                 + "A inscrição é pela internet, no site do SENAI PR, e a confirmação chega por e-mail.")
    evid = [f"gratuito: «{FRASE_GRATUIDADE}» ({PROGRAMA})" if gratuito else "",
            f"data: «início das aulas {c['ini'].isoformat()}» ({API}, campo registrationStart da turma {c['turmas'][0]['id']})"
            if c["ini"] else "",
            f"idade: «minAge {c['idade']}» ({API})" if c["idade"] else "",
            f"vagas: «Vagas ofertadas:{c['vagas_turno']} por turno» ({API})" if c["vagas_turno"] else "",
            f"duração: «courseWorkload {c['ch']}» ({API})" if c["ch"] else "",
            f"cidade: «courseCity {c['cidade']}» ({API})"]
    # o ID leva a cidade: as Escolas Móveis mudam de cidade e a turma fica com o mesmo link (19/12/2026)
    return {
        "ID": id_curso(c["link"], f"{c['nome']}|{c['cidade']}"), "Estado": "Publicado" if gratuito else "Rever", "Título": c["nome"][:200],
        "Entidade": ENTIDADE, "Link": c["link"], "Local": "BR-PR", "Modalidade": "presencial", "País": "BR",
        "Região": "Paraná", "Cidade": c["cidade"], "Descrição": descricao[:900], "Origem da descrição": "Resumo",
        "Necessidades": "profissao, emprego", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "\n".join(([f"Idade mínima: {c['idade']} anos"] if c["idade"] else []) + REGRAS_FIXAS),
        "Certificado": "desconhecido", "Inscrições até": c["prazo"].isoformat() if c["prazo"] else "",
        "Início": c["ini"].isoformat() if c["ini"] else "", "Duração": h, "Link verificado": "SIM",
        "Primeiro visto": hoje.isoformat(), "Última verificação": hoje.isoformat(), "Origem": "página oficial",
        "Notas": f"{hoje.isoformat()}: criado pelo leitor qualifica_pr.py (lista pública do Qualifica Paraná, "
                 f"{len(c['turmas'])} turma(s)).",
        "Como me inscrever": "1. Abra a página da turma e clique em «Cadastre-se agora» (é preciso criar um cadastro no "
                             "site do SENAI PR).\n2. Escolha a cidade, o curso e o turno e preencha a pré-inscrição.\n"
                             "3. Aguarde por e-mail a confirmação: convocação, início das aulas, local e documentos.\n"
                             "4. Só se pode fazer um curso do Qualifica Paraná; quem já fez um em anos anteriores não "
                             "pode se inscrever.",
        "Nota da verificação": f"{hoje.isoformat()}: lido da lista pública do Qualifica Paraná; a inscrição aberta vale "
                               f"pelo botão «Cadastre-se agora» (decisão do responsável, 12/12/2026, I3).",
        **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(e for e in evid if e), "Campos comprovados": ", ".join(
            [k for k, e in zip(["gratuito", "data", "idade", "vagas", "duração", "cidade"], evid) if e]
            + (["turno"] if c["turnos"] else [])),
        "O que falta confirmar": "A página não diz o prazo de inscrição nem como as vagas são preenchidas (só que a "
                                 "confirmação da seleção chega por e-mail e que pode haver convocação até 6 dias depois "
                                 "do início das aulas). O prazo usado é a véspera do início das aulas, pelo botão "
                                 "«Cadastre-se agora» (decisão do responsável, 12/12/2026). Não se sabe se o certificado "
                                 "é gratuito.",
        "Idade mínima": str(c["idade"] or ""), "Turno": ", ".join(c["turnos"]), "Página do curso": c["link"],
        "Destino do link": "curso",
    }


def main():
    seco = bool(os.environ.get("SECO"))
    hoje = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).date()
    try:
        itens, grupos = ler()
    except Exception as e:  # noqa: BLE001
        print(f"Qualifica Paraná: a lista pública não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if not seco:
            registar_pendencia(Base(), f"Qualifica Paraná: a lista pública não abriu ({type(e).__name__}).",
                               "Se a página do programa abre no seu navegador.", PROGRAMA, origem="qualifica_pr.py")
        return 0
    try:
        gratuito = citacao_valida(FRASE_GRATUIDADE, texto_de_html(baixar(PROGRAMA, timeout=60)))
    except Exception as e:  # noqa: BLE001
        print(f"Qualifica Paraná: a página do programa não abriu ({type(e).__name__}); a gratuidade fica por conferir.")
        gratuito = False
    resumos = {(norm(n), norm(c)): resumo(n, c, t, hoje) for (n, c), t in grupos.items()}
    print(f"Qualifica Paraná: {len(itens)} turmas, {len(resumos)} cursos por cidade; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'}.")
    if seco:
        for c in resumos.values():
            print(f"  {c['nome'][:45]} | {c['cidade']} | {len(c['turmas'])} turma(s) | aulas {c['ini']} a {c['fim']} | "
                  f"prazo {c['prazo']} | {'; '.join(auditar(c, hoje)) or 'ok'}")
        return 0
    base = Base()
    carregar_config(base)
    linhas = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Entidade") or "").strip() == ENTIDADE]
    existentes = {(norm(r.get("Título")), norm(r.get("Cidade"))): r for r in linhas}
    alteracoes, novos = [], []
    for k, c in resumos.items():
        problemas = auditar(c, hoje)
        r = existentes.get(k)
        if r:
            if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
                continue
            campos = {"Última verificação": hoje.isoformat()}
            prazo = c["prazo"].isoformat() if c["prazo"] else ""
            if prazo and prazo != (r.get("Inscrições até") or "") and not problemas:
                campos["Inscrições até"] = prazo
                campos["Início"] = c["ini"].isoformat()
            sit = "Encerrado" if problemas else "Aberto"
            if sit != (r.get("Situação das inscrições") or ""):
                campos["Situação das inscrições"] = sit
            campos.update(com_turno(r, ", ".join(c["turnos"])))
            alteracoes.append((r["_linha"], campos))
            print(f"  · {c['nome'][:45]} | {c['cidade']} | {sit}")
        elif not problemas:
            novo = curso_novo(c, hoje, gratuito)
            novos.append(novo)
            print(f"  + {c['nome'][:45]} | {c['cidade']} | {novo['Estado']}")
    for k, r in existentes.items():
        if k not in resumos and r.get("Estado") != "Oculto" and not (r.get("Revisto por pessoa") or "").strip() \
                and (r.get("Situação das inscrições") or "") != "Encerrado":
            alteracoes.append((r["_linha"], {"Situação das inscrições": "Encerrado",
                                             "Última verificação": hoje.isoformat()}))
            print(f"  - {r.get('Título', '')[:45]} | {r.get('Cidade', '')} | saiu da lista")
    if novos and not gratuito:
        registar_pendencia(base, "Qualifica Paraná: a frase de gratuidade não foi achada na página do programa; os "
                                 "cursos novos ficaram em Rever.", "Se o programa continua gratuito.", PROGRAMA,
                           origem="qualifica_pr.py")
    if os.environ.get("ENSAIO_PLANILHA"):  # lê a planilha e mostra o que faria, sem gravar
        print(f"\nENSAIO: {len(alteracoes)} atualizações e {len(novos)} cursos novos (nada gravado).")
        return 0
    base.atualizar("Cursos", alteracoes)
    base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"\nQualifica Paraná: {len(alteracoes)} cursos atualizados, {len(novos)} novos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
