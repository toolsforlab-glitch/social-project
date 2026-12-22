"""Turmas do Programa Senac de Gratuidade no Espírito Santo, lidas do catálogo de cursos do Senac ES, sem Claude (5/12/2026).

A lista https://es.senac.br/cursos?gratuidade=1 (filtro «Curso Gratuito», 4 páginas com ?pagina=N) leva às páginas
dos cursos (es.senac.br/cursos/<nome>-<n>). Em cada página, o seletor «Selecione a localidade» traz, em cada opção, um
atributo data-turmas com as turmas em JSON: código, horários, data de início e de fim, preço, «tipo_oferta» (PSG, MISTO,
pago), «turma_ativa», «matricula_online» e o link da matrícula gratuita (cloud.plataforma.senac.br/senacmatriculaonline).

Só entram as turmas com tipo_oferta «PSG» e preço 0,00. As turmas «MISTO» (parte das vagas paga) ficam de fora até o
responsável decidir. Ficam de fora também os cursos para crianças (idade máxima abaixo de 16 anos nos pré-requisitos, ou «Kids»/«Infantil» no título) e
os que exigem ser estudante ou profissional de uma área (regra de 23/11/2026).

A página não diz até quando há inscrição: a matrícula é pela internet, por ordem de inscrição, enquanto a turma estiver
ativa e com matrícula online, até ao início das aulas. Situação: «Aberta» quando a turma está ativa, com matrícula online
e começa depois de hoje; «Encerrada» nos outros casos.

Provas (conferidas a cada leitura em https://es.senac.br/programa-senac-de-gratuidade):
- gratuidade: «O Programa Senac de Gratuidade (PSG) tem como finalidade oferecer educação profissional de qualidade e
  totalmente gratuita para pessoas de baixa renda.»;
- renda: «pessoas com renda familiar mensal por pessoa inferior a dois salários mínimos (salário mínimo federal)»;
- vagas: «O ingresso nos cursos do PSG se dá por ordem de inscrição do candidato.»
"""
import html as _html
import json
import re
import sys
import time

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

LISTA = "https://es.senac.br/cursos?gratuidade=1"
PSG = "https://es.senac.br/programa-senac-de-gratuidade"
PREFIXO = "https://es.senac.br/cursos/"
ENTIDADE = "Senac Espírito Santo (Programa Senac de Gratuidade)"
FRASE_GRATUIDADE = ("O Programa Senac de Gratuidade (PSG) tem como finalidade oferecer educação profissional de qualidade "
                    "e totalmente gratuita para pessoas de baixa renda.")
FRASE_RENDA = "pessoas com renda familiar mensal por pessoa inferior a dois salários mínimos (salário mínimo federal)"
FRASE_ORDEM = "O ingresso nos cursos do PSG se dá por ordem de inscrição do candidato."
# cursos só para crianças, como no guia de Curitiba (palavras do título)
_CRIANCAS = re.compile(r"\bkids\b|infantil", re.I)
# a localidade vem sem acento em algumas turmas
CIDADES = {"Vitoria": "Vitória", "Sao Gabriel da Palha": "São Gabriel da Palha", "Sao Mateus": "São Mateus"}
REQUISITO_RENDA = "Renda familiar de até 2 salários mínimos por pessoa"
# regra de 23/11/2026: fora os cursos que exigem ser estudante ou profissional de uma área
_AREA = re.compile(r"(?:cursad[oa]|cursando|formad[oa]|forma[çc][ãa]o)\s+(?:o\s+|um\s+)?(?:curso\s+)?(?:t[ée]cnico|ensino superior|gradua)"
                   r"|registro (?:profissional|no conselho)|conhecimentos? espec[íi]ficos?|^atuar (?:em|na|no|como)", re.I | re.M)


