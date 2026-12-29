"""Uma página por curso, para buscadores e assistentes de IA (pedido do responsável, 30/11/2026).

Quem pesquisa «curso gratuito de eletricista SENAI Belém» deve cair numa página só daquele curso: o que se aprende,
onde e quando, requisitos, documentos, como se inscrever e o link oficial. A página é escrita no HTML (os assistentes de
IA não executam JavaScript) e liga para as páginas do estado, da cidade e do tema, e para cursos parecidos.

Uma página de curso nunca sai do ar (a mesma regra das cidades, M18): o curso fica registado em
estado/paginas_cursos.json e, quando deixa de estar aberto, a página diz que as inscrições estão encerradas, com a data
em que foi visto aberto pela última vez, e sugere cursos parecidos que estão abertos.

Os textos só usam o que está em dados/cursos.json (que já passou pelas regras e pela verificação): nada é deduzido.
"""
import datetime
import html
import janela
import json
import os
import re
import unicodedata

import cartao_curso
import paginas_guias
import seo

REGISTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "paginas_cursos.json")
PREFIXO = "curso-"
AVISO_GRATUIDADE = "A página oficial não diz por escrito que este curso é gratuito: confirme antes de se inscrever."


def slug(s):
    t = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def ficheiro_de(c):
    return f"{PREFIXO}{slug(c.get('titulo'))[:60].strip('-')}-{slug(c.get('id'))}.html"


