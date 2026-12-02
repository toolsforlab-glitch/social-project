"""Cursos do Qualifica SP (Governo do Estado de São Paulo, Secretaria de Desenvolvimento Econômico), lidos da busca
pública do Portal Trampolim, sem Claude.

Porquê (2/12/2026): o responsável pediu para cobrir a Grande São Paulo (Guarulhos, Osasco, ABC, Itaquaquecetuba…),
onde a base quase não tinha cursos. O Qualifica SP abre ciclos de cursos presenciais gratuitos a cada duas ou três
semanas, em 25 a 84 municípios paulistas, e cursos on-line para todo o estado. A busca do portal
(https://www.trampolim.sp.gov.br/pt/busca/) usa uma API pública que abre a partir do GitHub (sonda de 2/12/2026):
/api/v1/courses/search/ com status=available (só cursos com inscrições abertas). Cada curso tem página própria
(/pt/curso/<uuid>/), servida já com o texto (carga horária, formato, turno, requisitos).

Regras:
- gratuito: a frase das perguntas frequentes da página inicial do portal, conferida por código a cada leitura
  (FRASE_GRATIS); sem ela, nada é publicado e fica uma pendência;
- um curso por página (uuid); presencial: Cidade = as cidades das moradas da busca; on-line: aberto a quem mora no estado;
- «Inscrições até» e «Início» vêm da busca (inscription_ends_at, starts_at); curso que sai da busca ou cujo prazo passou
  fica «Encerrado»;
- requisitos copiados da página do curso, sem reescrever (regra do responsável de 25/11);
- a página não diz como se preenchem as vagas nem se o certificado tem custo: fica escrito em «O que falta confirmar»;
- a inscrição pede conta gov.br (é a própria pessoa que entra; nós nunca entramos em nome de ninguém).
"""
import datetime
import hashlib
import json
import re
import sys
import urllib.parse

from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar
from turmas import hoje_ceara, necessidades

SITE = "https://www.trampolim.sp.gov.br"
BUSCA = SITE + "/api/v1/courses/search/"
INICIO = SITE + "/pt/"
ENTIDADE = "Governo de São Paulo – Qualifica SP (Portal Trampolim)"
FRASE_GRATIS = "A utilização da Plataforma bem como seus benefícios são gratuitos para qualquer cidadão"
FONTE = "qualifica_sp"
# aviso das páginas dos cursos Empreenda (lido a 2/12/2026): o perfil do empreendedor conta para a chamada
PRIORIDADE = "é um dos critérios de priorização para chamada nos cursos"


def json_de(url):
    return json.loads(baixar(url, timeout=40).decode("utf-8", "replace"))


def busca():
    itens, pagina = [], 1
    while pagina <= 40:
        q = urllib.parse.urlencode({"smart_filter": "false", "q": "", "type": "course", "order_by": "latest",
                                    "page": pagina, "page_limit": 50, "status": "available"})
        r = json_de(f"{BUSCA}?{q}")
        dados = r.get("data") or []
        itens += dados
        if not dados or not r.get("next"):
            return itens
        pagina += 1
    return itens


def valores(lista):
    return [str(x.get("value") or "").strip() for x in (lista or []) if isinstance(x, dict) and x.get("value")]


def cidades_de(c):
    nomes = []
    for a in c.get("address") or []:
        if isinstance(a, dict) and (a.get("city") or "").strip():
            nomes.append(a["city"].strip())
    for d in c.get("dynamics_cities") or []:
        n = d.get("name") or d.get("city") or d.get("value") if isinstance(d, dict) else d
        if n and str(n).strip():
            nomes.append(str(n).strip())
    vistos, saida = set(), []
    for n in nomes:
        k = n.lower()
        if k not in vistos:
            vistos.add(k)
            saida.append(n)
    return saida


def requisitos_da_pagina(url):
    """Texto entre «Requisitos para participar» e o formulário (perfil, turno ou «Inscreva-se»)."""
    texto = texto_de_html(baixar(url, timeout=40))
    m = re.search(r"Requisitos para participar\s*(.*?)\s*(?:Perfil d|Turno Selecione|Selecione um|Inscreva-se|Vagas de emprego)",
                  texto, re.S)
    return texto, limpar_requisitos(m.group(1).strip() if m else "")


