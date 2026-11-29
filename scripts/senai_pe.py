"""Cursos gratuitos do SENAI Pernambuco (Gratuidade Regimental), lidos dos editais oficiais, sem Claude (29/11/2026).

A página https://www.pe.senai.br/editais/ lista, escola a escola (Araripina, Caruaru, Petrolina, Santo Amaro, Areias,
Paulista, Cabo, Goiana, Ipojuca…), os editais em PDF: «Edital de Abertura – <curso>», erratas e listas de classificados.
Os editais de gratuidade dizem «GRATUIDADE REGIMENTAL», concedem «bolsas integrais de estudo» e trazem o período de
inscrição («inscrições estarão abertas entre os dias 16/11/2026 à 19/11/2026»), o critério («pela ordem de inscrição»),
os requisitos (idade mínima, baixa renda autodeclarada) e a tabela dos cursos (nome, data de início, turno,
modalidade). A inscrição é pela internet, no link do edital. Abre a partir do GitHub (sonda de 29/11/2026).

Regras:
- só editais de gratuidade: com «GRATUIDADE REGIMENTAL» e «bolsas integrais»; os editais de cursos técnicos PAGOS
  ficam fora; editais com prova ou entrevista de seleção ficam fora (regra E3); o critério tem de ser a ordem de
  inscrição (regra I5);
- situação pelas datas do edital: «Por abrir» antes do primeiro dia, aberta até ao último; a gratuidade e o critério
  são frases do próprio edital, conferidas por código;
- erratas não são lidas: se uma errata mudar datas, a turma pode fechar antes do tempo (fica dito na evidência);
- só editais publicados nos últimos 75 dias (pasta do PDF no site), para não descarregar o arquivo todo.
"""
import datetime
import html as _html
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from comum import baixar, caminho
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://www.pe.senai.br"
LISTA = SITE + "/editais/"
ENTIDADE = "SENAI Pernambuco (Gratuidade Regimental)"
ESTADO = caminho("estado", "senai_pe.json")
DATA = r"(\d{2})/(\d{2})/(\d{4})"
GRATUIDADE = re.compile(r"GRATUIDADE\s+REGIMENTAL", re.I)
BOLSA = re.compile(r"bolsas\s+integrais\s+de\s+estudo[^.]{0,60}", re.I)
ORDEM = re.compile(r"O\s+crit[ée]rio\s+para\s+o\s+preenchimento\s+das\s+vagas\s+ser[áa]\s+pela\s+ordem\s+de\s+inscri[çc][ãa]o", re.I)
PROVA = re.compile(r"\bprova\b|entrevista|reda[çc][ãa]o|\bENEM\b|cursos?\s+t[ée]cnicos?\s+pagos|\bPAGOS\b", re.I)
PERIODO = re.compile(rf"inscri[çc][õo]es\s+estar[ãa]o\s+abertas\s+entre\s+os\s+dias\s+{DATA}\s*(?:à|a|até)\s*{DATA}", re.I)
PERIODO2 = re.compile(rf"Per[íi]odo\s+de\s+{DATA}\s*(?:à|a|até)\s*{DATA}", re.I)
# escolas do SENAI PE e o município de cada uma
ESCOLAS = {"santo amaro": "Recife", "areias": "Recife", "recife": "Recife", "araripina": "Araripina",
           "caruaru": "Caruaru", "petrolina": "Petrolina", "paulista": "Paulista", "goiana": "Goiana",
           "ipojuca": "Ipojuca", "cabo": "Cabo de Santo Agostinho", "cabo de santo agostinho": "Cabo de Santo Agostinho",
           "belo jardim": "Belo Jardim", "garanhuns": "Garanhuns", "igarassu": "Igarassu", "serra talhada": "Serra Talhada",
           "salgueiro": "Salgueiro", "vitoria de santo antao": "Vitória de Santo Antão", "jaboatao": "Jaboatão dos Guararapes"}
LINHA_CURSO = re.compile(rf"^\s*(\S.{{2,90}}?)\s{{2,}}{DATA}\s{{2,}}(\S[^\n]*?)\s{{2,}}(Presencial|EAD|Semipresencial|H[íi]brido|A\s+dist[âa]ncia)\b", re.I)


def iso(g):
    return f"{g[2]}-{g[1]}-{g[0]}"


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def sem_acentos(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", sem_acentos(s)).strip("-")[:60]


def texto_pdf(dados):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(dados)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, check=True).stdout.decode(
            "utf-8", "replace")


def editais_recentes(pagina, hoje):
    """[(texto do link, url do PDF)] dos «Edital de Abertura» publicados nos últimos 75 dias."""
    corte = (datetime.date.fromisoformat(hoje) - datetime.timedelta(days=75)).strftime("%Y/%m")
    out = []
    for m in re.finditer(r'<a[^>]+href="([^"]+\.pdf[^"]*)"[^>]*>(.*?)</a>', pagina, re.S | re.I):
        url, txt = _html.unescape(m.group(1)), re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
        pasta = re.search(r"/uploads/(\d{4}/\d{2})/", url)
        if re.match(r"Edital\s+de\s+abertura", txt, re.I) and pasta and pasta.group(1) >= corte:
            out.append((txt, url))
    return list(dict.fromkeys(out))


