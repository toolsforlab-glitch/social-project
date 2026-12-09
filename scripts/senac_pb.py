"""Turmas do Programa Senac de Gratuidade na Paraíba, lidas dos editais da plataforma de ingresso, sem Claude (9/12/2026).

Desde os editais PSG 2027 (dezembro de 2026), o Senac PB publica um edital por unidade na plataforma
cloud.plataforma.senac.br/senacingressoacademico. A página do PSG (https://pb.senac.br/programa-senac-de-gratuidade/)
tem um link por edital, «#/cadastrar-inscricao/<edital>/<unidade>», e o texto completo de cada edital vem em JSON da API
pública da plataforma (/portaisserver/api/PortalCandidato/inscricao/obter-dados-iniciais-inscricao/<edital>), com as
secções em HTML. A secção «dasVagas» traz o cronograma e o quadro de turmas, sempre neste formato:

    CUIDADOR DE IDOSO – 160h
    Pré-requisitos: Idade mínima: 18 anos. Escolaridade: Ensino Fundamental completo.
    Documentação: Documento de identidade, CPF, Comprovante de escolaridade, Comprovante de residência.
    Tarde (13h às 17h) – 30 vagas – 01/02/2027 a 15/04/2027 (Segunda a Quinta)

Os dois endereços abrem a partir do GitHub (sonda de 9/12/2026). Substitui a leitura por OCR dos PDFs antigos
(senac_ma.py, fonte «Senac PB»), que deixou de servir quando a página do PSG passou a ter só os editais da plataforma.

Regras (as mesmas das outras fontes de turmas):
- situação pelas datas de inscrição do cronograma: «Por abrir» antes, Aberta durante, Encerrada depois; edital que a
  plataforma marca como indisponível, ou turma que sai do edital, fica Encerrada;
- gratuidade e renda: frases do próprio edital («custo zero», renda até dois salários mínimos por pessoa), conferidas
  por código a cada leitura;
- seleção por ordem de inscrição (conferida no edital); requisitos copiados do quadro, sem reescrever;
- requisito de conhecimento específico: o curso entra com o requisito copiado e uma nota em «O que falta confirmar»
  (REGRAS, cursos avançados);
- AUDITORIA antes de publicar: nome, prazo, início, cidade e datas coerentes.
"""
import datetime
import html as _html
import json
import os
import re
import sys
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from comum import baixar
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

LISTA = "https://pb.senac.br/programa-senac-de-gratuidade/"
PLATAFORMA = "https://cloud.plataforma.senac.br/senacingressoacademico/#/cadastrar-inscricao/{e}/{u}"
API = "https://cloud.plataforma.senac.br/portaisserver/api/PortalCandidato/inscricao/obter-dados-iniciais-inscricao/{e}"
ENTIDADE = "Senac Paraíba (Programa Senac de Gratuidade)"
FRASE_GRATUIDADE = "O Programa Senac de Gratuidade (PSG) visa oferecer ações educacionais com custo zero"
FRASE_RENDA = ("o Senac definiu que as condições de baixa renda se referem às pessoas cuja renda familiar mensal per "
               "capita não ultrapasse dois salários-mínimos federais")
FRASE_ORDEM = "A seleção dar-se-á pela ordem de inscrição"
# os 7 resultados criados à mão a 4/12/2026, um por edital (pendência da linha 98): saem quando o leitor publica
MANUAIS = {"C-5001d11d", "C-7d1bd1c8", "C-42d887bd", "C-557b8fde", "C-8ffecc4d", "C-14bda146", "C-43c7e177"}
MINUSCULAS = {"de", "da", "do", "das", "dos", "e"}

CURSO = re.compile(r"^(.+?)\s+[–—-]\s+(\d+)\s*h$")
TURMA = re.compile(r"^(Manhã|Tarde|Noite|Integral)\s*\(([^)]*)\)\s+[–—-]\s+(\d+)\s+vagas\s+[–—-]\s+"
                   r"(\d{2}/\d{2}/\d{4})\s+a\s+(\d{2}/\d{2}/\d{4})(?:\s*\(([^)]*)\))?\s*$", re.I)
