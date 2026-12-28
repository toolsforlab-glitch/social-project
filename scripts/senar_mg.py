"""Cursos presenciais gratuitos do SENAR Minas, lidos da «Agenda de Cursos Programados» oficial, sem Claude (29/11/2026).
Entram pela regra I10 (cursos para quem trabalha no campo).

Fonte (abre a partir do GitHub):
- https://www.sistemafaemg.org.br/senar — frase de gratuidade, conferida por código a cada leitura: «O SENAR MINAS oferece
  mais de 300 cursos nas áreas de Formação Profissional Rural e Promoção Social, gratuitos e voltados para capacitação e
  qualidade de vida do produtor e trabalhador rural e suas famílias»;
- https://www.sistemafaemg.org.br/senar/cursos/agenda — a página pede os dados a /requisitar-cursos?pagina=N (JSON, 10
  turmas por página, «total» = número de turmas; cada pedido leva uns 7 segundos, e com quantidade=100 vêm 100 turmas
  por página). Cada turma: nome do curso (TarefaNomeCbo e TarefaNomePopular), área,
  início e fim, município, o sindicato ou entidade conveniada (onde se faz a inscrição), o telefone e, às vezes, o e-mail.
  A agenda cobre só as duas ou três semanas seguintes. A página aceita ?q=<nome>, que mostra só as turmas desse curso:
  é esse o link do curso.

Regras:
- uma turma por linha da agenda; aberta até à véspera do início (a agenda não diz até quando há inscrições nem se ainda
  há vagas: vai para «O que falta confirmar»);
- fora: áreas e cursos da ATeG (grupos fechados de produtores assistidos, E4), formação de analistas, técnicos, instrutores
  e mobilizadores (não são cursos para o público), Aprendizagem (Jovem Aprendiz, E13), Agrinho, Agro na Escola e
  Escolagro (escolas) e as campanhas («Campanha Higiene Pessoal», «Saúde Bucal - Campanha»: ações, não cursos);
- não se guardam os nomes nem os celulares do mobilizador e do instrutor (são pessoas, não a entidade): só o conveniado,
  o telefone e o e-mail dele;
- certificado «desconhecido» (a página não fala de certificado).
"""
import datetime
import json
import re
import sys
import time
import unicodedata
import urllib.parse

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://www.sistemafaemg.org.br"
PAGINA_SENAR = SITE + "/senar"
AGENDA = SITE + "/senar/cursos/agenda"
DADOS = SITE + "/requisitar-cursos?quantidade=100&pagina={}"
FRASE_GRATIS = ("O SENAR MINAS oferece mais de 300 cursos nas áreas de Formação Profissional Rural e Promoção Social, "
                "gratuitos e voltados para capacitação e qualidade de vida do produtor e trabalhador rural e suas famílias")
ENTIDADE = "SENAR Minas (Sistema FAEMG, com os sindicatos rurais)"
DIAS_ANTES = 60
_AREA_FORA = re.compile(r"\bATEG\b|ANALISTAS|T[ÉE]CNICOS", re.I)
_FORA = re.compile(r"\bATeG\b|Agrinho|instrutor|mobilizador|Aprendizagem|Jovem Aprendiz|exclusiv|Escola|Campanha", re.I)


def normal(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in n if not unicodedata.combining(c))).strip()


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def horas_do_titulo(nome):
    """A agenda não diz a carga horária, mas alguns nomes de curso trazem-na («Retroescavadeira - 40H», «Defensivo
    Agrícola Manual 20 horas»): é essa a duração (28/12/2026, ronda da duração, com OK do responsável)."""
    m = re.search(r"(?<![àa]s )\b(\d{1,3})\s*(?:h|horas?)\s*$", (nome or "").strip(), flags=re.I)
    return f"{m.group(1)} horas" if m else ""


def titulo(s):
    """Os municípios vêm em maiúsculas: «SENADOR MODESTINO GONÇALVES» → «Senador Modestino Gonçalves»."""
    pequenas = {"de", "da", "do", "das", "dos", "e"}
    return " ".join(p if i and p in pequenas else p.capitalize() for i, p in enumerate((s or "").lower().split()))


