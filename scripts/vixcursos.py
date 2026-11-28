"""Turmas dos cursos de qualificação da Prefeitura de Vitória (QualificaVix, com o Senac ES e o SENAI ES), lidas do
portal Vix Cursos, sem Claude (28/11/2026).

O portal https://vixcursos.vitoria.es.gov.br/ (pré-inscrições da Prefeitura de Vitória) monta a lista com um pedido
POST a `search.json`, que abre a partir do GitHub. Cada turma traz: o curso («modalidade»), o local e a morada, o
período das aulas («periodoDe»/«periodoA»), o período da pré-inscrição («inicioAgendamento»/«fimAgendamento»), as vagas
livres («vagasAgendamentoDisponiveis»), a faixa etária, os horários e uma «observacao» com o conteúdo, os
PRÉ-REQUISITOS, a matrícula e os documentos. Não há página própria por turma: o link é o portal (procurar o curso).

Situação: «Aberta» quando a pré-inscrição está no período e há vagas regulares livres; «Por abrir» quando a pré-inscrição
ainda não começou (com a data de abertura); «Encerrada» nos outros casos (vagas esgotadas — só lista de suplentes —,
pré-inscrição terminada ou aulas começadas).

Gratuidade (regra I2): o portal não tem uma frase geral. Conta, por esta ordem:
1. a observação da própria turma dizer que é gratuito («curso gratuito», «Programa Senac de Gratuidade», «sem custo»);
2. a observação dizer que a turma é do «Programa QualificaVix» E uma notícia oficial da Prefeitura de Vitória
   (vitoria.es.gov.br/noticia/…) ter uma frase com «gratuit» e «QualificaVix» (ex., notícia de 13/11/2026: «Os cursos
   integram a oferta de capacitações gratuitas do QualificaVix, iniciativa da Prefeitura de Vitória…»). A notícia é
   procurada a cada leitura na lista de notícias da Prefeitura; a última achada fica em estado/vixcursos.json e é relida
   (citacao_valida) enquanto não aparecer outra.
Sem nenhuma das duas, o curso fica «Novo» e abre-se uma pendência.
"""
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

PORTAL = "https://vixcursos.vitoria.es.gov.br/"
BUSCA = PORTAL + "search.json"
ENTIDADE = "Prefeitura de Vitória (QualificaVix, portal Vix Cursos)"
NOTICIAS = "https://www.vitoria.es.gov.br/noticias?q=vix+cursos"
ESTADO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "vixcursos.json")
_GRATIS = re.compile(r"[^.\n]{0,120}\b(?:gratuit[oa]s?|sem custo|custo zero|Programa Senac de Gratuidade|gratuidade)\b[^.\n]{0,120}", re.I)
# regra de 23/11/2026: fora os cursos que exigem ser estudante ou profissional da área (um certificado de curso básico
# ou «experiência equivalente» como alternativa não conta como exigência de área: regra I4)
_AREA = re.compile(r"registro (?:profissional|no conselho)|(?:cursad[oa]|cursando|formad[oa]|forma[çc][ãa]o)\s+(?:o\s+|um\s+)?"
                   r"(?:curso\s+)?(?:t[ée]cnico|ensino superior|gradua)|ser profissional d[ae]", re.I)


def iso(dmy):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", dmy or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def slug(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in n if not unicodedata.combining(c))).strip("-")[:80]


def titulo_bonito(s):
    """«PREPARO DE PIZZAS» → «Preparo de Pizzas»; siglas curtas (NR10, TI) ficam em maiúsculas."""
    pequenas = {"de", "da", "do", "das", "dos", "e", "em", "para", "com", "a", "o", "na", "no"}
    palavras = re.sub(r"\s+", " ", s or "").strip().split(" ")
    saida = []
    for i, p in enumerate(palavras):
        if i and p.lower() in pequenas:
            saida.append(p.lower())
        elif re.fullmatch(r"[A-Z]+-?\d+|TI|EPI|CNH|MEI|ABNT|LIBRAS?", p):
            saida.append(p)
        else:
            saida.append(p[:1].upper() + p[1:].lower())
    return " ".join(saida)


