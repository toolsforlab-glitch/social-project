"""Cartão do curso na página fixa, com a mesma estrutura e as mesmas classes do cartão da lista de cursos (app.js,
«cartao»), escrito no HTML para o Google ler sem JavaScript (pedido do responsável, 6/12/2026: as páginas fixas e a
lista devem ter a mesma estética). Partes que dependem do navegador (filtros ao clicar, «Ouvir», lembrete no
calendário, WhatsApp) ficam de fora; o texto e a ordem são os da lista."""
import html
import re
import urllib.parse

import janela

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]
ESCOLARIDADE_TXT = {
    "Saber ler e escrever": "Saber ler e escrever", "Fundamental incompleto": "Ter estudado parte do ensino fundamental",
    "Fundamental completo": "Ter o ensino fundamental completo", "Médio incompleto": "Ter começado o ensino médio",
    "Médio completo": "Ter o ensino médio completo", "Superior": "Ter curso superior"}
GRATUIDADE_AVISO = "A página oficial não diz por escrito que este curso é gratuito: confirme antes de se inscrever"


def e(s):
    return html.escape(str(s or ""))


def data_bonita(iso):
    p = (iso or "")[:10].split("-")
    return f"{int(p[2])} de {MESES[int(p[1]) - 1]} de {p[0]}" if len(p) == 3 and all(p) else ""


def data_curta(iso):
    p = (iso or "")[:10].split("-")
    return f"{p[2]}/{p[1]}" if len(p) == 3 else ""


def simples(x):
    x = re.sub(r"[.;,]\s*$", "", re.sub(r"\s+", " ", str(x or "")).strip())
    return x[:1].upper() + x[1:]


def partes_de(texto):
    t = str(texto or "")
    t = re.sub(r"\s*\n+\s*", "; ", t)
    t = re.sub(r"(^|;\s*)(?:\d{1,2}|[a-e])[).]\s+", r"\1", t)
    t = re.sub(r"\s+(?:\d{1,2})\)\s+(?=[A-ZÀ-Ú])", "; ", t)
    t = re.sub(r"\s+(?=Requisito\s+(?:de\s+idade|espec[íi]fico)\s*:)", "; ", t, flags=re.I)
    t = re.sub(r"(Requisito\s+de)\s+(Idade)", "\\1\u0001\\2", t, flags=re.I)
    # «CABELEIREIRO ASSISTENTE – Idade mínima: 18 anos» fica numa linha só: depois de «–» ou «:» não se corta (8/12/2026)
    t = re.sub(r"([^;\s–:-])\s+(?=(?:Escolaridade|Idade)(?:\s+m[íi]nima)?\s*:)", r"\1; ", t)
    t = re.sub(r"([^;\s–:-])\s+(?=Idade\s+(?:m[íi]nima|maior|igual|a partir))", r"\1; ", t)
    return [p.replace("\u0001", " ").strip() for p in re.split(r";\s*|\.\s+(?=[A-ZÀ-Ú])", t) if p.strip()]


PALAVRAS_IDADE = set("o a aluno aluna candidato candidata devera deverá no na do da de inicio início curso ter possuir "
                     "idade minima mínima minimo mínimo anos completos ou mais a partir maior igual".split())


def chave_idade(x):
    """Linha que só diz a idade mínima («Ter idade mínima de 18 anos», «O aluno deverá, no início do curso, ter no
    mínimo 18 anos de idade»): a mesma chave para não repetir (auditoria de 8/12/2026)."""
    m = re.search(r"(\d+)\s*anos", x, re.I)
    if not m:
        return ""
    resto = [w for w in re.findall(r"[a-zà-ú]+", x.lower()) if w not in PALAVRAS_IDADE]
    return f"idade:{m.group(1)}" if not resto else ""