INSCRICAO = re.compile(r"Inscri[çc][ãa]o:\s*(\d{2}/\d{2}/\d{4})\s+a\s+(\d{2}/\d{2}/\d{4})")
MUNICIPIO = re.compile(r"MUNIC[ÍI]PIO DE REALIZA[ÇC][ÃA]O DO CURSO:\s*([^/\n]+)", re.I)


def linhas(h):
    """HTML do edital → texto com uma linha por parágrafo."""
    h = re.sub(r"(?i)<br\s*/?>|</(p|li|tr|div|h\d)>", "\n", h or "")
    t = _html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\u200b", "")
    return "\n".join(re.sub(r"[ \t\xa0]+", " ", l).strip() for l in t.splitlines() if l.strip())


def iso(d):
    return f"{d[6:10]}-{d[3:5]}-{d[0:2]}" if d else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def nome_proprio(t):
    """«JOÃO PESSOA» → «João Pessoa»; «CAMAREIRA(O) EM MEIOS DE HOSPEDAGEM» → «Camareira(o) em Meios de Hospedagem»."""
    palavras = re.sub(r"\s+", " ", t.strip()).lower().split(" ")
    return " ".join(p if (i and p in MINUSCULAS) else p[:1].upper() + p[1:] for i, p in enumerate(palavras))


def nome_do_curso(t):
    """Nome do curso como no quadro, em minúsculas com a primeira letra maiúscula (como as outras fontes do Senac)."""
    t = re.sub(r"\s+", " ", t.strip()).lower()
    t = t[:1].upper() + t[1:]
    for sigla in ("Ead", "Ti", "Pdv"):
        t = re.sub(rf"\b{sigla}\b", sigla.upper(), t)
    return t


def requisitos(texto):
    """«Pré-requisitos: Idade mínima: 18 anos. Escolaridade: … . Requisito/conhecimento específico: …»"""
    idade = re.search(r"Idade m[íi]nima:\s*(\d+)", texto)
    resto = re.sub(r"^Pr[ée]-requisitos:\s*", "", texto).strip()
    resto = re.sub(r"Idade m[íi]nima:\s*\d+\s*anos[^.]*\.\s*", "", resto)
    conhecimento = ""
    m = re.search(r"Requisito/conhecimento espec[íi]fico:\s*(.+)$", resto, re.I)
    if m:
        conhecimento = m.group(1).strip().rstrip(".")
        resto = resto[:m.start()].strip()
    escolaridade = re.sub(r"^Escolaridade:\s*", "", resto).strip().rstrip(".")
    return (idade.group(1) if idade else ""), escolaridade, conhecimento


def cidade_do_local(t):
    """Sem a linha «MUNICÍPIO DE REALIZAÇÃO DO CURSO» (edital 01/2027): a cidade antes de «- PB» no local dos cursos."""
    m = re.search(r"([^,–—]+?)\s*[-/]\s*PB\b", t or "")
    return nome_proprio(m.group(1)) if m else ""