def cidade_da_escola(texto, url):
    m = re.search(r"UNIDADE\s+SENAI\s+([A-ZÀ-Ú][A-ZÀ-Ú ]{2,40})", texto) or re.search(r"Escola\s+SENAI\s+([A-ZÀ-Ú][\wÀ-ú ]{2,40})", texto)
    nomes = [m.group(1).strip()] if m else []
    nomes.append(re.sub(r"[_-]+", " ", url.rsplit("/", 1)[-1]))
    for n in nomes:
        k = sem_acentos(n)
        for esc in sorted(ESCOLAS, key=len, reverse=True):
            if re.search(rf"\b{esc}\b", k):
                return ESCOLAS[esc], (m.group(1).strip().title() if m else "")
    return "", (m.group(1).strip().title() if m else "")


def ler_edital(texto, url):
    """Dados do edital, ou {"fora": motivo}."""
    plano = re.sub(r"\s+", " ", texto)
    if not GRATUIDADE.search(plano) or not BOLSA.search(plano):
        return {"fora": "não é edital de gratuidade (sem «GRATUIDADE REGIMENTAL» e «bolsas integrais»)"}
    if PROVA.search(plano):
        return {"fora": f"tem prova, entrevista ou é pago («{PROVA.search(plano).group(0)}», regra E3)"}
    ordem = ORDEM.search(plano)
    if not ordem:
        return {"fora": "o edital não diz que as vagas são preenchidas pela ordem de inscrição (regra I5)"}
    per = PERIODO.search(plano) or PERIODO2.search(plano)
    if not per:
        return {"fora": "sem período de inscrição legível"}
    g = per.groups()
    cidade, escola = cidade_da_escola(texto, url)
    idade = re.search(r"idade\s+m[íi]nima\s+de\s+(\d{2})", plano, re.I)
    cursos = []
    for linha in texto.splitlines():
        m = LINHA_CURSO.match(linha)
        if m and not re.match(r"NOME|CURSO\b", m.group(1), re.I):
            cursos.append({"nome": re.sub(r"\s+", " ", m.group(1)).strip(" -–"), "ini": iso(m.groups()[1:4]),
                           "turno": m.group(5).strip(), "modalidade": m.group(6).strip(), "linha": re.sub(r"\s+", " ", linha).strip()})
    if not cursos:
        return {"fora": "a tabela dos cursos não foi lida"}
    carga = {}
    for c in cursos:
        k = re.escape(c["nome"][:30])
        mc = re.search(rf"{k}.{{0,200}}?(\d{{2,4}})\s*(?:h\b|horas)", plano, re.I)
        if mc:
            carga[c["nome"]] = f"{mc.group(1)} horas"
    return {"insc_ini": iso(g[:3]), "prazo": iso(g[3:]), "frase_periodo": per.group(0), "frase_ordem": ordem.group(0),
            "frase_bolsa": BOLSA.search(plano).group(0).strip(), "cidade": cidade, "escola": escola,
            "idade": idade.group(1) if idade else "", "baixa_renda": bool(re.search(r"baixa\s+renda", plano, re.I)),
            "cursos": [dict(c, carga=carga.get(c["nome"], "")) for c in cursos]}