def data_br(iso):
    try:
        return datetime.date.fromisoformat((iso or "")[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return ""


def ler_registo():
    try:
        with open(REGISTO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def e(s):
    return html.escape(str(s or ""))


def linha(rotulo, valor):
    return f"<dt>{e(rotulo)}</dt><dd>{valor}</dd>" if valor else ""


def situacao_texto(c, hoje):
    prazos = [t.get("prazo") for t in c.get("turmas") or [] if t.get("prazo") and t["prazo"] >= hoje and not t.get("por_abrir")]
    if c.get("inscricoes_ate") and not c.get("data_por_confirmar") and c["inscricoes_ate"][:10] >= hoje:
        prazos.append(c["inscricoes_ate"][:10])
    if c.get("so_futuro") or (c.get("situacao") == "Por abrir" and c.get("abertura")) or janela.abre_depois(c, hoje):
        ab = c.get("abertura") or next((t.get("abertura") for t in c.get("turmas") or [] if t.get("abertura")), "")
        return f"Inscrições abrem em {data_br(ab)}" if ab else "Inscrições ainda não abriram"
    import paginas_lugar as pl
    if pl.so_lista_espera(c):  # 26/12/2026 (auditoria): a vaga depende de chamada
        return f"Inscrição em lista de espera até {data_br(min(prazos))}" if prazos else "Inscrição em lista de espera"
    if prazos:
        return f"Inscrições abertas até {data_br(min(prazos))}"
    return "Inscrições abertas"


def certificado_texto(c):
    return {"gratuito": "Certificado gratuito", "sim": "Dá certificado (a página não diz se tem custo)",
            "sem certificado": "Sem certificado"}.get(c.get("certificado"), "Não informado")


def maiuscula(s):
    return s[:1].upper() + s[1:]


def sem_prerequisito(texto):
    """Tira do texto de inscrição o «Pré-requisito: …» quando a escolaridade e a idade já aparecem em linhas próprias."""
    return re.sub(r"\s*Pr[ée]-requisito:.*$", "", texto or "").strip()


def turmas_html(c, hoje):
    linhas = []
    for t in c.get("turmas") or []:
        if t.get("prazo") and t["prazo"] < hoje:
            continue
        loc = t.get("local") or {}
        partes = [x for x in [t.get("cidade"), t.get("unidade")] if x]
        quando = (f"aulas de {data_br(t.get('inicio'))} a {data_br(t.get('fim'))}" if t.get("inicio") and t.get("fim")
                  else f"início em {data_br(t.get('inicio'))}" if t.get("inicio") else "")
        info = [x for x in [quando, t.get("horario"), (f"inscrições até {data_br(t.get('prazo'))}" if t.get("prazo") else ""),
                            (f"inscrições abrem em {data_br(t.get('abertura'))}" if t.get("por_abrir") and t.get("abertura") else "")] if x]
        endereco = ", ".join(x for x in [loc.get("morada"), loc.get("bairro"), loc.get("municipio")] if x)
        extra = [x for x in [f"Endereço: {endereco}" if endereco else "", f"Telefone: {loc['telefone']}" if loc.get("telefone") else "",
                             f"Escolaridade: {t['escolaridade']}" if t.get("escolaridade") else "",
                             f"Idade mínima: {t['idade_minima']} anos" if t.get("idade_minima") else "",
                             f"Documentos: {t['documentos']}" if t.get("documentos") else "",
                             f"Como se inscrever: {sem_prerequisito(t['info']) if (t.get('escolaridade') or t.get('idade_minima')) else t['info']}"
                             if t.get("info") else ""] if x]
        link = (f' <a href="{e(t["link"])}" rel="noopener">Página oficial da turma</a>'
                if str(t.get("link") or "").startswith("http") and ".pdf" not in str(t.get("link")).lower() else "")
        # 6/12/2026 (pedido do responsável): o nome da turma numa linha própria e espaço entre as turmas (estilo.css)
        linhas.append(f"<li><strong>{e(' – '.join(partes) or 'Turma')}</strong><br>{e(maiuscula(' · '.join(info)))}"
                      f"{'.' if info else ''}{link}"
                      + ("<br>" + "<br>".join(e(x) for x in extra) if extra else "") + "</li>")
    return ("<h2>Turmas</h2><ul class=\"turmas-estaticas\">" + "".join(linhas) + "</ul>") if linhas else ""


def como_inscrever_html(c, hoje=""):
    passos = [p for p in c.get("como_me_inscrever") or [] if p]
    turmas = [t for t in c.get("turmas") or [] if not (t.get("prazo") and hoje and t["prazo"] < hoje)]
    destino = c.get("destino") or next((t.get("destino") for t in turmas if t.get("destino")), None) or {}
    nota = destino.get("nota") or ""
    procurar = destino.get("procurar") or ""
    partes = []
    if passos:
        partes.append("<ol>" + "".join(f"<li>{e(p)}</li>" for p in passos) + "</ol>")
    elif any(t.get("info") for t in turmas):
        # 6/12/2026: a inscrição de cada turma (presencial na unidade, pela internet…) está na lista de turmas acima
        partes.append("<p>Veja em cada turma, acima, onde e como fazer a inscrição.</p>")
    # quando a oferta só existe num edital em PDF (sem página própria do curso), o botão leva ao edital
    pdfs = {str(t.get("link") or "").split("#")[0] for t in turmas if ".pdf" in str(t.get("link") or "").lower()}
    pdf = next(iter(pdfs)) if len(pdfs) == 1 and destino.get("tipo") == "pdf" and not c.get("pagina_propria") else ""
    if pdf.startswith("http"):
        # 6/12/2026: a página do curso no catálogo da entidade não fala da gratuidade nem das turmas do edital
        # (decisão do responsável: o link tem de prometer o que a nossa página diz), por isso o botão leva ao edital
        partes.append(f"<p>As vagas gratuitas, as turmas e a forma de inscrição estão no edital oficial. No PDF, procure "
                      f"«{e(c.get('titulo'))}» (no celular, com a busca do leitor de PDF).</p>")  # 26/12/2026: sem «perto do fim»
    elif nota:
        partes.append(f"<p>{e(nota)}</p>")
    elif procurar and destino.get("tipo") == "lista":
        partes.append(f"<p>O link abre uma lista geral: nela, procure «{e(procurar)}».</p>")
    url = c.get("url") or ""
    if pdf.startswith("http"):
        partes.append(f'<p><a class="botao acao" href="{e(pdf)}" rel="noopener">Abrir o edital oficial (PDF)</a>'
                      + (f' <a href="{e(url)}" rel="noopener">Página dos editais</a>' if url.startswith("http") else "") + "</p>")
    elif url.startswith("http"):
        partes.append(f'<p><a class="botao acao" href="{e(url)}" rel="noopener">Ir para a página oficial</a></p>')
    return "<h2>Como se inscrever</h2>" + "".join(partes) if partes else ""


VAGAS = {"ordem": "Por ordem de inscrição: inscreva-se cedo", "sorteio": "Por sorteio entre os inscritos"}


def onde_texto(c, cidades):
    if c.get("modalidade") == "online":
        return "On-line, de qualquer lugar"
    lugar = ", ".join(cidades[:8]) + (" e outras cidades" if len(cidades) > 8 else "") if cidades else ""
    rotulo = "Presencial e on-line" if c.get("modalidade") == "misto" else "Presencial"  # como em app.js (12/12/2026)
    return f"{rotulo}: {lugar} ({c.get('regiao')})" if lugar else f"{rotulo}: {c.get('regiao') or ''}"


# Assunto (área) de cada curso, {id: «Beleza e estética»}, preenchido pelo construir_site antes de gerar as páginas
# (29/12/2026): os «Cursos parecidos» passam a ser da mesma área; antes eram só do mesmo tema largo («emprego»), e um
# curso de administração sugeria informática, um de tecnologia sugeria um de mechas.
ASSUNTOS = {}


def pagina_aberta(c, hoje, cidades, nav, parecidos):
    # 6/12/2026 (pedido do responsável): o mesmo cartão da lista de cursos (cartao_curso.py), escrito no HTML
    turmas = [t for t in c.get("turmas") or [] if not (t.get("prazo") and t["prazo"] < hoje)]
    lugar = onde_texto(c, cidades).split(": ", 1)[-1] if c.get("modalidade") != "online" else ""
    return (cartao_curso.cartao(c, turmas, cidades, lugar) + nav + parecidos)


def pagina_encerrada(info, nav, parecidos):
    return (f"<h1>{e(info.get('titulo'))}</h1>\n<p class=\"meta\">{e(info.get('entidade'))}</p>\n"
            f"<p class=\"aviso\"><strong>As inscrições deste curso estão encerradas.</strong> Ele esteve aberto no site até "
            f"{e(data_br(info.get('ultimo')))}. Cursos como este costumam abrir novas turmas: volte em breve, ou veja abaixo "
            "cursos parecidos com inscrições abertas.</p>\n" + nav + parecidos)


def pagina_fora(info, nav, parecidos):
    """Curso tirado do site por uma regra (Estado «Oculto»; 15/12/2026): não se diz que as inscrições fecharam."""
    return (f"<h1>{e(info.get('titulo'))}</h1>\n<p class=\"meta\">{e(info.get('entidade'))}</p>\n"
            "<p class=\"aviso\"><strong>Este curso não está mais no site.</strong> O Estudar de Graça só mostra cursos "
            "gratuitos em que a vaga não se disputa por prova, notas ou entrevista, e que estão abertos a qualquer pessoa. "
            "Veja abaixo cursos parecidos com inscrições abertas.</p>\n" + nav + parecidos)


def _parenteses_longos(t):
    return re.sub(r"\s*\([^()]{13,}\)", "", t).strip()


TITULO_CURSO_MAX = 70  # 22/12/2026: o limite de 60 é de exibição, não de posição; até 70 para não perder a cidade


def _simples(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _tira_lugar(nome, lugar):
    """O nome sem a cidade que já traz («Técnico em Administração – Itaituba» → «Técnico em Administração»)."""
    if not lugar:
        return nome
    padrao = r"\s*(?:[–-]|,|\bem\b|\bde\b)?\s*\(?" + re.escape(lugar) + r"\)?(?=\s*(?:[–(,-]|$))"
    sem = re.sub(padrao, "", nome, count=1, flags=re.I).strip(" –-,")
    return sem if len(sem) >= 8 else nome


def titulo_curso(nome, lugar, gratis=True, rotulo=None, maximo=TITULO_CURSO_MAX):
    """Título das páginas de curso num só padrão (pedido do responsável, 22/12/2026):
    «Nome do curso – curso gratuito em Cidade» ou «Nome do curso – curso gratuito on-line»; nos fechados,
    «Nome do curso – Cidade – inscrições encerradas». O nome do site não entra (o Google mostra-o à parte). A cidade e o
    «gratuito» nunca saem; se não couber, tiram-se os parênteses compridos do nome, depois a palavra «curso» e só então
    se corta o nome. Se o nome já traz a cidade, ela passa para o fim, como nos outros. Sem prova de gratuidade, «curso em Cidade»."""
    nome = re.sub(r"\s+", " ", nome or "").strip() or "Curso sem nome"
    lugar = (lugar or "").strip()
    curso = "curso gratuito" if gratis else "curso"
    if rotulo:
        sem_lugar, com_lugar = f" – {rotulo}", (f" – {lugar} – {rotulo}" if lugar else f" – {rotulo}")
    elif lugar == "on-line" or not lugar:
        sem_lugar = com_lugar = f" – {curso} on-line" if lugar else f" – {curso}"
    else:
        sem_lugar, com_lugar = f" – {curso}", f" – {curso} em {lugar}"
    tem = bool(lugar) and lugar != "on-line" and f" {_simples(lugar)} " in f" {_simples(nome)} "
    base = _tira_lugar(nome, lugar) if tem else nome
    fim = com_lugar if (not tem or base != nome) else sem_lugar
    if len(base) + len(fim) <= maximo:
        return base + fim
    base = _parenteses_longos(base) or base
    if len(base) + len(fim) <= maximo:
        return base + fim
    if fim.startswith(" – curso gratuito em "):
        fim = fim.replace(" – curso gratuito em ", " – gratuito em ", 1)
        if len(base) + len(fim) <= maximo:
            return base + fim
    sobra = max(30, maximo - len(fim))  # o nome não fica com menos de 30 caracteres (o título pode passar um pouco)
    return cortar_nome(base, sobra) + fim


def _lugar_fechado(info):
    """Cidade (ou estado, ou «on-line») das páginas de cursos fechados, para os títulos não se repetirem."""
    lugar = ((info.get("cidades") or [""])[0] or "").strip()
    if not lugar and info.get("local") == "online":
        return "on-line"
    return lugar or (info.get("local") or "").replace("BR-", "")


def cortar_nome(texto, maximo):
    if len(texto) <= maximo:
        return texto
    return texto[:maximo - 1].rsplit(" ", 1)[0].rstrip(" ,.;:–-(") + "…"


def desambiguar_cursos(paginas):
    """Títulos iguais em páginas diferentes: primeiro deixa-se o nome inteiro (o corte é que os igualava, ex.: «Técnico
    Subsequente em…»), até 100 caracteres; se ainda se repetirem e as instituições forem outras, junta-se a instituição.
    Devolve {ficheiro: título}."""
    def repetidos(titulos):
        g = {}
        for f, t in titulos.items():
            g.setdefault(t, []).append(f)
        return [fs for fs in g.values() if len(fs) > 1]
    info_de = {f: (info, monta) for f, _, info, monta in paginas}
    finais = {f: t for f, t, _, _ in paginas}
    for fs in repetidos(finais):
        for f in fs:
            info, monta = info_de[f]
            finais[f] = monta(info.get("titulo") or "", maximo=100)
    for fs in repetidos(finais):
        ents = [re.sub(r"\s*\(.*$", "", info_de[f][0].get("entidade") or "").strip() for f in fs]
        if len(set(ents)) < 2:
            continue
        for f, ent in zip(fs, ents):
            info, monta = info_de[f]
            if ent:
                finais[f] = monta(f"{(info.get('titulo') or '').strip()} ({cortar_nome(ent, 30)})", maximo=100)
    # mesma instituição (auditoria do ChatGPT de 22/12/2026: 17 títulos repetidos em 37 fichas). (a) Nomes que só
    # diferem no fim, depois dos 100 caracteres («EducaSUS – … – PSE – EJA» e «… – Educação Infantil»): fica o começo
    # curto e a parte que distingue. (b) Cidades diferentes: junta-se a primeira cidade que só um deles tem. (c) Nomes
    # e cidades iguais (o mesmo curso em duas linhas, quase sempre já encerrado): numera-se pela data de entrada.
    for fs in repetidos(finais):
        nomes = [(info_de[f][0].get("titulo") or "").split() for f in fs]
        n = 0
        while all(len(x) > n for x in nomes) and len({x[n] for x in nomes}) == 1:
            n += 1
        caudas = [" ".join(x[n:]).strip(" –-") for x in nomes]
        if n and all(caudas) and len(set(caudas)) == len(fs):
            comeco = cortar_nome(" ".join(nomes[0][:n]).strip(" –-"), 40)
            for f, cauda in zip(fs, caudas):
                info, monta = info_de[f]
                finais[f] = monta(f"{comeco} – {cauda}", maximo=100)
    for fs in repetidos(finais):
        cids = [list(info_de[f][0].get("cidades") or []) for f in fs]
        if len({tuple(sorted(c)) for c in cids}) == len(fs):
            for f, c in zip(fs, cids):
                outras = {x for g in cids if g is not c for x in g}
                so_deste = [x for x in c if x not in outras]
                if so_deste:
                    info, monta = info_de[f]
                    finais[f] = monta(f"{(info.get('titulo') or '').strip()} ({so_deste[0]})", maximo=100)
    for fs in repetidos(finais):
        ordem = sorted(fs, key=lambda f: (info_de[f][0].get("desde") or "", f))
        for i, f in enumerate(ordem[1:], start=2):
            info, monta = info_de[f]
            finais[f] = monta(f"{(info.get('titulo') or '').strip()} ({i})", maximo=100)
    return finais


def desambiguar(paginas, encurtar, cortar_palavra, TITULO_MAX=60):
    """Títulos (<title>) diferentes para páginas diferentes (auditoria de 12/12/2026: 122 títulos repetidos em 452
    páginas). O título é encurtado para 60 caracteres e, nos cursos com o mesmo nome noutra cidade, escola ou edital, o
    corte deixava só o nome («Técnico em Informática» em 20 cidades do Pará). Quando o título curto se repete, usa-se o
    título completo de cada curso sem o que é igual no fim de todos («(PSA Sectet 2027/01)», «(Seleção Complementar …)»)
    e sem parênteses longos; se ainda passar de 60, corta-se o começo comum e fica a parte que distingue. Se os nomes
    forem iguais, junta-se a instituição e, depois, a sigla do estado. Devolve {ficheiro: título sem o nome do site}."""
    if not encurtar or not cortar_palavra:
        return {}
    curtos = {f: encurtar(t) for f, t, _ in paginas}
    grupos = {}
    for f, t, info in paginas:
        grupos.setdefault(curtos[f], []).append((f, t, info))
    finais = {}
    for curto, g in grupos.items():
        if len(g) < 2:
            continue
        fim = next((x for x in (" – inscrições encerradas", " – não está mais no site") if x in curto), "")
        nomes = [(info.get("titulo") or "").split() for _, _, info in g]
        if len({" ".join(n) for n in nomes}) == len(g):
            k = 0  # palavras iguais no fim de todos
            while all(len(n) > k + 1 for n in nomes) and len({n[-1 - k] for n in nomes}) == 1:
                k += 1
            p = 0  # palavras iguais no começo de todos
            while all(len(n) > p + 1 for n in nomes) and len({n[p] for n in nomes}) == 1:
                p += 1
            for (f, _, _), n in zip(g, nomes):
                inteiro = _parenteses_longos(" ".join(n[:len(n) - k]).rstrip(" –-:"))
                if len(inteiro + fim) <= TITULO_MAX:
                    finais[f] = inteiro + fim
                    continue
                comeco, resto = " ".join(n[:p]).rstrip(" –-:"), _parenteses_longos(" ".join(n[p:len(n) - k]).strip(" –-:"))
                sobra = TITULO_MAX - len(resto) - len(fim) - 3
                finais[f] = ((cortar_palavra(comeco, sobra) + " – " if sobra >= 15 and comeco else "") + resto + fim)
                finais[f] = cortar_palavra(finais[f], TITULO_MAX)
        else:
            # nomes iguais: o que distingue é a instituição, a cidade ou o estado (o primeiro que difere em todos)
            def chaves(info):
                ent = re.sub(r"\s*\(.*$", "", info.get("entidade") or "")
                cid = (info.get("cidades") or [""])[0]
                return [ent, cid, (info.get("local") or "").replace("BR-", "")]
            vals = [chaves(info) for _, _, info in g]
            escolha = max(range(3), key=lambda i: (len({v[i] for v in vals}), -i))
            if len({v[escolha] for v in vals}) < 2:
                continue  # o mesmo curso, da mesma instituição, no mesmo lugar: não há o que juntar ao título
            for (f, _, info), v in zip(g, vals):
                nome = re.sub(r"\s+", " ", info.get("titulo") or "").strip()
                extra = v[escolha]
                if not extra:
                    continue
                lugar = TITULO_MAX - len(fim) - 3
                cabe = max(24, lugar - len(extra))  # o nome não fica com menos de 24 caracteres
                finais[f] = cortar_palavra(nome, cabe) + " – " + cortar_palavra(extra, lugar - min(cabe, len(nome))) + fim
        # o que ainda se repete leva a sigla do estado
        vistos = {}
        for f, _, info in g:
            vistos.setdefault(finais.get(f, curto), []).append((f, info))
        for t, fs in vistos.items():
            if len(fs) > 1 and len({(info.get("local") or "") for _, info in fs}) > 1:
                for f, info in fs:
                    uf = (info.get("local") or "").replace("BR-", "")
                    if uf and uf != "online":
                        sem = t[: -len(fim)] if fim and t.endswith(fim) else t
                        finais[f] = cortar_palavra(sem, TITULO_MAX - len(fim) - 5) + f" ({uf})" + fim
    return finais


def gerar(cursos, cfg, montar, docs, cidades_de, ficheiro_estado, ficheiro_cidade, ficheiros_tema, guardar_registo=True):
    """Grava as páginas dos cursos. Devolve ({ficheiro: data da última mudança}, {id do curso: ficheiro})."""
    hoje = janela.hoje()  # data de Brasília, a mesma da exportação (janela.py)
    for f in os.listdir(docs):
        if f.startswith(PREFIXO) and f.endswith(".html"):
            os.remove(os.path.join(docs, f))
    registo = ler_registo()
    # o endereço de um curso não muda se o título mudar (30/11/2026): a página já indexada continua a mesma
    por_id = {info["id"]: f for f, info in sorted(registo.items(), key=lambda x: x[1].get("desde", ""), reverse=True) if info.get("id")}
    abertos = {}
    for c in cursos:
        if not c.get("id") or not c.get("titulo"):
            continue
        f = por_id.get(c["id"]) or ficheiro_de(c)
        cid = cidades_de(c) if c.get("modalidade") != "online" else []
        abertos[f] = (c, cid)
        r = registo.setdefault(f, {"desde": hoje})
        r.update({"id": c["id"], "titulo": c["titulo"], "entidade": c.get("entidade", ""), "local": c.get("local", ""),
                  "regiao": c.get("regiao", ""), "cidades": cid[:20], "temas": c.get("necessidades") or [],
                  "ultimo": c.get("verificado_em") or hoje})
        if ASSUNTOS.get(c["id"]):
            r["assunto"] = ASSUNTOS[c["id"]]  # fica no registro: o curso encerrado continua a saber a sua área
    if guardar_registo:
        with open(REGISTO, "w", encoding="utf-8") as fh:
            json.dump(registo, fh, ensure_ascii=False, indent=0, sort_keys=True)
    mapa = {c["id"]: f for f, (c, _) in abertos.items()}

    def nav(info):
        ligs = []
        uf = info.get("local", "")
        if uf in ficheiro_estado:
            ligs.append(f'<a href="{ficheiro_estado[uf]}">cursos e oficinas {e(info.get("em_estado") or "no estado")}</a>')
        for cidade in info.get("cidades", [])[:4]:
            fc = ficheiro_cidade.get((uf, cidade))
            if fc:
                ligs.append(f'<a href="{fc}">em {e(cidade)}</a>')
        if uf == "online":
            ligs.append('<a href="cursos-gratuitos-online.html">todos os cursos on-line</a>')
        for t in info.get("temas", []):
            if t in ficheiros_tema:
                ligs.append(f'<a href="{ficheiros_tema[t][0]}">{e(ficheiros_tema[t][1])}</a>')
        return ('<p class="nota-pagina">Mais cursos e oficinas gratuitos: ' + " · ".join(ligs)
                + ' · <a href="cursos-por-lugar.html">por tema, estado e cidade</a>.</p>\n') if ligs else ""

    def parecidos(info, proprio):
        """Até seis cursos abertos para sugerir. Primeiro os da mesma área (assunto): os da mesma cidade, depois os do
        mesmo estado, depois os on-line; presencial de outro estado não entra. Só se a área der menos de três é que
        se completa com os do mesmo tema largo, do mesmo lugar ou on-line. Nunca dois com o mesmo título."""
        local, cids = info.get("local"), set(info.get("cidades") or [])
        assunto = info.get("assunto") or ASSUNTOS.get(info.get("id"))
        livres = [(c, f, cid) for f, (c, cid) in abertos.items() if f != proprio and not c.get("so_futuro")]

        def perto(x):  # 0 mesma cidade, 1 mesmo estado (ou on-line com on-line), 2 on-line, 9 presencial de outro estado
            c, _, cid = x
            if cids and cids & set(cid):
                return 0
            if c.get("local") == local:
                return 1
            return 2 if c.get("modalidade") == "online" else 9

        da_area = sorted((x for x in livres if assunto and ASSUNTOS.get(x[0].get("id")) == assunto and perto(x) < 9), key=perto)
        temas = set(info.get("temas") or [])
        do_tema = sorted((x for x in livres if temas & set(x[0].get("necessidades") or []) and perto(x) < 9
                          and x not in da_area), key=perto) if len(da_area) < 3 else []
        escolha, titulos = [], {(info.get("titulo") or "").strip().lower()}
        for c, f, _ in da_area + do_tema:
            t = (c.get("titulo") or "").strip().lower()
            if t not in titulos:
                titulos.add(t)
                escolha.append((c, f))
            if len(escolha) == 6:
                break
        if not escolha:
            return ""
        return ("<h2>Cursos parecidos com inscrições abertas</h2><ul>" + "".join(
            f'<li><a href="{f}">{e(c.get("titulo"))}</a> – {e(c.get("entidade"))}'
            f'{" (on-line)" if c.get("modalidade") == "online" else ""}</li>' for c, f in escolha) + "</ul>")

    estados = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "") for l in cfg["cursos"]["locais"]
               if str(l.get("id", "")).startswith("BR-")}
    datas = {}
    paginas = []
    for f, info in registo.items():
        from paginas_lugar import em  # «no Ceará», «na Bahia»
        info = dict(info, em_estado=em(estados[info["local"]]) if info.get("local") in estados else "")
        if not re.sub(r"[\W_]+", "", info.get("titulo") or ""):  # título vazio ou só «-» na planilha: a página precisa de um nome (acessibilidade, 18/12/2026)
            info["titulo"] = "Curso sem nome"
        if f in abertos:
            c, cid = abertos[f]
            corpo = pagina_aberta(c, hoje, cid, nav(info) + paginas_guias.nota_curso(c), parecidos(info, f))
            onde = "on-line" if c.get("modalidade") == "online" else (", ".join(cid[:3]) or c.get("regiao") or "")
            # sem prova de gratuidade, o título e a descrição não dizem «gratuito» (auditoria de 8/12/2026)
            gratis = c.get("gratuidade_comprovada") is not False
            lugar = "on-line" if c.get("modalidade") == "online" else ((cid[:1] or [""])[0] or c.get("regiao") or "")
            titulo = titulo_curso(c["titulo"], lugar, gratis)
            monta = (lambda n, lugar=lugar, gratis=gratis, **k: titulo_curso(n, lugar, gratis, **k))
            desc = (f"{c['titulo']}, de {c.get('entidade', '')}: curso{' gratuito' if gratis else ''}"
                    + (" on-line" if c.get("modalidade") == "online" else f" presencial em {onde}")
                    + ("" if gratis else ", gratuidade por confirmar")
                    + f". {situacao_texto(c, hoje)}. Requisitos, como se inscrever e o link oficial.")
        elif info.get("id") in (cfg.get("_cursos_ocultos") or ()):
            corpo = pagina_fora(info, nav(info), parecidos(info, f))
            lugar = _lugar_fechado(info)
            titulo = titulo_curso(info.get("titulo", ""), lugar, rotulo="não está mais no site")
            monta = (lambda n, lugar=lugar, **k: titulo_curso(n, lugar, rotulo="não está mais no site", **k))
            desc = f"{info.get('titulo', '')}, de {info.get('entidade', '')}: este curso não está mais no site. Veja cursos parecidos abertos."
        else:
            corpo = pagina_encerrada(info, nav(info), parecidos(info, f))
            lugar = _lugar_fechado(info)
            titulo = titulo_curso(info.get("titulo", ""), lugar, rotulo="inscrições encerradas")
            monta = (lambda n, lugar=lugar, **k: titulo_curso(n, lugar, rotulo="inscrições encerradas", **k))
            desc = f"{info.get('titulo', '')}, de {info.get('entidade', '')}: inscrições encerradas. Veja cursos parecidos abertos."
        # dados estruturados (regra M22): Course nas abertas, migalhas em todas
        url_site = cfg.get("url_site", "")
        uf = info.get("local", "")
        passos = [(cfg["nome"], "index.html")]
        if uf in ficheiro_estado:
            passos.append((f"Cursos e oficinas {info['em_estado'] or 'no estado'}", ficheiro_estado[uf]))
        elif uf == "online":
            passos.append(("Cursos on-line", "cursos-gratuitos-online.html"))
        passos.append((info.get("titulo", ""), None))
        corpo += seo.bloco(seo.migalhas(url_site, passos))
        if f in abertos:
            corpo += seo.bloco(seo.curso(c, url_site, f, cid, c.get("descricao") or desc))
        paginas.append((f, corpo, titulo, desc, info, monta))
        datas[f] = (info.get("ultimo") or hoje)[:10]
    # um só padrão de título (22/12/2026); desambiguar() (12/12/2026) fica para referência, já não é usado
    finais = desambiguar_cursos([(f, t, info, monta) for f, _, t, _, info, monta in paginas])
    for f, corpo, titulo, desc, _, _ in paginas:
        with open(os.path.join(docs, f), "w", encoding="utf-8") as fh:
            fh.write(montar(corpo, e(finais.get(f, titulo)), desc, f, titulo_pronto=True))
    return datas, mapa