def ja_dito(texto, fonte):
    """O público («Condição de acesso») já está nos requisitos com outras palavras: a maioria das palavras importantes
    dele aparece no texto da fonte (ex.: CadÚnico e cidades do programa)."""
    palavras = {w for w in re.findall(r"[a-zà-ú]{5,}", str(texto).lower())}
    if not palavras:
        return False
    junto = " ".join(fonte).lower()
    return sum(1 for w in palavras if w[:6] in junto) >= max(2, len(palavras) * 0.5)


def requisitos_de(c, t):
    fonte = []
    if t and t.get("escolaridade") and not re.search(r"\([^)]*$", t["escolaridade"]):
        for i, x in enumerate(map(simples, partes_de(t["escolaridade"]))):
            fonte.append("Escolaridade: " + x if i == 0 and not re.match(r"escolaridade", x, re.I) else x)
    if c:
        fonte += [simples(x) for x in partes_de(c.get("requisitos"))]
        if c.get("renda") and not any(re.search(r"renda|sal[áa]rio", x, re.I) for x in fonte):
            fonte.append(simples(c["renda"]))
        if c.get("exclusivo_para") and not ja_dito(c["exclusivo_para"], fonte):
            fonte.append(simples(c["exclusivo_para"]))

    def num_idade(x):
        m = re.search(r"(\d+)\s*anos\b", x, re.I)
        return int(m.group(1)) if m and not re.search(r"renda|escolaridade", x, re.I) else None

    idades = [n for n in map(num_idade, fonte) if n is not None]
    tem_escola = any(re.search(r"escolaridade|ensino (fundamental|m[ée]dio)|alfabetiz|superior", x, re.I) for x in fonte)
    gerados = []
    mn = (t or {}).get("idade_minima") or (c or {}).get("idade_minima")
    mx = (t or {}).get("idade_maxima") or (c or {}).get("idade_maxima")
    try:
        mn, mx = (int(mn) if mn else None), (int(mx) if mx else None)
    except ValueError:
        mn = mx = None
    # a fonte já fala da idade (ex.: «entre 16 (dezesseis) e 65 (sessenta e cinco) anos»): não se gera outra linha
    fala_idade = any(re.search(r"\bidade\b|\banos\b", x, re.I) and not re.search(r"renda|escolaridade", x, re.I) for x in fonte)
    if (mn or mx) and not fala_idade and not (mn and mn in idades) and not (not mn and mx and mx in idades):
        gerados.append(f"Ter de {mn} a {mx} anos" if mn and mx else f"Ter {mn} anos ou mais" if mn else f"Ter até {mx} anos")
    if c and not tem_escola and ESCOLARIDADE_TXT.get(c.get("escolaridade")):
        gerados.append(ESCOLARIDADE_TXT[c["escolaridade"]])
    if c and re.search(r"aperfei[cç]oamento", c.get("documentos") or "", re.I) and \
            not any(re.search(r"experi[êe]ncia", x, re.I) for x in fonte):
        gerados.append("Ter experiência na área (é um curso de aperfeiçoamento)")

    def chave(x):
        x = re.sub(r"^(requisito\s+(de\s+idade|espec[íi]fico)|escolaridade(\s+m[íi]nima|\s+a\s+partir\s+de)?|"
                   r"idade(\s+m[íi]nima)?)\s*:\s*", "", x.lower())
        x = re.sub(r"[^a-z0-9à-ú]+", " ", x).strip()
        # a mesma exigência com outras palavras («O aluno deverá ter concluído o Nível Fundamental» e «Ter concluído o
        # Ensino Fundamental», SENAI SP; auditoria do ChatGPT de 22/12/2026): mesma chave
        x = re.sub(r"^(o aluno|o candidato|a pessoa|voc[eê])( dever[aá])? ", "", x)
        return re.sub(r"\bn[ií]vel (fundamental|m[eé]dio)\b", r"ensino \1", x).strip()

    # edital com vários cursos («CUIDADOR DE IDOSO – Idade mínima: 18 anos», depois a escolaridade desse curso): as
    # linhas da fonte ficam todas, pela ordem, para cada requisito não se soltar do seu curso (auditoria, 8/12/2026)
    por_curso = sum(1 for x in fonte if re.match(r"^[A-ZÀ-Ú0-9 /]{4,}\s+[–-]\s", x)) >= 2
    vistos, saida = set(), []
    for x in gerados + fonte:
        k = chave_idade(x) or chave(x)
        if k and (k not in vistos or (por_curso and x in fonte)):
            vistos.add(k)
            saida.append(x)
    return saida