def ler_pagina(n):
    """Uma página de cada vez e com pausa: o site corta a ligação quando recebe muitos pedidos juntos."""
    for tentativa in range(3):
        try:
            d = json.loads(baixar(DADOS.format(n), timeout=60).decode("utf-8", "replace"))
            return d.get("total") or 0, d.get("items") or []
        except Exception:  # noqa: BLE001
            if tentativa == 2:
                raise
            time.sleep(10)


def ler_agenda():
    total, itens = ler_pagina(1)
    por_pagina = max(len(itens), 1)
    for n in range(2, (total + por_pagina - 1) // por_pagina + 1):
        time.sleep(0.5)
        itens += ler_pagina(n)[1]
    turmas = []
    for it in itens:
        t = it.get("Item2") or {}
        nome_cbo = (t.get("TarefaNomeCbo") or "").strip()
        nome = (t.get("TarefaNomePopular") or "").strip()
        # 22/12/2026: o nome popular às vezes vem cortado («/ Peças Íntimas»); aí vale o nome completo da fonte
        if not nome or re.match(r"^\W", nome):
            nome = nome_cbo
        tel = (t.get("CooperadoTel") or "").strip()
        if re.sub(r"\D", "", tel) == "":
            tel = ""
        turmas.append({
            "id": str(t.get("IdTarefa") or it.get("Item1") or ""), "nome": nome, "nome_cbo": nome_cbo or nome,
            "area": (it.get("Item4") or "").strip(), "ini": (t.get("DataInicio") or "")[:10], "fim": (t.get("DataFim") or "")[:10],
            "municipio": titulo(t.get("Municipio")), "conveniado": (t.get("CooperadoNome") or "").strip(),
            "telefone": tel, "email": (it.get("Item3") or "").strip(),
        })
    return total, turmas


def link_curso(nome_cbo):
    return f"{AGENDA}?q={urllib.parse.quote(nome_cbo)}"


def sem_q(link):
    """O link da turma leva a agenda filtrada pelo curso (?q=…); até 29/11/2026 levava a agenda inteira. Para comparar
    turmas, conta só o que vem depois do «#»."""
    return re.sub(r"\?q=[^#]*", "", link or "").strip()


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        gratuito = citacao_valida(FRASE_GRATIS, texto_de_html(baixar(PAGINA_SENAR, timeout=90)))
        total, turmas = ler_agenda()
        if total < 50 or len(turmas) < total * 0.9:
            raise ValueError(f"só {len(turmas)} de {total} turmas")
    except Exception as e:  # noqa: BLE001
        print(f"SENAR MG: a agenda não foi lida ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"SENAR MG: a agenda de cursos não foi lida ({type(e).__name__}).",
                           "Se a «Agenda de Cursos Programados» do Sistema FAEMG abre.", AGENDA, origem="senar_mg.py")
        return 0
    print(f"SENAR MG: {len(turmas)} turmas na agenda (o site diz {total}); gratuidade {'conferida' if gratuito else 'NÃO conferida'}.")
    if not gratuito:
        registar_pendencia(base, "SENAR MG: a frase de gratuidade saiu da página do SENAR Minas; as turmas novas não são publicadas.",
                           "Se os cursos do SENAR MG continuam gratuitos.", PAGINA_SENAR, origem="senar_mg.py")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(AGENDA)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(r.get("Link", "").strip())
        else:
            cursos.setdefault(r.get("Link", "").strip(), r["ID"].strip())
    existentes = {sem_q(t["Link da turma"]): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(AGENDA)}
    novas, alteracoes, historico, cursos_novos, vistos, fora = [], [], [], [], set(), []
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    limite = (datetime.date.fromisoformat(hoje) + datetime.timedelta(days=DIAS_ANTES)).isoformat()
    for t in turmas:
        if not t["nome"]:
            continue
        url = link_curso(t["nome_cbo"])
        if url in ocultos:
            continue
        motivo = _AREA_FORA.search(t["area"]) or _FORA.search(t["nome"] + " " + t["nome_cbo"])
        if motivo:
            fora.append(f"{t['nome'][:50]} ({motivo.group(0)})")
            continue
        link = f"{url}#turma-{t['id']}-{normal(t['municipio']).replace(' ', '-')}-{t['ini']}"
        if sem_q(link) in vistos:
            continue
        vistos.add(sem_q(link))
        problemas = []
        if t["fim"] and t["ini"] and t["fim"] < t["ini"]:
            problemas.append("o fim é antes do início")
        if not t["ini"] or t["ini"] <= hoje:
            situacao = "Encerrada"
        elif t["ini"] > limite:
            situacao = "Por abrir"
        else:
            situacao = "Aberta"
        contato = " / ".join(x for x in [t["telefone"], t["email"]] if x)
        campos = {
            "Título na fonte": t["nome_cbo"], "Unidade na fonte": t["conveniado"][:200], "Unidade": "", "Cidade": t["municipio"],
            "Link de matrícula": url, "Início": t["ini"], "Fim": t["fim"], "Horário": "", "Dias": "",
            "Carga horária": "", "Vagas": "", "Prazo de inscrição": "", "Idade mínima": "", "Escolaridade": "", "Documentos": "",
            "Mais informações": (f"De {br(t['ini'])} a {br(t['fim'])}, em {t['municipio']}. Inscrição com {titulo(t['conveniado'])}"
                                 + (f": {contato}" if contato else "") + "."),
            "Local na fonte": t["municipio"], "Modo de inscrição": "presencial", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Agenda de Cursos Programados do SENAR Minas ({url}): «{t['nome_cbo']} {t['area']} > "
                          f"{t['municipio'].upper()}/MG Início: {br(t['ini'])} Fim: {br(t['fim'])} Conveniado: {t['conveniado']}"
                          + (f" Telefone: {t['telefone']}" if t["telefone"] else "") + "»")[:1500],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (município, datas e conveniado na agenda oficial do SENAR Minas).",
        }
        ex = existentes.get(sem_q(link))
        if ex:
            if ex["Link da turma"].strip() != link:
                campos["Link da turma"] = link
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            alteracoes.append((ex["_linha"], campos))
            estado_final[sem_q(link)] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
        elif situacao == "Aberta":
            curso = cursos.get(url)
            if not curso:
                novo = {
                    "ID": id_curso(url, t["nome"]), "Estado": "Novo", "Título": t["nome"][:200], "Entidade": ENTIDADE,
                    "Link": url, "Local": "BR-MG", "Modalidade": "presencial", "País": "BR", "Região": "Minas Gerais",
                    "Cidade": "", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades(t["area"], t["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": "", "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": horas_do_titulo(t["nome"]),
                    "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                    "Notas": (f"Agenda de Cursos Programados do SENAR Minas (área: {t['area']}). Regra I10 (cursos para quem "
                              "trabalha no campo, decisão do responsável de 28/11/2026)."),
                    "Como me inscrever": ("1. Veja na lista de turmas a cidade e as datas que lhe servem.\n"
                                          "2. Ligue ou vá ao sindicato ou entidade indicada na turma e faça a inscrição.\n"
                                          "3. Pergunte se ainda há vagas, o que levar e quantas horas tem o curso."),
                    "Nota da verificação": f"{hoje}: curso criado a partir da agenda oficial do SENAR Minas.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                    "Evidência": (f"gratuito: «{FRASE_GRATIS}» ({PAGINA_SENAR}; conferida por código)" if gratuito else "")[:1500],
                    "Campos comprovados": "gratuito" if gratuito else "",
                    "Página do curso": url, "Destino do link": f"lista | procurar: «{t['nome_cbo'][:80]}»",
                    "O que falta confirmar": ("A agenda não diz até quando há inscrições nem se ainda há vagas; confirme com o "
                                              "sindicato da turma. Não diz a carga horária, a idade mínima, a escolaridade "
                                              "nem se o certificado tem custo."),
                }
                cursos_novos.append(novo)
                curso = cursos[url] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[sem_q(link)] = (curso, situacao, not problemas)
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu da agenda do SENAR Minas."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma aberta na agenda oficial do SENAR Minas e gratuidade escrita na página do SENAR Minas."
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
    print(f"SENAR MG: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); fora: {len(fora)} "
          f"({'; '.join(sorted(set(fora))[:10])}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