def buscar():
    """Todas as turmas do portal (a lista vem em páginas)."""
    turmas, inicio = [], 0
    while True:
        args = urllib.parse.urlencode({"start": inicio, "length": 100})
        corpo = urllib.parse.urlencode({"modalidade": "", "formulario": "idade=&categoria=&modalidade=&local=", "local": ""}).encode()
        req = urllib.request.Request(f"{BUSCA}?{args}", data=corpo, headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"})
        d = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
        lote = d.get("data") or []
        turmas.extend(lote)
        total = int(d.get("recordsFiltered") or d.get("recordsTotal") or 0)
        inicio += len(lote)
        if not lote or inicio >= total or inicio > 2000:
            return turmas


def secao(obs, titulo):
    """Linhas de uma secção da observação («PRÉ-REQUISITOS:», «MATRÍCULA:»), até ao próximo título em maiúsculas."""
    m = re.search(titulo + r"\s*:?\s*\n(.*?)(?=\n\s*[A-ZÀ-Ý][A-ZÀ-Ý ]{4,}:?\s*\n|\n\s*(?:OBS|Caso n[ãa]o compare|Maiores Informa)|\Z)", obs or "", re.S | re.I)
    if not m:
        return []
    return [re.sub(r"^[\s*•\-–]+", "", l).strip() for l in m.group(1).split("\n") if re.sub(r"^[\s*•\-–]+", "", l).strip()]


def ler(t, hoje):
    obs = (t.get("observacao") or "").replace("\r", "")
    reqs = secao(obs, r"PR[ÉE]-?REQUISITOS")
    docs = secao(obs, r"Documenta[çc][ãa]o Obrigat[óo]ria")
    horarios = "; ".join(f"{h.get('diasSemanaExtenso', '')} - {h.get('horario', '')}".strip(" -")
                         for h in (t.get("horarios") or {}).values()) if isinstance(t.get("horarios"), dict) else ""
    ini_ag, fim_ag = iso(t.get("inicioAgendamento")), iso(t.get("fimAgendamento"))
    aulas_ini, aulas_fim = iso(t.get("periodoDe")), iso(t.get("periodoA"))
    livres = int(t.get("vagasAgendamentoDisponiveis") or 0)
    if aulas_ini and aulas_ini <= hoje:
        situacao = "Encerrada"
    elif ini_ag and hoje < ini_ag:
        situacao = "Por abrir"
    elif t.get("isPeriodoAgendamento") and livres > 0 and (not fim_ag or hoje <= fim_ag):
        situacao = "Aberta"
    else:
        situacao = "Encerrada"
    gratis = _GRATIS.search(obs)
    idade = re.search(r"(\d{2})\s*a\s*\d{2,3}\s*anos", t.get("faixaetaria") or "")
    return {
        "id": t.get("id"), "nome": titulo_bonito(t.get("modalidade") or ""), "nome_fonte": (t.get("modalidade") or "").strip(),
        "turma": (t.get("descricao") or "").strip(), "local": (t.get("local") or "").strip(),
        "morada": ", ".join(x for x in [(t.get("endereco") or "").strip(), (t.get("bairro") or "").strip()] if x),
        "ini_ag": ini_ag, "fim_ag": fim_ag, "ini": aulas_ini, "fim": aulas_fim, "horarios": horarios,
        "vagas": t.get("vagasTotal") or t.get("vagasExibicao") or "", "livres": livres, "ead": bool(t.get("isModalidadeEAD")),
        "faixa": (t.get("faixaetaria") or "").strip(), "idade": idade.group(1) if idade else "",
        "requisitos": reqs, "documentos": docs, "situacao": situacao, "obs": obs,
        "frase_gratis": re.sub(r"\s+", " ", gratis.group(0)).strip() if gratis else "",
        "frase_qvix": (lambda m: re.sub(r"\s+", " ", m.group(0)).strip() if m else "")(re.search(r"[^,.;\n]*QualificaVix[^.\n]*", obs)),
    }


def frase_programa():
    """(url, frase) de uma notícia oficial da Prefeitura de Vitória que diz que o QualificaVix é gratuito."""
    try:
        guardado = json.load(open(ESTADO, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        guardado = {}
    candidatas = []
    try:
        lista = baixar(NOTICIAS, timeout=60).decode("utf-8", "replace")
        for u in re.findall(r"""href=['"](/noticia/[^'"]*qualificavix[^'"]*)['"]""", lista, re.I):
            u = "https://www.vitoria.es.gov.br" + u
            if u not in candidatas:
                candidatas.append(u)
    except Exception as e:  # noqa: BLE001
        print(f"Vix Cursos: a lista de notícias da Prefeitura não abriu ({type(e).__name__}).")
    if guardado.get("url"):
        candidatas = [guardado["url"]] + [u for u in candidatas if u != guardado["url"]]
    _prog = re.compile(r"gratuit\w*\s+(?:do|da|pelo)\s+(?:programa\s+)?QualificaVix", re.I)
    achadas = []
    for u in candidatas[:6]:
        try:
            texto = texto_de_html(baixar(u, timeout=60))
        except Exception:  # noqa: BLE001
            continue
        if u == guardado.get("url") and _prog.search(guardado.get("frase", "")) and citacao_valida(guardado["frase"], texto):
            return u, guardado["frase"]
        # frases do corpo da notícia: com «gratuit» e «QualificaVix», sem reticências (títulos cortados das listas de
        # notícias relacionadas), entre 60 e 400 letras; a melhor diz que o programa todo é gratuito («capacitações
        # gratuitas do QualificaVix»), não só alguns cursos
        for f in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", texto)):
            f = f.strip()
            if re.search(r"gratuit", f, re.I) and "QualificaVix" in f and 60 < len(f) < 400 \
                    and not re.search(r"(\.\.\.|…)$", f) and citacao_valida(f, texto):
                achadas.append(((bool(_prog.search(f)), "Prefeitura" in f, -len(f)), u, f))
    if not achadas:
        return "", ""
    _, u, frase = max(achadas)
    json.dump({"url": u, "frase": frase}, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return u, frase


def auditar(c):
    p = []
    if not c["nome"]:
        p.append("a turma não tem nome")
    if not c["fim_ag"]:
        p.append("sem data de fim da pré-inscrição")
    if c["ini_ag"] and c["fim_ag"] and c["fim_ag"] < c["ini_ag"]:
        p.append("o fim da pré-inscrição é antes do início")
    if not c["ini"]:
        p.append("sem data de início das aulas")
    if not c["requisitos"]:
        p.append("a observação não tem a secção PRÉ-REQUISITOS")
    return p


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        brutas = buscar()
    except Exception as e:  # noqa: BLE001
        print(f"Vix Cursos: a lista não abriu ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Vix Cursos (Prefeitura de Vitória): a lista de turmas não abriu ({type(e).__name__}).",
                           "Se o portal abre no seu navegador.", PORTAL, origem="vixcursos.py")
        return 0
    lidas = [ler(t, hoje) for t in brutas]
    url_prog, frase_prog = frase_programa()
    print(f"Vix Cursos: gratuidade do QualificaVix {'conferida em ' + url_prog + ': «' + frase_prog + '»' if frase_prog else 'NÃO achada nas notícias oficiais'}.")
    for c in lidas:
        if not c["frase_gratis"] and frase_prog and c["frase_qvix"]:
            c["frase_gratis"], c["fonte_gratis"] = frase_prog, url_prog
        else:
            c["fonte_gratis"] = PORTAL + " (observação da turma)"
    print(f"Vix Cursos: {len(lidas)} turmas no portal; abertas {sum(c['situacao'] == 'Aberta' for c in lidas)}, "
          f"por abrir {sum(c['situacao'] == 'Por abrir' for c in lidas)}.")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(PORTAL)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(PORTAL)}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    sem_gratuidade = []
    for c in lidas:
        k = chave(c["nome"])
        if not c["nome"] or k in ocultos:
            continue
        area = _AREA.search(" ".join(c["requisitos"]))
        if area:
            print(f"  - fora (exige ser da área: «{area.group(0)}»): {c['nome'][:50]}")
            continue
        link = f"{PORTAL}#turma-{c['id']}-{slug(c['nome'])}"
        if link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(c)
        situacao = c["situacao"]
        campos = {
            "Título na fonte": c["nome_fonte"], "Unidade na fonte": c["local"][:200], "Unidade": "", "Cidade": "Vitória",
            "Link de matrícula": PORTAL, "Início": c["ini"], "Fim": c["fim"], "Horário": c["horarios"][:120], "Dias": "",
            "Carga horária": "", "Vagas": c["vagas"], "Prazo de inscrição": c["fim_ag"],
            "Idade mínima": c["idade"], "Escolaridade": next((r for r in c["requisitos"] if re.search(r"escolaridade", r, re.I)), "")[:400],
            "Documentos": "; ".join(c["documentos"])[:400],
            "Mais informações": (f"Pré-inscrição de {br(c['ini_ag'])} a {br(c['fim_ag'])} no portal Vix Cursos (procure «{c['nome_fonte']}»). "
                                 f"Aulas de {br(c['ini'])} a {br(c['fim'])}, {c['horarios']}. Local: {c['local']}, {c['morada']}."),
            "Local na fonte": f"{c['local']}, {c['morada']}"[:200], "Modo de inscrição": "online", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Portal Vix Cursos da Prefeitura de Vitória ({BUSCA}): «{c['nome_fonte']} – {c['turma']} – {c['local']} – "
                          f"aulas de {br(c['ini'])} a {br(c['fim'])} – pré-inscrição de {br(c['ini_ag'])} a {br(c['fim_ag'])} – "
                          f"{c['vagas']} vagas ({c['livres']} livres)» | pré-requisitos: «{' | '.join(c['requisitos'])[:400]}»"
                          + (f" | gratuito: «{c['frase_gratis']}»" if c["frase_gratis"] else ""))[:1500],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (curso, datas, vagas e pré-requisitos do portal Vix Cursos).",
        }
        if situacao == "Por abrir":
            campos["Mais informações"] = f"A pré-inscrição abre a {br(c['ini_ag'])}. " + campos["Mais informações"]
        ex = existentes.get(link)
        if ex:
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
        elif situacao in ("Aberta", "Por abrir"):
            curso = cursos.get(k)
            if not curso:
                gratuito = bool(c["frase_gratis"])
                if not gratuito:
                    sem_gratuidade.append(c["nome"])
                reqs = "\n".join(c["requisitos"])
                novo = {
                    "ID": id_curso(PORTAL, c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                    "Link": PORTAL, "Página do curso": PORTAL, "Destino do link": f"lista | procurar: «{c['nome_fonte']}»",
                    "Local": "BR-ES", "Modalidade": "online" if c["ead"] else "presencial",
                    "País": "BR", "Região": "Espírito Santo", "Cidade": "Vitória", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades("", c["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": reqs, "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": "", "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje,
                    "Origem": "turmas", "Notas": "",
                    "Como me inscrever": ("1. Abra o portal Vix Cursos da Prefeitura de Vitória e procure o curso.\n"
                                          "2. Veja a turma (datas, horário, local e pré-requisitos) e clique em «Pré-inscrição».\n"
                                          "3. Preencha o formulário e guarde o comprovante.\n"
                                          "4. A instituição que dá o curso entra em contacto para a matrícula presencial, com os documentos."),
                    "Nota da verificação": f"{hoje}: curso criado a partir de uma turma do portal Vix Cursos.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Encerrado",
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{c['frase_gratis']}» ({c['fonte_gratis']})" if gratuito else "",
                        f"programa: «{c['frase_qvix']}» ({PORTAL}; observação da turma)" if gratuito and c["frase_qvix"] and c["fonte_gratis"] != PORTAL + " (observação da turma)" else "",
                        f"idade: «{c['faixa']}» ({PORTAL}; faixa etária da turma)" if c["faixa"] else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "idade" if c["faixa"] else ""] if x),
                    "O que falta confirmar": ("A página não diz como as vagas são preenchidas." if gratuito else
                                              "A página oficial não diz que o curso é gratuito. A página não diz como as vagas são preenchidas."),
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)
        print(f"  {'·' if ex else '+'} {c['nome'][:45]} | pré-inscrição {c['ini_ag']} a {c['fim_ag']} | aulas {c['ini']} | "
              f"{c['vagas']} vagas ({c['livres']} livres) | {situacao}" + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje, "Notas": "Saiu do portal Vix Cursos."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    if sem_gratuidade:
        registar_pendencia(base, "Vix Cursos (Prefeitura de Vitória): turmas novas sem frase de gratuidade na observação: "
                           + ", ".join(sorted(set(sem_gratuidade)))[:300] + ". Os cursos ficaram «Novo».",
                           "Procurar no site da Prefeitura de Vitória (vitoria.es.gov.br) a notícia oficial destes cursos com a frase «gratuito» "
                           "e, se houver, pôr a frase na Evidência e publicar.", PORTAL + "#gratuidade", origem="vixcursos.py")
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and any(s in ("Aberta", "Por abrir") for s in por_curso.get(str(r.get("ID", "")).strip(), []))
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma do portal Vix Cursos aprovada na auditoria, com a gratuidade escrita na "
            f"turma ou numa notícia oficial da Prefeitura sobre o QualificaVix.")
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
    print(f"\nVix Cursos: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