def requisitos_html(itens):
    if not itens:
        return ""
    return ('<div class="requisitos"><p class="requisitos-titulo">Requisitos</p><ul>'
            + "".join(f"<li>{e(x)}</li>" for x in itens) + "</ul></div>")


def mapa_html(endereco, uf):
    if not endereco:
        return ""
    q = endereco + (", " + uf[3:] if uf and uf.startswith("BR-") else "") + ", Brasil"
    return (' <a class="mapa" href="https://www.google.com/maps/search/?api=1&amp;query='
            f'{urllib.parse.quote(q)}" rel="noopener">Abrir no mapa</a>')


def levar_html(texto):
    t = re.sub(r"\.$", "", str(texto or "")).strip()
    itens = [re.sub(r"^\s*e\s+", "", x).strip() for x in re.split(r"\s*(?:;|\n)\s*", t)] if t else []
    itens = [x for x in itens if x]
    if not itens:
        return ""
    return ('<div class="levar"><p class="levar-titulo">O que levar</p><ul>'
            + "".join(f"<li>{e(x[:1].upper() + x[1:])}</li>" for x in itens) + "</ul></div>")


def destino_botao(d, em_turma, inscricao=""):
    d = d or {}
    conta = d.get("conta") or ""
    extra = " " + e(d["nota"]) if d.get("nota") else ""
    uma = "uma " + conta if re.match(r"conta\b", conta, re.I) else "uma conta em " + conta
    # 26/12/2026 (auditoria): se a nota da fonte já fala da conta («entre ou crie conta…»), não repetir a frase
    precisa = (f" Para se inscrever, é preciso entrar com {e(uma)}." if conta and d.get("tipo") != "acesso"
               and not re.search(r"\bconta\b|cadastr", d.get("nota") or "", re.I) else "")
    tipo = d.get("tipo")
    if tipo == "curso":
        return ("Ver esta turma e se inscrever" if em_turma else "Ver o curso e se inscrever"), (precisa + extra).strip()
    if tipo == "acesso":
        return (f"Entrar no {conta or 'site'} e se inscrever",
                f"O botão abre a página de acesso{(' do ' + e(conta)) if conta else ''}, não o curso."
                + ("" if d.get("nota") and not re.search(r"\bconta\b", d["nota"], re.I) else " Entre com a sua conta.")
                + (extra if d.get("nota") else " Se ainda não tem conta, é preciso criar uma nessa página. Depois de entrar, "
                   "clique outra vez no botão."))
    if tipo == "lista":
        procurar = f"procure “{e(d['procurar'])}”." if d.get("procurar") else "procure o nome do curso."
        if em_turma and inscricao == "presencial":
            nome = " do " + e(d["nome"]) if d.get("nome") else ""
            return (f"Conferir na página {('do ' + d['nome']) if d.get('nome') else 'oficial'}",
                    f"Esta turma não tem página própria: o botão abre a lista geral{nome}, só para conferir. Lá, {procurar}{extra}")
        return "Abrir a lista de cursos", f"O botão abre uma lista geral, não o curso. Na lista, {procurar}{precisa}{extra}"
    if tipo == "inicio":
        procurar = f"Procure “{e(d['procurar'])}”." if d.get("procurar") else "Procure o nome do curso."
        return "Abrir o site oficial", f"O botão abre a página inicial do site, não o curso. {procurar}{precisa}{extra}"
    if tipo == "pdf":
        return "Ver o edital (PDF)", "O botão abre o documento completo, em PDF." + extra
    if tipo == "pagina":
        return "Ver na página oficial", "O botão abre a página oficial com as informações deste processo seletivo." + extra
    if tipo == "formulario":
        return "Abrir o formulário de inscrição", "O botão abre o formulário de inscrição deste curso." + precisa + extra
    if tipo == "geral":
        return "Ver na página oficial", "A página oficial não mostra este curso diretamente: confirme com a entidade antes de ir."
    return ("Fazer a inscrição on-line" if inscricao == "online" else "Ver na página oficial" if em_turma
            else "Procurar este curso na página oficial"), ""