def ler_edital(e, u):
    d = json.loads(baixar(API.format(e=e), timeout=60).decode("utf-8", "replace"))
    sec = {k: linhas(v) for k, v in (d.get("detalhesEdital") or {}).items() if v}
    vagas, programa = sec.get("dasVagas", ""), sec.get("doPrograma", "")
    texto_todo = "\n".join(sec.values())
    m = INSCRICAO.search(vagas)
    mun = MUNICIPIO.search(programa)
    unidade = re.search(r"Unidade Educacional:\s*(.+)", vagas)
    local = re.search(r"Local de realiza[çc][ãa]o dos cursos:\s*(.+)", vagas)
    numero = re.search(r"N[º°o]?\s*:?\s*(\d{2})\s*/\s*(\d{4})", d.get("nomeEdital") or "")
    ed = {"id": e, "unidade_id": u, "nome": re.sub(r"\s+", " ", d.get("nomeEdital") or "").strip(),
          "numero": f"{numero.group(1)}/{numero.group(2)}" if numero else str(e),
          "link": PLATAFORMA.format(e=e, u=u), "api": API.format(e=e),
          "indisponivel": bool(d.get("inscricaoIndisponivel") or d.get("deveBloquearNovasInscricoes")),
          "insc_ini": iso(m.group(1)) if m else "", "prazo": iso(m.group(2)) if m else "",
          "cidade": nome_proprio(mun.group(1)) if mun else cidade_do_local(local.group(1) if local else ""),
          "unidade": unidade.group(1).strip() if unidade else "", "local": local.group(1).strip() if local else "",
          "gratuito": citacao_valida(FRASE_GRATUIDADE, texto_todo), "renda": citacao_valida(FRASE_RENDA, texto_todo),
          "ordem": citacao_valida(FRASE_ORDEM, texto_todo), "turmas": []}
    curso = None
    for linha in vagas.splitlines():
        mc, mt = CURSO.match(linha), TURMA.match(linha)
        if mc and not mt:
            curso = {"nome": nome_do_curso(mc.group(1)), "nome_fonte": mc.group(1).strip(), "ch": mc.group(2),
                     "idade": "", "escolaridade": "", "conhecimento": "", "documentos": ""}
        elif curso and linha.startswith("Pré-requisitos"):
            curso["idade"], curso["escolaridade"], curso["conhecimento"] = requisitos(linha)
            curso["prereq_fonte"] = linha
        elif curso and linha.startswith("Documentação"):
            curso["documentos"] = re.sub(r"^Documentação:\s*", "", linha).strip().rstrip(".")
        elif curso and mt:
            turno, horario, n, ini, fim, dias = mt.groups()
            ed["turmas"].append({**curso, "turno": turno.capitalize(), "horario": f"{turno.capitalize()} ({horario})",
                                 "vagas": n, "ini": iso(ini), "fim": iso(fim), "dias": (dias or "").strip(),
                                 "linha_fonte": linha})
    return ed


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def auditar(ed, t):
    p = []
    if not t["nome"]:
        p.append("a turma não tem nome")
    if not ed["prazo"]:
        p.append("sem prazo de inscrição")
    if not t["ini"]:
        p.append("sem data de início")
    elif t["fim"] and t["fim"] < t["ini"]:
        p.append(f"a data final ({t['fim']}) é anterior ao início ({t['ini']})")
    if ed["insc_ini"] and ed["prazo"] and ed["prazo"] < ed["insc_ini"]:
        p.append("o fim das inscrições é antes do início")
    if ed["prazo"] and t["ini"] and t["ini"] < ed["prazo"]:
        p.append("as aulas começam antes do fim das inscrições")
    if not ed["cidade"]:
        p.append("o edital não indica a cidade")
    if not ed["ordem"]:
        p.append("o edital não diz que a seleção é por ordem de inscrição")
    return p


