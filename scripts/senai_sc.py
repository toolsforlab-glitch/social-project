"""Turmas gratuitas dos editais de gratuidade do SENAI Santa Catarina, lidas por código, sem Claude (28/11/2026).

A página https://sc.senai.br/editais-gratuidade-senai (abre a partir do GitHub) tem uma tabela «Unidade de Execução |
Modalidade | Cursos | Inscrições até | Vagas | Anexos». Cada linha é um edital («SENAI/SC - São Bento do Sul (625)»),
com o PDF do edital e, às vezes, adendos, erratas e listas de aprovados. O SENAI-SC publica centenas por ano; quase
todos são de um só curso de qualificação/aperfeiçoamento, com o mesmo modelo:
- 1.1 «processo seletivo de vagas gratuitas, destinadas ao público prioritário e em geral»;
- 2.1 quadro «Nome do Curso | Início | Término | Turno | Vagas | C.H.» e 2.2 «Local de realização»;
- 3.1 cronograma: inscrições do público prioritário (trabalhadores da indústria e pessoas com deficiência) e depois
  «Inscrições do público em geral»; lista de aprovados; início das aulas;
- 4.4 requisitos: «estudantes carentes que não possuam condição financeira de pagar o curso (…autodeclaração de baixa
  renda), com idade mínima de 14 anos, escolaridade mínima conforme descrição do Produto»;
- 4.6.1 «Somente serão disponibilizadas vagas para o público em geral quando não for preenchida a quantidade prevista
  no item 2.1 pelo público prioritário.»
- 5.1 «…serão concedidas vagas gratuitas com 100% dos custos da mensalidade subsidiados pelo SENAI/SC…» (prova).

O que este leitor faz:
- só lê as linhas de qualificação/aperfeiçoamento com «Inscrições até» numa data de hoje em diante;
- a turma fica «Aberta» só durante as «Inscrições do público em geral» (antes disso, só há vagas para o público
  prioritário: «Por abrir»); fecha no fim desse período ou quando as aulas começam;
- edital com mais de um curso no quadro, ou sem o cronograma do público em geral → pendência, nada criado;
- edital com adendo ou errata na mesma linha → a turma fica «Rever» (o adendo pode mudar datas; regra T14);
- o edital não diz onde se inscrever (diz só «por ordem de chegada» e os documentos): o texto diz isso e manda
  procurar a unidade, sem inventar um endereço de inscrição;
- o link do curso e da turma é o PDF do edital (a página própria daquele curso; não há outra).
Os cursos EAD do Lab 365 (edital 55/2026, até 31/01/2027) ficam de fora: as páginas desses cursos no catálogo
cursos.sesisenai.org.br mostram só «Lista de espera» e o PDF não tem os links «clique aqui» (pendência).
"""
import re
import subprocess
import sys
import tempfile
import urllib.parse

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from comum import baixar
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

LISTA = "https://sc.senai.br/editais-gratuidade-senai"
PREFIXO = "https://sc.senai.br/sites/default/files/"
ENTIDADE = "SENAI Santa Catarina (Gratuidade Regimental)"
FRASE_GRATUIDADE = "serão concedidas vagas gratuitas com 100% dos custos da mensalidade subsidiados pelo SENAI/SC"
FRASE_GERAL = ("Somente serão disponibilizadas vagas para o público em geral quando não for preenchida a quantidade "
               "prevista no item 2.1 pelo público prioritário")
_DATA = r"\d{2}/\d{2}/\d{4}"


def limpo(s):
    import html as _h
    return re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def iso(dmy):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", dmy or "")
    return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def absoluto(h):
    u = h if h.startswith("http") else urllib.parse.urljoin("https://sc.senai.br/", h)
    return re.sub(r"(%20)+$", "", u.strip().replace(" ", "%20"))


def ler_tabela(pagina):
    linhas = []
    for tr in re.findall(r"<tr.*?</tr>", pagina, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) < 5:
            continue
        cel = [limpo(x) for x in tds]
        anexos = [(limpo(a), absoluto(h)) for h, a in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', tr, re.S)]
        linhas.append({"unidade": cel[0], "modalidade": cel[1], "cursos": cel[2], "ate": cel[3], "vagas": cel[4],
                       "anexos": anexos})
    return linhas


def cidade_da_unidade(u):
    """«SENAI/SC - São Bento do Sul (625)» → São Bento do Sul; «SENAI/SC - Joinville Norte (146)» → Joinville."""
    n = re.sub(r"^SENAI/SC\s*-\s*", "", u or "")
    n = re.sub(r"\s*\(\d+\)\s*$", "", n).strip()
    return re.sub(r"\s+(Norte|Centro|Sul\s+II|II|I)$", "", n).strip()


def pdf_texto(bruto):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(bruto)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, check=True).stdout.decode(
            "utf-8", "replace")