def fonte_html(c):
    """Link secundário para a fonte (notícia oficial ou edital) quando o botão leva a outra página (28/12/2026)."""
    u = str(c.get("fonte_url") or "")
    if not u.startswith("http"):
        return ""
    pdf = re.search(r"\.pdf($|[?#])|/documents/d/|/wp-content/uploads/|/files/", u, re.I)
    return (f'<p class="link-oficial fonte-oficial"><a href="{e(u)}" rel="noopener">'
            f'{"Ver o edital (PDF)" if pdf else "Ler a página oficial com as regras"}</a></p>')


def guia_html(nota, tag="p"):
    """A instrução do botão, sempre logo antes dele, com título próprio (pedido do responsável, 25/12/2026: colada no
    «Mais detalhes da turma» parecia ser o conteúdo dele)."""
    return (f'<{tag} class="guia-link"><span class="guia-titulo">Ao clicar no botão</span> {nota}</{tag}>' if nota else "")


def sem_ancora(u):
    return str(u or "").split("#")[0]


def turma_html(t, c, omitir=()):
    """omitir: blocos iguais em todas as turmas, mostrados uma vez antes da lista (cursos com muitas turmas)."""
    linhas = [] if "unidade" in omitir else [
        f"<strong>{e(t.get('unidade') or (t.get('local') or {}).get('nome') or '')}</strong>"
        + (f" ({e(t['cidade'])})" if t.get("cidade") else "")]
    dias = t.get("dias") or ""
    if re.match(r"^\s*\d{1,2}/\d{1,2}(/\d{2,4})?\s*(a|até|-)\s*\d{1,2}/\d{1,2}(/\d{2,4})?\s*$", dias, re.I) and t.get("inicio"):
        dias = ""
    periodo = ((data_curta(t["inicio"]) + (" a " + data_curta(t["fim"]) if t.get("fim") else "")) if t.get("inicio")
               else ("Até " + data_curta(t["fim"])) if t.get("fim") else "")  # fim sem início (auditoria, 8/12/2026)
    quando = " · ".join(x for x in [periodo, t.get("horario"), dias] if x)
    if quando:
        linhas.append(e(quando))
    if t.get("por_abrir") and t.get("abertura"):
        linhas.append(f'<span class="prazo">Inscrições de {e(data_bonita(t["abertura"]))}'
                      + (f" a {e(data_bonita(t['prazo']))}" if t.get("prazo") else "") + "</span>")
    elif t.get("prazo"):
        linhas.append(f'<span class="prazo">Inscrições até {e(data_bonita(t["prazo"]))}</span>')
    elif t.get("inscricao") == "pagina":
        linhas.append('<span class="prazo">Prazo de inscrição não indicado: confirme na página da turma</span>')
    else:
        linhas.append('<span class="prazo">Inscrições abertas. O prazo não está indicado: inscreva-se antes do início da turma</span>')
    det, tipos = [], []
    if t.get("info") and "info" not in omitir:
        det.append(e(t["info"]))
    if t.get("inscricao") == "online":
        linhas.append("Inscrição pela internet." if t.get("info") else "Aulas on-line ao vivo. Inscrição pela internet.")
    if t.get("inscricao") == "presencial" and "presencial" not in omitir:
        linhas.append("Inscrição presencial" + (f" em: {e(t['local_texto'])}{mapa_html(t['local_texto'], c.get('local'))}"
                                                if t.get("local_texto") else " na unidade"))
    if t.get("inscricao") != "pagina" and t.get("telefone"):
        det.append("Dúvidas: " + e(t["telefone"]))
        tipos.append("telefone")
    reqs = requisitos_de(c, t)
    if reqs and "requisitos" not in omitir:
        linhas.append(requisitos_html(reqs))
    if t.get("documentos") and "documentos" not in omitir:
        det.append(levar_html(t["documentos"]))
        tipos.insert(len(tipos) - 1 if "telefone" in tipos else len(tipos), "documentos")
    u = None if (t.get("inscricao") == "presencial" and t.get("local_texto")) else t.get("local")
    if u:
        morada = ", ".join(x for x in [u.get("morada"), u.get("bairro"), u.get("municipio")] if x)
        if morada:
            det.append(e(morada) + mapa_html(morada, c.get("local")))
            tipos.append("endereço")
        if u.get("telefone"):
            det.append("Telefone " + e(u["telefone"]))
            if "telefone" not in tipos:
                tipos.append("telefone")
    if det:
        ordem = [x for x in ["documentos", "endereço", "telefone"] if x in tipos]
        rot = (ordem[0] if len(ordem) == 1 else ", ".join(ordem[:-1]) + " e " + ordem[-1]) if ordem else ""
        linhas.append('<details class="turma-detalhes"><summary>Mais detalhes da turma'
                      + (f" <span>({e(rot)})</span>" if rot else "") + "</summary>" + "<br>".join(det) + "</details>")
    if str(t.get("link") or "").startswith("http"):
        rotulo, nota = destino_botao(t.get("destino"), True, t.get("inscricao"))
        if nota:
            linhas.append(guia_html(nota, "span"))
        linhas.append(f'<a class="botao acao" href="{e(t["link"])}" rel="noopener">{e(rotulo)}</a>')
    s = "<br>".join(linhas)
    s = re.sub(r'<br>(<details|<div class="requisitos")', r"\1", s)
    s = re.sub(r'(</details>|</ul></div>)<br>', r"\1", s)
    return f"<li>{s}</li>"