def limpo(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def links_dos_cursos():
    """(links, total que a lista diz ter). O total vem de «N cursos encontrados» na primeira página."""
    vistos, total = [], 0
    for n in range(1, 9):
        url = LISTA if n == 1 else f"{LISTA}&pagina={n}"
        pagina = baixar(url, timeout=60).decode("utf-8", "replace")
        if n == 1:
            m = re.search(r"(\d+)\s+cursos?\s+encontrad", texto_de_html(pagina.encode("utf-8")))
            total = int(m.group(1)) if m else 0
        novos = [u.replace("://www.", "://") for u in re.findall(r"https?://(?:www\.)?es\.senac\.br/cursos/[a-z0-9-]+-\d+", pagina)]
        novos = [u for u in dict.fromkeys(novos) if u not in vistos]
        if not novos:
            break
        vistos += novos
    return vistos, total


def ler_catalogo(tentativas=3, pausa=45):
    """22/12/2026: o site às vezes responde sem a lista e sem a frase do PSG (18, 19 e 21/12, leituras do GitHub),
    e na leitura seguinte responde bem. Tenta até 3 vezes, com pausa, antes de desistir."""
    for i in range(tentativas):
        texto_psg = texto_de_html(baixar(PSG, timeout=60))
        urls, total = links_dos_cursos()
        if urls and citacao_valida(FRASE_GRATUIDADE, texto_psg) and (not total or len(urls) >= total):
            return texto_psg, urls, total
        print(f"Senac ES: tentativa {i + 1}: {len(urls)} de {total or '?'} cursos na lista; "
              f"frase do PSG {'presente' if citacao_valida(FRASE_GRATUIDADE, texto_psg) else 'ausente'}.")
        if i + 1 < tentativas:
            time.sleep(pausa)
    return texto_psg, urls, total


def ler_curso(url):
    pagina = baixar(url, timeout=60).decode("utf-8", "replace")
    titulo = re.search(r"<h1[^>]*>(.*?)</h1>", pagina, re.S)
    rodape = re.search(r'hero-info-footer[^>]*>(.*?)</div>', pagina, re.S)
    partes = [limpo(x) for x in re.findall(r"<span>(.*?)</span>", rodape.group(1), re.S)] if rodape else []
    partes = [p for p in partes if p and p != "|"]
    carga = next((re.sub(r"\D", "", p) for p in partes if re.search(r"\d+\s*horas?", p, re.I)), "")
    nivel = partes[0] if partes else ""
    area = partes[1] if len(partes) > 1 and not re.search(r"\d", partes[1]) else ""
    pre = re.search(r'class="prereq-content">(.*?)</div>', pagina, re.S)
    itens = [limpo(x).strip(" .;") for x in re.findall(r"<li>(.*?)</li>", pre.group(1), re.S)] if pre else []
    turmas = []
    for op in re.finditer(r'<option[^>]*?data-turmas=(["\'])(.*?)\1', pagina, re.S):
        try:
            lista = json.loads(_html.unescape(op.group(2)))
        except ValueError:
            continue
        turmas += [t for t in lista if isinstance(t, dict)]
    return {"url": url, "titulo": limpo(titulo.group(1)) if titulo else "", "carga": carga, "nivel": nivel, "area": area,
            "itens": itens, "turmas": turmas}


def requisitos(itens):
    idade = idade_max = esc = ""
    docs = []
    for it in itens:
        m = re.search(r"idade\D*(\d{1,2})(?:\D+(\d{1,2}))?\s*anos", it, re.I)
        if m and re.search(r"idade", it, re.I):
            idade = m.group(1)
            if re.search(r"\bentre\b|\bat[ée]\b|\ba\b", it, re.I) and m.group(2):
                idade_max = m.group(2)
        elif re.search(r"ensino|fundamental|m[ée]dio|alfabetizad|escolaridade m[íi]nima", it, re.I) and not re.search(r"comprovante", it, re.I):
            esc = it
        else:
            docs.append(it)
    return idade, idade_max, esc, docs


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        texto_psg, urls, total = ler_catalogo()
    except Exception as e:  # noqa: BLE001
        print(f"Senac ES: o catálogo não abriu ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Senac ES (PSG): o catálogo de cursos não abriu ({type(e).__name__}).",
                           "Se a página abre no seu navegador.", LISTA, origem="senac_es.py")
        return 0
    gratuito = citacao_valida(FRASE_GRATUIDADE, texto_psg)
    renda = citacao_valida(FRASE_RENDA, texto_psg)
    ordem = citacao_valida(FRASE_ORDEM, texto_psg)
    if not urls:
        # 13/12/2026: o site respondeu sem a lista (0 cursos e sem a frase do PSG, numa leitura da madrugada) e as 38
        # turmas abertas foram dadas como encerradas. Lista vazia é tratada como página que não abriu: nada se altera.
        print(f"Senac ES: a lista «Curso Gratuito» veio vazia (frase do PSG {'presente' if gratuito else 'ausente'}). "
              "Nada alterado; fica para a próxima leitura.")
        registar_pendencia(base, "Senac ES (PSG): a lista de cursos gratuitos veio vazia; nada foi alterado.",
                           "Se a lista abre no seu navegador com cursos.", LISTA, origem="senac_es.py")
        return 0
    # lista incompleta (páginas que vieram vazias): lê-se o que veio, mas não se encerra nenhuma turma por faltar
    incompleta = bool(total) and len(urls) < total
    if incompleta:
        print(f"Senac ES: a lista veio incompleta ({len(urls)} de {total}); nenhuma turma é encerrada por faltar.")
    print(f"Senac ES: {len(urls)} cursos na lista «Curso Gratuito»; gratuidade {'conferida' if gratuito else 'NÃO conferida'}; "
          f"renda {'conferida' if renda else 'não'}; ordem de inscrição {'conferida' if ordem else 'não'}.")
    if not gratuito:
        registar_pendencia(base, "Senac ES (PSG): a frase de gratuidade saiu da página do PSG; as turmas novas não são publicadas.",
                           "Se o PSG continua gratuito.", PSG, origem="senac_es.py")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(PREFIXO)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(r["Link"].strip())
        else:
            cursos.setdefault(r["Link"].strip(), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(PREFIXO)}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    misto, fora = 0, set()
    for url in urls:
        try:
            c = ler_curso(url)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {url}: não abriu ({type(e).__name__}); fica para amanhã.")
            for link, t in existentes.items():
                if link.startswith(url + "#"):
                    vistos.add(link)  # não se encerram turmas de um curso que não abriu hoje
            continue
        if not c["titulo"] or url in ocultos:
            continue
        idade, idade_max, esc, docs = requisitos(c["itens"])
        if (idade_max and int(idade_max) < 16) or _CRIANCAS.search(c["titulo"]):
            print(f"  - fora (curso para crianças, {idade or '?'} a {idade_max or '?'} anos): {c['titulo'][:50]}")
            fora.add(url)
            continue
        area = _AREA.search("\n".join(c["itens"]))
        # I4 (15/12/2026, auditoria do ChatGPT de 13/12): o «Termo de Preenchimento de requisito/conhecimento específico»
        # que aceita certificado de qualificação ou autodeclaração de experiência não exige ser da área: o curso entra,
        # com o requisito copiado e a nota em «O que falta confirmar» (como o «Comprovante de Conhecimento Específico» do Senac SC)
        termo = next((it for it in c["itens"] if re.search(r"conhecimentos? espec[íi]ficos?", it, re.I)
                      and re.search(r"autodeclara|certificado|conforme informado no campo descri", it, re.I)), "")
        # «conforme informado no campo Descrição» sem nada na descrição: como o «Comprovante de Conhecimento Específico»
        # do Senac SC (decisão de 29/11/2026), entra com a dúvida em «O que falta confirmar»
        termo_vago = bool(termo) and bool(re.search(r"conforme informado no campo descri", termo, re.I))
        if area and termo and re.search(r"conhecimentos? espec[íi]ficos?", area.group(0), re.I):
            area = _AREA.search("\n".join(x for x in c["itens"] if x != termo))
        if area:
            print(f"  - fora (exige ser da área: «{area.group(0)}»): {c['titulo'][:50]}")
            fora.add(url)
            continue
        for t in c["turmas"]:
            if str(t.get("tipo_oferta", "")).upper() != "PSG" or str(t.get("preco", "")).strip() not in ("0.00", "0", "0,00"):
                misto += str(t.get("tipo_oferta", "")).upper() == "MISTO"
                continue
            link = f"{url}#turma-{t.get('id', '')}"
            if link in vistos:
                continue
            vistos.add(link)
            unidade = (t.get("unidade_nome") or "").strip()
            cidade = (t.get("localidade") or unidade).strip()
            cidade = CIDADES.get(cidade, cidade)
            ini, fim = (t.get("data_inicio") or "")[:10], (t.get("data_fim") or "")[:10]
            if sim(t.get("turma_ativa")) and sim(t.get("matricula_online")) and ini and ini > hoje:
                situacao = "Aberta"
            else:
                situacao = "Encerrada"
            horario = limpo(str(t.get("horarios") or "").replace("<br>", "; ")).strip(" ;")
            problemas = []
            if not ini:
                problemas.append("a turma não tem data de início")
            if not t.get("link_gratuito"):
                problemas.append("a turma não tem o link da matrícula gratuita")
            campos = {
                "Título na fonte": c["titulo"], "Unidade na fonte": f"Senac {unidade or cidade}", "Unidade": "", "Cidade": cidade,
                "Link de matrícula": t.get("link_gratuito") or url, "Início": ini, "Fim": fim, "Horário": horario[:200],
                "Dias": "", "Carga horária": c["carga"], "Vagas": "", "Prazo de inscrição": "",
                "Idade mínima": idade, "Escolaridade": esc[:400], "Documentos": "; ".join(docs)[:400],
                "Mais informações": (f"Turma {t.get('nome', '')} ({c['nivel'] or 'curso'}), de {br(ini)} a {br(fim)}. "
                                     f"Horário: {horario or '—'}. Matrícula gratuita pela internet, por ordem de inscrição, "
                                     f"enquanto houver vagas (página do curso, «Selecione a localidade»: {cidade})."),
                "Local na fonte": cidade, "Modo de inscrição": "online", "Situação": situacao,
                "Última verificação": hoje, "Falhas seguidas": 0,
                "Evidência": (f"Página do curso no Senac ES ({url}), turma {t.get('nome', '')} em {cidade}: tipo de oferta "
                              f"«{t.get('tipo_oferta')}», preço «{t.get('preco')}», início «{br(ini)}», fim «{br(fim)}», "
                              f"matrícula online «{t.get('matricula_online')}»; pré-requisitos: «{'; '.join(c['itens'])[:300]}»")[:1500],
                "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
                f"{hoje}: ok (turma PSG com preço 0,00, datas e link de matrícula gratuita na página oficial do curso).",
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
                curso = cursos.get(url)
                if not curso:
                    reqs = "\n".join(x for x in [REQUISITO_RENDA if renda else "", esc, termo] if x)
                    novo = {
                        "ID": id_curso(url, c["titulo"]), "Estado": "Novo", "Título": c["titulo"][:200], "Entidade": ENTIDADE,
                        "Link": url, "Local": "BR-ES", "Modalidade": "presencial", "País": "BR", "Região": "Espírito Santo",
                        "Cidade": "", "Descrição": "", "Origem da descrição": "", "Necessidades": necessidades(c["area"], c["titulo"]),
                        "Perfis": "todos", "Condição de acesso": "", "Requisitos": reqs, "Certificado": "desconhecido",
                        "Inscrições até": "", "Início": "", "Duração": f"{c['carga']} horas" if c["carga"] else "",
                        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                        "Notas": "",
                        "Como me inscrever": ("1. Abra a página do curso no site do Senac ES.\n"
                                              "2. Em \"Turmas\", escolha a cidade em \"Selecione a localidade\".\n"
                                              "3. Na turma gratuita (Programa Senac de Gratuidade), clique para fazer a matrícula e siga os passos.\n"
                                              "4. A vaga é por ordem de inscrição: leve os documentos pedidos na data marcada."),
                        "Nota da verificação": f"{hoje}: curso criado a partir de uma turma PSG da página oficial do curso no Senac ES.",
                        **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                        "Evidência": " | ".join(x for x in [
                            f"gratuito: «{FRASE_GRATUIDADE}» ({PSG})" if gratuito else "",
                            f"renda: «{FRASE_RENDA}» ({PSG})" if renda else "",
                            f"vagas: «{FRASE_ORDEM}» ({PSG})" if ordem else ""] if x),
                        "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "renda" if renda else "",
                                                                    "vagas" if ordem else ""] if x),
                        "Renda máxima": REQUISITO_RENDA if renda else "",
                        "O que falta confirmar": " ".join(x for x in [
                            "" if gratuito else "A página oficial não diz que o curso é gratuito.",
                            ("A página pede um requisito de conhecimento específico «conforme informado no campo Descrição», "
                             "mas a descrição não diz qual (confirme com o Senac).") if termo_vago else
                            ("O curso pede um termo de conhecimento específico: vale certificado de qualificação, declaração "
                             "do empregador ou autodeclaração de experiência (confirme com o Senac).") if termo else ""] if x),
                    }
                    cursos_novos.append(novo)
                    curso = cursos[url] = novo["ID"]
                novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                              "Link da turma": link, "Primeiro visto": hoje, **campos})
                estado_final[link] = (curso, situacao, not problemas)
            print(f"  {'·' if ex else '+'} {c['titulo'][:45]} | {cidade} | aulas {ini} a {fim} | {situacao}"
                  + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))
    if misto:
        print(f"Senac ES: {misto} turmas «MISTO» (parte das vagas paga) ficaram de fora.")
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada" and not incompleta:
            nota_fim = ("Fora das regras do site (curso para crianças ou que exige ser da área)."
                        if link.split("#")[0] in fora else "Saiu do catálogo de cursos gratuitos do Senac ES.")
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje, "Notas": nota_fim}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma PSG aberta aprovada na auditoria e gratuidade escrita na página oficial do PSG do Senac ES."
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        if r["Link"].strip() in fora:
            alteracoes_cursos.append((r["_linha"], {"Estado": "Oculto", "Situação das inscrições": "Encerrado",
                                                    "Nota da verificação": f"{hoje}: oculto pelo leitor: curso para crianças ou que exige ser da área."}))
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
    print(f"\nSenac ES: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