def main():
    seco = bool(os.environ.get("SECO"))
    base = None if seco else Base()
    if base:
        carregar_config(base)
        garantir_aba(base)
    hoje = hoje_ceara()
    try:
        pagina = baixar(LISTA, timeout=60).decode("utf-8", "replace")
        ids = sorted(set(re.findall(r"cadastrar-inscricao/(\d+)/(\d+)", pagina)), key=lambda x: int(x[0]))
        if not ids:
            raise ValueError("a página do PSG não tem links de editais da plataforma")
        editais = [ler_edital(e, u) for e, u in ids]
    except Exception as e:  # noqa: BLE001
        print(f"Senac Paraíba: os editais do PSG não abriram ({type(e).__name__}: {e}). Nada alterado.")
        if base:
            registar_pendencia(base, f"Senac PB (PSG): os editais da plataforma não abriram ({type(e).__name__}).",
                               "Se a página do PSG abre no seu navegador e se os editais mudaram de endereço.", LISTA,
                               origem="senac_pb.py")
            base.guardar()
        return 0
    lidas = []
    for ed in editais:
        for t in ed["turmas"]:
            if ed["indisponivel"] or (ed["prazo"] and hoje > ed["prazo"]):
                t["situacao"] = "Encerrada"
            elif ed["insc_ini"] and hoje < ed["insc_ini"]:
                t["situacao"] = "Por abrir"
            else:
                t["situacao"] = "Aberta" if ed["prazo"] else "Encerrada"
            t["link"] = f"{LISTA}#psg-{ed['numero'].replace('/', '-')}-{slug(t['nome_fonte'])}-{slug(t['turno'])}-{t['ini']}"
            lidas.append((ed, t))
        print(f"Senac Paraíba: edital {ed['numero']} ({ed['cidade'] or '?'}, {ed['unidade'][:50]}): {len(ed['turmas'])} turmas; "
              f"inscrições {ed['insc_ini']} a {ed['prazo']}; gratuidade {'ok' if ed['gratuito'] else 'NÃO'}; "
              f"renda {'ok' if ed['renda'] else 'não'}; ordem de inscrição {'ok' if ed['ordem'] else 'NÃO'}"
              + ("; INDISPONÍVEL na plataforma" if ed["indisponivel"] else ""))
    if seco:
        for ed, t in lidas:
            print(f"  {t['nome'][:40]} | {ed['cidade']} | {t['horario']} | {t['vagas']} vagas | aulas {t['ini']} a {t['fim']} "
                  f"| {t['situacao']} | {'; '.join(auditar(ed, t)) or 'ok'}")
        return 0
    if not all(ed["gratuito"] for ed in editais):
        registar_pendencia(base, "Senac PB (PSG): a frase «custo zero» saiu de algum edital da plataforma; as turmas "
                                 "desse edital não são publicadas.", "Se o PSG continua gratuito.", LISTA,
                           origem="senac_pb.py")

    todos_cursos = base.tabela("Cursos")
    linhas_cursos = [r for r in todos_cursos if r.get("ID") and (r.get("Link") or "").startswith(LISTA)
                     and r["ID"].strip() not in MANUAIS]
    manuais = [r for r in todos_cursos if (r.get("ID") or "").strip() in MANUAIS]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(LISTA + "#psg-")}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado", "")
                    for l, t in existentes.items()}
    for ed, t in lidas:
        k = chave(t["nome"])
        link = t["link"]
        if not t["nome"] or k in ocultos or link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(ed, t)
        situacao = t["situacao"]
        prazo_txt = (f"Inscrições de {br(ed['insc_ini'])} a {br(ed['prazo'])}, pela internet, na plataforma de ingresso do "
                     f"Senac (edital {ed['numero']}); seleção por ordem de inscrição")
        campos = {
            "Título na fonte": f"Edital {ed['numero']} – {t['nome_fonte']} – {t['ch']}h", "Unidade na fonte": ed["unidade"][:200],
            "Unidade": "", "Cidade": ed["cidade"], "Link de matrícula": ed["link"], "Início": t["ini"], "Fim": t["fim"],
            "Horário": t["horario"], "Dias": t["dias"], "Carga horária": f"{t['ch']} horas", "Vagas": t["vagas"],
            "Prazo de inscrição": ed["prazo"], "Idade mínima": t["idade"],
            "Escolaridade": "; ".join(x for x in [t["escolaridade"], (f"Requisito/conhecimento específico: "
                                                                      f"{t['conhecimento']}") if t["conhecimento"] else ""] if x)[:400],
            "Documentos": t["documentos"][:400],
            "Mais informações": f"{prazo_txt}.",
            "Local na fonte": (ed["local"] or ed["unidade"])[:300],
            "Modo de inscrição": "online", "Situação": situacao, "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Edital {ed['numero']} do PSG do Senac PB ({ed['api']}): «Inscrição: {br(ed['insc_ini'])} a "
                          f"{br(ed['prazo'])}» | «{t['nome_fonte']} – {t['ch']}h» | «{t.get('prereq_fonte', '')}» | "
                          f"«{t['linha_fonte']}»")[:900],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (nome, prazo, datas e cidade do edital {ed['numero']} do PSG do Senac PB).",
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
            estado_final[link] = (curso, situacao, campos.get("Estado", ex.get("Estado")) == "Publicado", ed["insc_ini"])
        elif situacao in ("Aberta", "Por abrir"):
            curso = cursos.get(k)
            if not curso:
                reqs = "; ".join(x for x in [
                    f"Idade mínima: {t['idade']} anos" if t["idade"] else "",
                    f"Escolaridade: {t['escolaridade']}" if t["escolaridade"] else "",
                    f"Requisito/conhecimento específico: {t['conhecimento']}" if t["conhecimento"] else "",
                    "Renda familiar por pessoa de até dois salários mínimos" if ed["renda"] else ""] if x)
                novo = {
                    "ID": id_curso(LISTA, t["nome"]), "Estado": "Novo", "Título": t["nome"][:200], "Entidade": ENTIDADE,
                    "Link": LISTA, "Local": "BR-PB", "Modalidade": "presencial", "País": "BR", "Região": "Paraíba",
                    "Cidade": "", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades("", t["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": reqs[:500], "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": f"{t['ch']} horas", "Link verificado": "SIM", "Primeiro visto": hoje,
                    "Última verificação": hoje, "Origem": "turmas", "Notas": "", "Como me inscrever": "",
                    "Nota da verificação": f"{hoje}: curso criado a partir de uma turma dos editais do PSG do Senac PB.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Por abrir",
                    "Inscrições abrem em": "" if situacao == "Aberta" else ed["insc_ini"],
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({ed['api']})" if ed["gratuito"] else "",
                        f"renda: «{FRASE_RENDA}» ({ed['api']})" if ed["renda"] else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if ed["gratuito"] else "",
                                                                "renda" if ed["renda"] else ""] if x),
                    "Renda máxima": "Renda familiar de até 2 salários mínimos por pessoa" if ed["renda"] else "",
                    "O que falta confirmar": "; ".join(x for x in [
                        "" if ed["gratuito"] else "O edital não traz a frase de gratuidade («custo zero»).",
                        (f"O curso pede conhecimento específico ({t['conhecimento']}); o edital não diz como se comprova.")
                        if t["conhecimento"] else ""] if x),
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas, ed["insc_ini"])
        print(f"  {'·' if ex else '+'} {t['nome'][:40]} | {ed['cidade']} | {t['horario']} | {situacao}"
              + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))

    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu dos editais do PSG do Senac PB na plataforma de ingresso."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False, "")

    por_curso, abre_em = {}, {}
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
            f"no edital do PSG do Senac PB.")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    publicados = sum(1 for n in cursos_novos if n["Estado"] == "Publicado")
    # os resultados criados à mão, um por edital, saem quando o leitor tem turmas publicadas
    if publicados or any(por_curso.values()):
        for r in manuais:
            if r.get("Estado") != "Oculto":
                alteracoes_cursos.append((r["_linha"], {"Estado": "Oculto", "Notas": ((r.get("Notas") or "") +
                                          f" {hoje}: substituído pelo leitor senac_pb.py (um curso por nome, com as "
                                          f"turmas de cada edital).").strip()}))
    for r in linhas_cursos:
        rid = r["ID"].strip()
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        sits = por_curso.get(rid, [])
        campos = {}
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        nova = "Aberto" if "Aberta" in sits else "Por abrir" if "Por abrir" in sits else "Encerrado"
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        abre = abre_em.get(rid, "") if nova == "Por abrir" else ""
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
    print(f"\nSenac Paraíba: {len(editais)} editais, {len(lidas)} turmas lidas; {len(novas)} turmas novas, "
          f"{len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos ({publicados} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