# Cursos com muitas turmas (auditoria do ChatGPT de 22/12/2026: Firjan SENAI com 434 e 294 turmas passava de 500 KB;
# decisão do responsável de 23/12/2026): os requisitos, o que levar e a nota do botão iguais em todas as turmas aparecem
# uma vez antes da lista, e as turmas ficam agrupadas por cidade, cada cidade numa caixa que se abre.
MUITAS_TURMAS = 40


def blocos_comuns(turmas, c):
    omitir, partes = [], []
    reqs = [tuple(requisitos_de(c, t)) for t in turmas]
    if reqs and reqs[0] and all(r == reqs[0] for r in reqs):
        omitir.append("requisitos")
        partes.append(requisitos_html(list(reqs[0])))
    docs = [t.get("documentos") or "" for t in turmas]
    if docs[0] and all(d == docs[0] for d in docs):
        omitir.append("documentos")
        partes.append(levar_html(docs[0]))
    # a instrução do botão não vem para cá: fica em cada turma, logo antes do botão (25/12/2026)
    if not partes:
        return (), ""
    return tuple(omitir), ('<div class="turmas-comum"><p class="onde-titulo">Para todas as turmas</p>' + "".join(partes) + "</div>")


def _comum_da_unidade(ts, c):
    """Linhas iguais em todas as turmas da mesma unidade (inscrição presencial, informação): uma vez por unidade."""
    omitir, partes = [], []
    t0 = ts[0]
    if t0.get("inscricao") == "presencial" and all(t.get("inscricao") == "presencial" and t.get("local_texto") == t0.get("local_texto") for t in ts):
        omitir.append("presencial")
        partes.append("Inscrição presencial" + (f" em: {e(t0['local_texto'])}{mapa_html(t0['local_texto'], c.get('local'))}"
                                                 if t0.get("local_texto") else " na unidade"))
    if t0.get("info") and all(t.get("info") == t0.get("info") for t in ts):
        omitir.append("info")
        partes.append(e(t0["info"]))
    html_ = ("<p class=\"turmas-unidade\">" + "<br>".join(partes) + "</p>") if partes else ""
    reqs = [tuple(requisitos_de(c, t)) for t in ts]
    if reqs[0] and all(r == reqs[0] for r in reqs):
        omitir.append("requisitos")
        html_ += requisitos_html(list(reqs[0]))
    return omitir, html_