def _periodo(txt, ano):
    """«05/11/2026 a 30/11/2026», «05/11 a 30/11/2026», «10 a 13/04/2026» ou «22/05/2026» → (início, fim)."""
    txt = txt.strip()
    m = re.match(r"(\d{1,2})(?:/(\d{1,2}))?(?:/(\d{4}))?\s+a\s+(\d{1,2})/(\d{1,2})/(\d{4})", txt)
    if m:
        fim = f"{m.group(6)}-{int(m.group(5)):02d}-{int(m.group(4)):02d}"
        mes = m.group(2) or m.group(5)
        an = m.group(3) or m.group(6)
        return f"{an}-{int(mes):02d}-{int(m.group(1)):02d}", fim
    m = re.match(_DATA, txt)
    if m:
        return iso(m.group(0)), iso(m.group(0))
    return "", ""


def ler_edital(texto):
    """Lê o quadro do curso, o local, o cronograma e os requisitos de um edital de um só curso."""
    t = texto.replace("\f", "\n")
    mq = re.search(r"quadro\s+a\s+seguir", t)
    ini_q = mq.start() if mq else -1
    fim_q = min([i for i in (t.find("2.2 Local", ini_q), t.find("3. Do cronograma", ini_q)) if i > 0] or [ini_q + 3000])
    quadro = t[ini_q:fim_q] if ini_q >= 0 else ""
    dados = [m for m in re.finditer(rf"^(.*?)({_DATA})\s+({_DATA})\s+(\S+)\s+(\d+)\s+(\d+)\s*h?\s*$", quadro, re.M)]
    r = {"n_cursos": len(dados)}
    if len(dados) != 1:
        return r
    d = dados[0]
    cabecalho = re.compile(r"Nome do|^Curso$|In[íi]cio|T[ée]rmino|Turno|Vagas|C\.H\.|Data de|Carga|Hor[áa]ria|quadro a seguir|seguir:")
    pedacos = []
    for linha in quadro.splitlines():
        if "FM-NP" in linha or "Aviso Legal" in linha or "Documento padronizado" in linha:
            continue
        parte = d.group(1) if linha.strip() and d.group(0).strip() == linha.strip() else linha
        parte = parte.strip()
        if parte and not cabecalho.search(parte) and not re.search(_DATA, parte):
            pedacos.append(parte)
    r.update({"nome": re.sub(r"\s+", " ", " ".join(pedacos)).strip(" -"), "ini": iso(d.group(2)), "fim": iso(d.group(3)),
              "turno": d.group(4), "vagas": d.group(5), "ch": d.group(6)})
    loc = re.search(r"2\.2\s+Local de realiza[çc][ãa]o\s+(.+?)(?=\n\s*FM-NP|\n\s*3\.\s*Do cronograma)", t, re.S)
    r["local"] = re.sub(r"\s+", " ", loc.group(1)).strip() if loc else ""
    ano = r["ini"][:4]
    for linha in t.splitlines():
        s = linha.strip()
        if "público em geral" in s and "Inscri" in s:
            r["geral"] = _periodo(s, ano)
        elif "público prioritário" in s and "Inscri" in s:
            r["prioritario"] = _periodo(s, ano)
        elif re.search(r"In[íi]cio das Aulas", s, re.I) and re.match(_DATA, s):
            r["aulas"] = iso(re.match(_DATA, s).group(0))
    req = re.search(r"4\.4\s+(As vagas deste edital s[ãa]o destinadas.+?)(?=\n\s*4\.5)", t, re.S)
    r["requisitos"] = re.sub(r"\s+", " ", req.group(1)).strip() if req else ""
    idade = re.search(r"idade m[íi]nima de (\d+) anos", r["requisitos"])
    r["idade"] = idade.group(1) if idade else ""
    return r


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        pagina = baixar(LISTA, timeout=90).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"SENAI SC: a página de editais não abriu ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"SENAI SC: a página de editais de gratuidade não abriu ({type(e).__name__}).",
                           "Se a página abre no seu navegador.", LISTA, origem="senai_sc.py")
        return 0
    linhas = ler_tabela(pagina)
    abertas = [l for l in linhas if re.search(r"Qualifica", l["modalidade"], re.I) and iso(l["ate"]) >= hoje]
    print(f"SENAI SC: {len(linhas)} editais na tabela; {len(abertas)} de qualificação com inscrições até hoje ou depois.")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(PREFIXO)]
    cursos = {r["Link"].strip(): r for r in linhas_cursos}
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(PREFIXO)}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    for l in abertas:
        edital = next((u for a, u in l["anexos"] if re.search(r"edital", u.rsplit("/", 1)[-1], re.I)
                       and not re.search(r"errata|adendo|aprovad|resultado", u.rsplit("/", 1)[-1], re.I)), "")
        if not edital:
            if "Lab 365" in l["unidade"]:
                continue  # ver o fim do cabeçalho deste ficheiro (pendência própria)
            registar_pendencia(base, f"SENAI SC: a linha «{l['unidade']} | {l['cursos']}» não tem o PDF do edital.",
                               "Se o edital está noutro sítio.", LISTA + "#" + re.sub(r"\W+", "-", l["unidade"]),
                               origem="senai_sc.py")
            continue
        if "Lab 365" in l["unidade"]:
            registar_pendencia(base, ("SENAI SC Lab 365: o edital 55/2026 abre 9 cursos EAD gratuitos até 31/01/2027, mas o PDF "
                                      "não tem os links «clique aqui» e as páginas dos cursos no catálogo "
                                      "(ex.: cursos.sesisenai.org.br/cursos-profissionalizantes/liderando-equipes/3087) mostram "
                                      "«Lista de espera»; a de Liderando Equipes pede «Ter formação inicial, experiência ou "
                                      "conhecimento na área do curso». Nada publicado."),
                               "Onde é a inscrição gratuita destes cursos e se pedem experiência na área.", edital,
                               origem="senai_sc.py")
            continue
        outros = [a for a, u in l["anexos"] if re.search(r"errata|adendo", u.rsplit("/", 1)[-1], re.I)]
        try:
            texto = pdf_texto(baixar(edital, timeout=60))
        except Exception as e:  # noqa: BLE001
            print(f"  ! edital não abriu: {edital} ({type(e).__name__})")
            continue
        gratuito = citacao_valida(FRASE_GRATUIDADE, texto)
        frase_geral = FRASE_GERAL if citacao_valida(FRASE_GERAL, texto) else ""
        e = ler_edital(texto)
        if e.get("n_cursos") != 1 or not e.get("geral") or not e["geral"][1]:
            motivo = (f"o quadro tem {e.get('n_cursos')} cursos" if e.get("n_cursos") != 1
                      else "não foi possível ler as «Inscrições do público em geral»")
            print(f"  ? {l['unidade']} | {l['cursos'][:40]}: {motivo}; pendência.")
            registar_pendencia(base, f"SENAI SC: edital «{l['unidade']} | {l['cursos'][:80]}» não lido: {motivo}.",
                               "Se há turmas gratuitas abertas ao público em geral neste edital.", edital, origem="senai_sc.py")
            continue
        vistos.add(edital)
        cidade = cidade_da_unidade(l["unidade"])
        g_ini, g_fim = e["geral"]
        aulas = e.get("aulas") or e["ini"]
        if hoje > g_fim or (aulas and hoje >= aulas):
            situacao = "Encerrada"
        elif hoje < g_ini:
            situacao = "Por abrir"
        else:
            situacao = "Aberta"
        problemas = []
        if not gratuito:
            problemas.append("o edital não tem a frase da gratuidade (item 5.1)")
        if not e["nome"]:
            problemas.append("não foi possível ler o nome do curso")
        if not e["requisitos"]:
            problemas.append("não foi possível ler os requisitos (item 4.4)")
        if aulas and g_fim and aulas < g_fim:
            problemas.append(f"as aulas começam ({aulas}) antes do fim das inscrições ({g_fim})")
        if outros:
            problemas.append("a linha do edital tem " + ", ".join(outros) + ": conferir se mudou datas ou vagas")
        nome = e["nome"] or l["cursos"]
        prio = e.get("prioritario") or ("", "")
        mais = (f"Vagas gratuitas do SENAI-SC (edital {l['unidade']}). Inscrições do público em geral de {br(g_ini)} a "
                f"{br(g_fim)}" + (f" (antes, de {br(prio[0])} a {br(prio[1])}, só o público prioritário: trabalhadores "
                                  f"da indústria e pessoas com deficiência)" if prio[0] else "")
                + ". O edital diz: «Somente serão disponibilizadas vagas para o público em geral quando não for "
                  "preenchida a quantidade prevista no item 2.1 pelo público prioritário.» A seleção é por ordem de "
                  f"chegada. Aulas de {br(e['ini'])} a {br(e['fim'])}, turno {e['turno']}, {e['ch']} horas."
                + (f" Local: {e['local']}." if e["local"] else ""))
        campos = {
            "Título na fonte": nome, "Unidade na fonte": l["unidade"][:200], "Unidade": "", "Cidade": cidade,
            "Link de matrícula": "", "Início": e["ini"], "Fim": e["fim"], "Horário": e["turno"], "Dias": "",
            "Carga horária": e["ch"], "Vagas": e["vagas"], "Prazo de inscrição": g_fim, "Idade mínima": e["idade"],
            "Escolaridade": "Escolaridade mínima conforme descrição do curso (o edital não a escreve).",
            "Documentos": "Contrato assinado (com a cláusula que atesta a baixa renda), RG e CPF.",
            "Mais informações": mais[:1500], "Local na fonte": (e["local"] or l["unidade"])[:200], "Modo de inscrição": "presencial",
            "Situação": situacao, "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Edital do SENAI-SC ({edital}): curso «{nome}», {br(e['ini'])} a {br(e['fim'])}, {e['turno']}, "
                          f"{e['vagas']} vagas, {e['ch']}h | inscrições do público em geral {br(g_ini)} a {br(g_fim)} | "
                          f"requisitos: «{e['requisitos'][:400]}»" + (f" | gratuito: «{FRASE_GRATUIDADE}»" if gratuito else "")
                          + (f" | vagas: «{frase_geral}»" if frase_geral else ""))[:1500],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (curso, datas, requisitos e gratuidade lidos no edital oficial do SENAI-SC).",
        }
        ex = existentes.get(edital)
        if ex:
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            elif not problemas and ex.get("Estado") == "Rever" and not (ex.get("Notas") or "").strip():
                campos["Estado"] = "Publicado"
            alteracoes.append((ex["_linha"], campos))
            estado_final[edital] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
        elif situacao in ("Aberta", "Por abrir"):
            c = cursos.get(edital)
            curso = c["ID"].strip() if c else ""
            if not c:
                novo = {
                    "ID": id_curso(edital, nome), "Estado": "Novo", "Título": nome[:200], "Entidade": ENTIDADE,
                    "Link": edital, "Local": "BR-SC", "Modalidade": "presencial", "País": "BR", "Região": "Santa Catarina",
                    "Cidade": cidade, "Descrição": "", "Origem da descrição": "", "Necessidades": necessidades("", nome),
                    "Perfis": "todos", "Condição de acesso": "", "Requisitos": e["requisitos"][:600],
                    "Certificado": "desconhecido", "Inscrições até": g_fim, "Início": e["ini"], "Duração": f"{e['ch']} horas",
                    "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                    "Notas": "",
                    "Como me inscrever": ("1. Abra o edital (link do curso) e confira as datas e os requisitos.\n"
                                          f"2. O edital não diz onde se inscrever: procure a unidade do SENAI de {cidade} "
                                          "durante as «Inscrições do público em geral». As vagas são por ordem de chegada.\n"
                                          "3. Para confirmar a matrícula: contrato assinado (com a autodeclaração de baixa "
                                          "renda), RG e CPF."),
                    "Nota da verificação": f"{hoje}: curso criado a partir de um edital de gratuidade do SENAI-SC.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Encerrado",
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({edital}; item 5.1 do edital)" if gratuito else "",
                        f"renda: «{e['requisitos'][:300]}» ({edital}; item 4.4)" if "baixa renda" in e["requisitos"] else "",
                        f"vagas: «{frase_geral}» ({edital}; item 4.6.1)" if frase_geral else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "",
                                                                "renda" if "baixa renda" in e["requisitos"] else "",
                                                                "vagas" if frase_geral else ""] if x),
                    "Renda máxima": "Baixa renda (autodeclaração)" if "baixa renda" in e["requisitos"] else "",
                    "O que falta confirmar": "" if gratuito else "O edital não diz que o curso é gratuito.",
                }
                cursos_novos.append(novo)
                cursos[edital] = novo
                curso = novo["ID"]
            novas.append({"ID": id_turma(edital), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": edital, "Primeiro visto": hoje, **campos})
            estado_final[edital] = (curso, situacao, not problemas)
        print(f"  {'·' if ex else '+'} {nome[:45]} | {cidade} | geral {g_ini} a {g_fim} | aulas {aulas} | {e['vagas']} vagas | "
              f"{situacao}" + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "As inscrições do edital do SENAI-SC terminaram."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma aberta ao público em geral, aprovada na auditoria, gratuidade escrita no edital."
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
    print(f"\nSENAI SC: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