def limpar_requisitos(t):
    """Os requisitos acabam antes do aviso do formulário («Atenção! Você está se inscrevendo…»), que não é requisito."""
    return re.split(r"\s*Atenção!", t or "", maxsplit=1)[0].strip()


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    try:
        cursos = busca()
        gratuito = citacao_valida(FRASE_GRATIS, texto_de_html(baixar(INICIO, timeout=40)))
    except Exception as e:  # noqa: BLE001
        print(f"Qualifica SP: a busca do Portal Trampolim não abriu ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Qualifica SP (Portal Trampolim): a busca de cursos não abriu ({type(e).__name__}).",
                           "Se a busca de cursos abre no seu navegador.", SITE + "/pt/busca/", origem="qualifica_sp.py")
        base.guardar()
        return 0
    print(f"Qualifica SP: {len(cursos)} cursos com inscrições abertas na busca do Portal Trampolim; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'}.")
    if not gratuito:
        registar_pendencia(base, "Qualifica SP (Portal Trampolim): a frase da gratuidade mudou; nada publicado.",
                           "Se os cursos continuam gratuitos (perguntas frequentes da página inicial).", INICIO,
                           origem="qualifica_sp.py")

    linhas = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(SITE + "/pt/curso/")]
    por_link = {r["Link"].strip(): r for r in linhas}
    abertos = {}
    for c in cursos:
        uuid = str(c.get("course_uuid") or "").strip()
        if not uuid or not c.get("name"):
            continue
        abertos[f"{SITE}/pt/curso/{uuid}/"] = c

    alteracoes, novos, cidades_todas = [], [], set()
    # 1. cursos já na planilha: continuam abertos?
    for link, r in por_link.items():
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        c = abertos.get(link)
        prazo = (c or {}).get("inscription_ends_at") or ""
        conserto = {}
        for col in ("Condição de acesso", "Requisitos"):
            if "Atenção!" in (r.get(col) or ""):
                conserto[col] = limpar_requisitos(r[col])
        if "Atenção!" in (r.get("Evidência") or ""):
            conserto["Evidência"] = re.sub(r"\s*Atenção!.*?»", "»", r["Evidência"], flags=re.S)
        situacao = "Aberto" if c and (not prazo or prazo >= hoje) else "Encerrado"
        campos = dict(conserto)
        if situacao != r.get("Situação das inscrições"):
            campos["Situação das inscrições"] = situacao
        if c:
            campos["Última verificação"] = hoje
            if prazo and prazo != r.get("Inscrições até"):
                campos["Inscrições até"] = prazo
        if campos:
            alteracoes.append((r["_linha"], campos))
    # 2. cursos novos
    for link, c in abertos.items():
        if link in por_link:
            continue
        prazo, inicio = c.get("inscription_ends_at") or "", c.get("starts_at") or ""
        if prazo and prazo < hoje:
            continue
        titulo = re.sub(r"\s+", " ", c["name"]).strip()
        formatos = valores(c.get("course_format"))
        presencial = any("presencial" in f.lower() for f in formatos)
        online = any(f.lower() in ("online", "on-line", "remoto", "ead") for f in formatos)
        cidades = cidades_de(c) if presencial else []
        if presencial and not cidades:
            print(f"  ! {titulo[:60]}: presencial sem cidade na busca; fica para depois.")
            continue
        cidades_todas.update(cidades)
        horas = "/".join(str(h) for h in (c.get("workload") or []) if h)
        turno = ", ".join(valores(c.get("shift")))
        publico = ", ".join(valores(c.get("age_group")))
        try:
            texto, requisitos = requisitos_da_pagina(link)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {titulo[:60]}: a página do curso não abriu ({type(e).__name__}).")
            continue
        prioridade = PRIORIDADE if citacao_valida(PRIORIDADE, texto) else ""
        if not citacao_valida(titulo, texto):
            print(f"  ! {titulo[:60]}: o título não está na página do curso; fica para depois.")
            continue
        req_linhas = [x.strip() for x in re.split(r"\s{2,}|(?<=[a-z])\s(?=(?:Escolaridade|Ser |Ter |Idade|Estar ))", requisitos)
                      if x.strip() and x.strip() != publico]
        reside = next((x for x in req_linhas if re.search(r"resid|morar", x, re.I)), "")
        m_idade = re.search(r"(\d{2})\s*anos", requisitos)
        m_esc = re.search(r"Escolaridade m[íi]nima:\s*([^.;]+?)(?=\s+Ser |\s+Ter |$)", requisitos)
        modalidade = "presencial" if presencial and not online else ("misto" if presencial else "online")
        evid = [f"gratuito: «{FRASE_GRATIS}» ({INICIO}; perguntas frequentes do portal, conferida por código)" if gratuito else "",
                f"data: inscrições até {prazo} e início {inicio} (busca pública do Portal Trampolim, {SITE}/pt/busca/)",
                f"duração: «Carga Horária {horas} horas» ({link})" if horas and citacao_valida(f"{horas} horas", texto) else "",
                f"turno: «{turno}» ({link})" if turno else "",
                f"escolaridade: «{m_esc.group(0)}» ({link})" if m_esc else "",
                f"público: «{reside}» ({link})" if reside else "",
                f"seleção: «{prioridade}» ({link}; aviso do formulário do empreendedor)" if prioridade else ""]
        comp = [x for x, ok in [("gratuito", gratuito), ("data", bool(prazo)), ("duração", bool(evid[2])),
                                ("turno", bool(turno)), ("escolaridade", bool(m_esc)), ("público", bool(reside)),
                                ("seleção", bool(prioridade))] if ok]
        onde = ", ".join(cidades) if cidades else "on-line, para quem mora no estado de São Paulo"
        linha = {
            "ID": "C-" + hashlib.sha1(f"{link}|{titulo.lower()}".encode()).hexdigest()[:8],
            "Estado": "Publicado" if gratuito and prazo else "Novo", "Título": titulo[:200], "Entidade": ENTIDADE,
            "Link": link, "Local": "BR-SP", "Modalidade": modalidade, "País": "BR", "Região": "São Paulo",
            "Cidade": ", ".join(cidades), "Descrição": (c.get("description") or "").strip()[:500],
            "Origem da descrição": "Texto da página" if c.get("description") else "",
            "Necessidades": necessidades(c.get("area_interest") or "", titulo), "Perfis": "todos",
            "Condição de acesso": reside[:200], "Requisitos": "\n".join(req_linhas)[:1200],
            "Idade mínima": m_idade.group(1) if m_idade else "", "Escolaridade mínima": m_esc.group(1).strip() if m_esc else "",
            "Renda máxima": "", "Turno": turno, "Certificado": "desconhecido", "Inscrições até": prazo, "Início": inicio,
            "Duração": f"{horas} horas" if horas else "", "Link verificado": "SIM", "Primeiro visto": hoje,
            "Última verificação": hoje, "Origem": FONTE,
            "Notas": (f"{hoje}: Qualifica SP ({publico or 'modalidade não indicada'}), lido na busca pública do Portal Trampolim "
                      f"(qualifica_sp.py; pedido do responsável de 2/12/2026: cobrir a Grande São Paulo). Onde: {onde}."),
            "Como me inscrever": ("1. Abra a página do curso no Portal Trampolim.\n"
                                  "2. Clique em «Entrar com gov.br» e entre com a sua conta gov.br.\n"
                                  "3. Escolha o turno" + (" e o local" if presencial else "") + " e clique em «Inscreva-se».\n"
                                  f"4. As inscrições vão até {br(prazo)}; as aulas começam a {br(inicio)}."),
            **VERIFICACAO_INICIAL,
            "Nota da verificação": (f"{hoje}: publicado automaticamente: curso com inscrições abertas na busca oficial do Portal "
                                    "Trampolim e gratuidade escrita nas perguntas frequentes do portal (conferida por código)."),
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
            "Evidência": " | ".join(x for x in evid if x)[:1500], "Campos comprovados": ", ".join(comp),
            "Página do curso": link, "Destino do link": "curso",
            "O que falta confirmar": ("A página não diz se o certificado tem custo." if prioridade else
                                      "A página não diz como as vagas são preenchidas nem se o certificado tem custo."),
            "Matrícula (como o edital diz)": ("O perfil do empreendedor (formulário opcional na inscrição) "
                                              f"«{prioridade}»." if prioridade else ""),
            "Mudança a rever": "FALSE", "Antes de começar": "govbr",
        }
        novos.append(linha)
        print(f"  + {titulo[:60]} | {modalidade} | {onde[:80]} | até {prazo}")
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"Qualifica SP: {len(novos)} cursos novos ({sum(1 for n in novos if n['Estado'] == 'Publicado')} publicados), "
          f"{len(alteracoes)} atualizados; cidades: {len(cidades_todas)} ({', '.join(sorted(cidades_todas)[:15])}).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Qualifica SP: erro ({type(e).__name__}: {e}).")
        raise