def turmas_por_cidade(grupo, c, nome, omitir):
    cidades = {}
    for t in grupo:
        cidades.setdefault(t.get("cidade") or "Outras", []).append(t)
    caixas = []
    for cidade, ts in sorted(cidades.items(), key=lambda x: (-len(x[1]), x[0])):
        unidades = {}
        for t in ts:
            unidades.setdefault(t.get("unidade") or "", []).append(t)
        miolo = []
        for un, tu in unidades.items():
            om, cab = _comum_da_unidade(tu, c) if len(tu) > 1 else ([], "")
            miolo.append((f'<p class="turmas-unidade-nome"><strong>{e(un)}</strong></p>' if un else "")
                         + cab + "<ul>" + "".join(turma_html(t, c, tuple(omitir) + tuple(om) + (("unidade",) if un else ()))
                                                  for t in tu) + "</ul>")
        caixas.append(f'<details class="turmas-cidade"><summary>{e(cidade)} ({len(ts)} '
                      + ("turma" if len(ts) == 1 else "turmas") + ')</summary>' + "".join(miolo) + "</details>")
    return (f'<div class="onde turmas"><p class="onde-titulo">{nome} ({len(grupo)}, em {len(cidades)} '
            + ("cidade" if len(cidades) == 1 else "cidades") + ')</p>' + "".join(caixas) + "</div>")