def auditar(c):
    p = []
    if not c["nome"]:
        p.append("a turma não tem nome")
    if not c["prazo"]:
        p.append("sem prazo de inscrição")
    if c["insc_ini"] and c["prazo"] and c["prazo"] < c["insc_ini"]:
        p.append("o fim das inscrições é antes do início")
    if not c["cidade"]:
        p.append("a escola do SENAI não foi reconhecida (cidade em falta)")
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
    except Exception as e:  # noqa: BLE001
        print(f"SENAI PE: a página de editais não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if base:
            registar_pendencia(base, f"SENAI PE: a página de editais não abriu ({type(e).__name__}).",
                               "Se a página abre no seu navegador.", LISTA, origem="senai_pe.py")
            base.guardar()
        return 0
    try:
        with open(ESTADO, encoding="utf-8") as f:
            estado = json.load(f)
    except (OSError, ValueError):
        estado = {}
    editais = editais_recentes(pagina, hoje)
    lidas, fora = [], []
    for txt, url in editais:
        if url not in estado:
            try:
                estado[url] = ler_edital(texto_pdf(baixar(url, timeout=60)), url)
            except Exception as e:  # noqa: BLE001
                print(f"  ! {txt[:60]}: {type(e).__name__}: {e}")
                continue
        d = estado[url]
        if d.get("fora"):
            fora.append(f"{txt[:60]}: {d['fora']}")
            continue
        for c in d["cursos"]:
            lidas.append({**c, "insc_ini": d["insc_ini"], "prazo": d["prazo"], "cidade": d["cidade"], "escola": d["escola"],
                          "idade": d["idade"], "url": url, "frase_periodo": d["frase_periodo"], "frase_ordem": d["frase_ordem"],
                          "frase_bolsa": d["frase_bolsa"], "baixa_renda": d["baixa_renda"]})
    estado = {u: v for u, v in estado.items() if u in {e[1] for e in editais}}
    if not seco:
        with open(ESTADO, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=1)
    for c in lidas:
        c["situacao"] = ("Encerrada" if hoje > c["prazo"] else "Por abrir" if hoje < c["insc_ini"] else "Aberta")
    print(f"SENAI PE: {len(editais)} editais de abertura recentes; {len(lidas)} turmas de gratuidade; {len(fora)} editais fora.")
    for f_ in fora:
        print("  -", f_)
    if seco:
        for c in lidas:
            print(f"  {c['nome'][:50]} | {c['cidade']} ({c['escola']}) | {c['modalidade']} | início {c['ini']} | {c['carga'] or '?'} "
                  f"| inscrições {c['insc_ini']} a {c['prazo']} | {c['situacao']} | {'; '.join(auditar(c)) or 'ok'}")
        return 0

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(LISTA)]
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
    for c in lidas:
        k = chave(c["nome"])
        if not c["nome"] or k in ocultos:
            continue
        link = f"{c['url']}#{slug(c['nome'])[:50]}-{c['ini']}"
        if link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(c)
        situacao = c["situacao"]
        online = re.match(r"EAD|A\s+dist", c["modalidade"], re.I)
        campos = {
            "Título na fonte": c["nome"], "Unidade na fonte": f"SENAI {c['escola']}".strip(), "Unidade": "",
            "Cidade": c["cidade"], "Link de matrícula": LISTA, "Início": c["ini"], "Fim": "", "Horário": c["turno"][:80],
            "Dias": "", "Carga horária": c["carga"], "Vagas": "", "Prazo de inscrição": c["prazo"],
            "Idade mínima": c["idade"], "Escolaridade": "", "Documentos": "RG, CPF e endereço, informados na inscrição on-line",
            "Mais informações": (f"Inscrições de {br(c['insc_ini'])} a {br(c['prazo'])}, pela internet, no link do edital "
                                 f"(página de editais do SENAI PE); vagas pela ordem de inscrição; modalidade: {c['modalidade']}."),
            "Local na fonte": f"SENAI {c['escola']}".strip(), "Modo de inscrição": "online", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"edital ({c['url']}): «{c['linha']}» | inscrição: «{c['frase_periodo']}» | seleção: "
                          f"«{c['frase_ordem']}» (as erratas não são lidas)")[:900],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (nome, prazo, início e escola do edital oficial de gratuidade do SENAI PE).",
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
        elif situacao in ("Aberta", "Por abrir"):
            curso = cursos.get(k)
            if not curso:
                reqs = "; ".join(x for x in [f"Idade mínima: {c['idade']} anos" if c["idade"] else "",
                                              "Baixa renda autodeclarada na inscrição" if c["baixa_renda"] else ""] if x)
                novo = {
                    "ID": id_curso(LISTA, c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                    "Link": LISTA, "Local": "BR-PE", "Modalidade": "online" if online else "presencial", "País": "BR",
                    "Região": "Pernambuco", "Cidade": "", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades("", c["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": reqs, "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": c["carga"], "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje,
                    "Origem": "turmas", "Notas": "", "Como me inscrever": "",
                    "Nota da verificação": f"{hoje}: curso criado a partir de um edital de gratuidade do SENAI PE.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Por confirmar",
                    "Verificar automaticamente": "FALSE",
                    "Evidência": f"gratuito: «{c['frase_bolsa']}» ({c['url']})",
                    "Campos comprovados": "gratuito", "Renda máxima": "",
                    "O que falta confirmar": "",
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)
        print(f"  {'·' if ex else '+'} {c['nome'][:45]} | {c['cidade']} | inscrições {c['insc_ini']} a {c['prazo']} | {situacao}"
              + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))

    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu dos editais recentes do SENAI PE."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and any(s in ("Aberta", "Por abrir") for s in por_curso.get(str(r.get("ID", "")).strip(), []))
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma do edital de gratuidade do SENAI PE aprovada na auditoria."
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
        nova = "Aberto" if "Aberta" in sits else "Por confirmar" if "Por abrir" in sits else "Encerrado"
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
    print(f"\nSENAI PE: {len(lidas)} turmas lidas; {len(novas)} turmas novas, {len(alteracoes)} atualizadas; "
          f"{len(cursos_novos)} cursos novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