def cartao(c, turmas, cidades, lugar):
    """turmas: as turmas abertas (ou por abrir) já filtradas; cidades: cidades do curso; lugar: texto do estado."""
    factos = []
    if c.get("modalidade") == "online":
        factos.append(("local", "On-line" if c.get("local") == "online" else f"On-line ({c.get('regiao') or c.get('local')})"))
    else:
        sitio = ", ".join(dict.fromkeys(x for x in [c.get("cidade"), c.get("regiao")] if x)) or lugar
        factos.append(("local", ("Presencial e on-line" if c.get("modalidade") == "misto" else "Presencial")
                       + (": " + sitio if sitio else "")))
    if c.get("certificado") == "gratuito":
        factos.append(("bom", "Certificado gratuito"))
    elif c.get("certificado") == "sim":  # a página confirma o certificado, sem dizer se tem custo (28/12/2026)
        factos.append(("bom", "Dá certificado"))
    if c.get("gratuidade_comprovada") is False:
        factos.append(("atencao", "Gratuidade por confirmar"))
    ja = [t for t in turmas if not t.get("por_abrir")]
    breve = [t for t in turmas if t.get("por_abrir")]
    if turmas and not ja:
        factos.append(("atencao", "Inscrições abrem em " + data_bonita(sorted(t.get("abertura") or "" for t in breve)[0])))
    elif turmas:
        factos.append(("bom", "1 turma com inscrições abertas" if len(ja) == 1 else f"{len(ja)} turmas com inscrições abertas"))
        if breve:
            factos.append(("", "e 1 a abrir em breve" if len(breve) == 1 else f"e {len(breve)} a abrir em breve"))
    else:
        if c.get("abertura") and (c.get("situacao") == "Por abrir" or janela.abre_depois(c, janela.hoje())):
            factos.append(("atencao", "Inscrições abrem em " + data_bonita(c["abertura"])
                           + (" e vão até " + data_bonita(c["inscricoes_ate"]) if c.get("inscricoes_ate") else "")))
        elif c.get("inscricoes_ate"):
            factos.append(("atencao", "Inscrições até " + data_bonita(c["inscricoes_ate"])))
        elif c.get("data_por_confirmar"):
            factos.append(("atencao", "Confirme a data na página oficial"))
        if c.get("situacao") == "Por confirmar":
            factos.append(("atencao", "Inscrições por confirmar"))
        if c.get("inicio"):
            factos.append(("", "Aulas começam em " + data_bonita(c["inicio"])))
    for et in c.get("etiquetas") or []:
        factos.append(("publico", et.get("texto")))
    for et in c.get("acessibilidade") or []:
        factos.append(("acessivel", et.get("texto")))
    if c.get("ajuda") and c.get("ajuda_rotulo"):
        factos.append(("bom", c["ajuda_rotulo"]))
    if c.get("duracao"):
        factos.append(("", c["duracao"]))
    factos_html = "".join(f'<li class="{cls}">{e(txt)}</li>' if cls else f"<li>{e(txt)}</li>" for cls, txt in factos if txt)
    condicoes = [f"Sobre as vagas, a fonte diz: “{e(re.sub(r'[.\s]+$', '', et.get('frase') or ''))}”"
                 for et in c.get("etiquetas") or [] if et.get("frase")]
    for f in dict.fromkeys(et.get("frase") for et in c.get("acessibilidade") or [] if et.get("frase")):
        condicoes.append(f"Sobre acessibilidade, a fonte diz: “{e(re.sub(r'[.\s]+$', '', f))}”")
    if c.get("ajuda") and c.get("ajuda_rotulo"):
        condicoes.append(f"Sobre a ajuda, a fonte diz: “{e(re.sub(r'[.;\s]+$', '', re.sub(r'\s*;;\s*', '; ', c['ajuda'])))}”")
    if c.get("gratuidade_comprovada") is False:
        condicoes.append(GRATUIDADE_AVISO)
    if c.get("indicado_para"):  # perfil do curso, não exigência (23/12/2026; base.separar_indicado)
        condicoes.append(f"Indicado para, segundo a instituição: “{e(re.sub(r'^(Perfil profissional\s+)?Este curso é (indicado )?para\s+', '', c['indicado_para']).rstrip('. '))}”")
    desc = ('<p class="descricao">' + ("" if c.get("descricao_origem") == "pagina" else '<span class="rotulo">Em resumo:</span> ')
            + e(c["descricao"]) + "</p>") if c.get("descricao") else ""
    vagas = ('<p class="vagas-aviso">Vagas por sorteio: inscrever-se não garante a vaga.</p>' if c.get("vagas") == "sorteio"
             else '<p class="vagas-aviso">Vagas por ordem de chegada no dia da matrícula: a inscrição não garante a vaga.</p>' if c.get("vagas") == "matricula"
             else '<p class="vagas-aviso">Vagas por ordem de inscrição: inscreva-se cedo.</p>' if c.get("vagas") == "ordem" else "")
    # aviso público escrito pelo responsável na coluna «Aviso no site» (ex.: data trocada no edital, regra T14; 8/12/2026)
    if c.get("aviso"):
        vagas += f'<p class="vagas-aviso">{e(c["aviso"])}</p>'
    geral = (f'<p class="turmas-geral">Inclui {c["turmas_abertas"]:,} {e(c.get("turmas_unidade") or "turmas")} com inscrições '
             f'abertas (contadas a {e(data_bonita(c.get("turmas_contadas_em")))}). Escolha a sua na página oficial.</p>'
             .replace(",", ".")) if c.get("turmas_abertas") else ""
    corpo = [f'<h1>{e(c.get("titulo"))}</h1>', f'<p class="entidade">{e(c.get("entidade"))}</p>' if c.get("entidade") else "",
             desc, vagas, geral, f'<ul class="factos">{factos_html}</ul>',
             f'<p class="condicao">{". ".join(condicoes)}</p>' if condicoes else ""]
    if not turmas:
        corpo.append(requisitos_html(requisitos_de(c, None)))
        corpo.append(levar_html(c.get("documentos")))
        if c.get("onde_inscrever"):
            itens = []
            for u in c["onde_inscrever"]:
                ls = [f"<strong>{e(u.get('nome'))}</strong>"]
                morada = ", ".join(x for x in [u.get("morada"), u.get("bairro"), u.get("municipio")] if x)
                if morada:
                    ls.append(e(morada) + mapa_html((f"{u.get('nome')}, " if re.search(r"\bs/n\b", morada, re.I) else "") + morada,
                                                    c.get("local")))
                if u.get("horario"):
                    ls.append("Atendimento: " + e(u["horario"]))
                cont = [x for x in [f"Telefone {e(u['telefone'])}" if u.get("telefone") else "",
                                    f"WhatsApp {e(u['whatsapp'])}" if u.get("whatsapp") else ""] if x]
                if cont:
                    ls.append(" · ".join(cont))
                if u.get("o_que_levar"):
                    ls.append("Leve: " + e(u["o_que_levar"]))
                itens.append("<li>" + "<br>".join(ls) + "</li>")
            corpo.append('<div class="onde"><p class="onde-titulo">' + e(c.get("onde_titulo") or "Onde se inscrever") + '</p><ul>' + "".join(itens) + "</ul></div>")
        passos = [p for p in c.get("como_me_inscrever") or [] if p]
        if passos:
            corpo.append('<details class="passos" open><summary>Como se inscrever</summary><ol>'
                         + "".join(f"<li>{e(p)}</li>" for p in passos) + "</ol></details>")
        rotulo, nota = destino_botao(c.get("destino"), False)
        if c.get("abertura") and (c.get("situacao") == "Por abrir" or janela.abre_depois(c, janela.hoje())):
            rotulo, nota = "Ver a página oficial", f"A inscrição ainda não abriu. Volte a partir de {e(data_bonita(c['abertura']))}."
        if str(c.get("url") or "").startswith("http"):
            corpo.append(guia_html(nota)
                         + f'<a class="botao acao" href="{e(c["url"])}" rel="noopener">{e(rotulo)}</a>')
            corpo.append(fonte_html(c))
    else:
        # 8/12/2026 (auditoria): turmas só por abrir não são «com inscrições abertas»
        abertas_ja = [t for t in turmas if not t.get("por_abrir")]
        por_abrir = [t for t in turmas if t.get("por_abrir")]
        omitir, comum = blocos_comuns(turmas, c) if len(turmas) > MUITAS_TURMAS else ((), "")
        corpo.append(comum)
        for grupo, nome in ((abertas_ja, "Turmas com inscrições abertas"), (por_abrir, "Turmas com inscrições a abrir")):
            if not grupo:
                continue
            if len(turmas) > MUITAS_TURMAS:
                corpo.append(turmas_por_cidade(grupo, c, nome, omitir))
            else:
                corpo.append(f'<div class="onde turmas"><p class="onde-titulo">{nome}</p><ul>'
                             + "".join(turma_html(t, c) for t in grupo) + "</ul></div>")
        if not any(sem_ancora(t.get("link")) == sem_ancora(c.get("url")) for t in turmas) and str(c.get("url") or "").startswith("http"):
            tipo = (c.get("destino") or {}).get("tipo")
            corpo.append(f'<p class="link-oficial"><a href="{e(c["url"])}" rel="noopener">'
                         + ("Ver todos os cursos na página oficial" if tipo == "lista" else "Ver o edital (PDF)" if tipo == "pdf"
                            else "Ver outras turmas na página oficial") + "</a></p>")
    v = c.get("verificado_em") or ""
    corpo.append('<p class="verificado">' + (f'Verificado em <time datetime="{v[:10]}">{v[8:10]}/{v[5:7]}/{v[:4]}</time>. ' if v else "")
                 + "Confirme sempre na página oficial antes de ir.</p>")
    return '<article class="curso curso-pagina">' + "".join(x for x in corpo if x) + "</article>\n"
