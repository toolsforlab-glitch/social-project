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
import json
import os
import re
import unicodedata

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
    if c.get("so_futuro") or (c.get("situacao") == "Por abrir" and c.get("abertura")):
        ab = c.get("abertura") or next((t.get("abertura") for t in c.get("turmas") or [] if t.get("abertura")), "")
        return f"Inscrições abrem em {data_br(ab)}" if ab else "Inscrições ainda não abriram"
    if prazos:
        return f"Inscrições abertas até {data_br(min(prazos))}"
    return "Inscrições abertas"


def certificado_texto(c):
    return {"gratuito": "Certificado gratuito", "sem certificado": "Sem certificado"}.get(c.get("certificado"), "Não informado")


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
                      f"«{e(c.get('titulo'))}» na tabela de vagas, perto do fim.</p>")
    elif nota:
        partes.append(f"<p>{e(nota)}</p>")
    elif procurar and destino.get("tipo") == "lista":
        partes.append(f"<p>O link abre uma lista geral: nela, procure «{e(procurar)}».</p>")
    url = c.get("url") or ""
    if pdf.startswith("http"):
        partes.append(f'<p><a class="botao" href="{e(pdf)}" rel="noopener">Abrir o edital oficial (PDF)</a>'
                      + (f' <a href="{e(url)}" rel="noopener">Página dos editais</a>' if url.startswith("http") else "") + "</p>")
    elif url.startswith("http"):
        partes.append(f'<p><a class="botao" href="{e(url)}" rel="noopener">Ir para a página oficial</a></p>')
    return "<h2>Como se inscrever</h2>" + "".join(partes) if partes else ""


VAGAS = {"ordem": "Por ordem de inscrição: inscreva-se cedo", "sorteio": "Por sorteio entre os inscritos"}


def onde_texto(c, cidades):
    if c.get("modalidade") == "online":
        return "On-line, de qualquer lugar"
    lugar = ", ".join(cidades[:8]) + (" e outras cidades" if len(cidades) > 8 else "") if cidades else ""
    return f"Presencial: {lugar} ({c.get('regiao')})" if lugar else f"Presencial: {c.get('regiao') or ''}"


def pagina_aberta(c, hoje, cidades, nav, parecidos):
    req = [x for x in [c.get("requisitos"),
                       f"Idade mínima: {c['idade_minima']} anos" if c.get("idade_minima") else "",
                       f"Escolaridade: {c['escolaridade']}" if c.get("escolaridade") else "",
                       c.get("renda") if c.get("renda") and not re.search(r"renda|sal[áa]rio", c.get("requisitos") or "", re.I)
                       else ""] if x]
    factos = "".join([
        linha("Situação", e(situacao_texto(c, hoje))),
        linha("Onde", e(onde_texto(c, cidades))),
        linha("Duração", e(c.get("duracao"))),
        linha("Início", e(data_br(c.get("inicio")))),
        linha("Certificado", e(certificado_texto(c))),
        linha("Para quem", e(c.get("exclusivo_para"))),
        linha("Requisitos", "<br>".join(e(x) for x in req)),
        linha("Documentos", e(c.get("documentos"))),
        linha("Ajuda de custo ou transporte", e(c.get("ajuda"))),
        linha("Vagas", e(VAGAS.get(c.get("vagas"), c.get("vagas")))),
    ])
    aviso = f'<p class="aviso">{e(AVISO_GRATUIDADE)}</p>' if c.get("gratuidade_comprovada") is False else ""
    desc = f"<p>{e(c.get('descricao'))}</p>" if c.get("descricao") else ""
    return (f"<h1>{e(c.get('titulo'))}</h1>\n<p class=\"meta\">{e(c.get('entidade'))}"
            + ("" if c.get("gratuidade_comprovada") is False else " · Gratuito") + "</p>\n"
            + aviso + desc + f"<dl class=\"factos-curso\">{factos}</dl>\n" + turmas_html(c, hoje) + como_inscrever_html(c, hoje)
            + f'<p class="nota-pagina">Verificado em {e(data_br(c.get("verificado_em")))}. Confirme sempre na página oficial '
              "antes de ir.</p>\n" + nav + parecidos)


def pagina_encerrada(info, nav, parecidos):
    return (f"<h1>{e(info.get('titulo'))}</h1>\n<p class=\"meta\">{e(info.get('entidade'))}</p>\n"
            f"<p class=\"aviso\"><strong>As inscrições deste curso estão encerradas.</strong> Ele esteve aberto no site até "
            f"{e(data_br(info.get('ultimo')))}. Cursos como este costumam abrir novas turmas: volte em breve, ou veja abaixo "
            "cursos parecidos com inscrições abertas.</p>\n" + nav + parecidos)


def gerar(cursos, cfg, montar, docs, cidades_de, ficheiro_estado, ficheiro_cidade, ficheiros_tema, guardar_registo=True):
    """Grava as páginas dos cursos. Devolve ({ficheiro: data da última mudança}, {id do curso: ficheiro})."""
    hoje = datetime.date.today().isoformat()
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
        temas = set(info.get("temas") or [])
        cand = [(c, f) for f, (c, _) in abertos.items() if f != proprio and temas & set(c.get("necessidades") or [])]
        mesmo_lugar = [x for x in cand if x[0].get("local") == info.get("local")]
        escolha = (mesmo_lugar + [x for x in cand if x not in mesmo_lugar])[:6]
        if not escolha:
            return ""
        return ("<h2>Cursos parecidos com inscrições abertas</h2><ul>" + "".join(
            f'<li><a href="{f}">{e(c.get("titulo"))}</a> – {e(c.get("entidade"))}'
            f'{" (on-line)" if c.get("modalidade") == "online" else ""}</li>' for c, f in escolha) + "</ul>")

    estados = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "") for l in cfg["cursos"]["locais"]
               if str(l.get("id", "")).startswith("BR-")}
    datas = {}
    for f, info in registo.items():
        from paginas_lugar import em  # «no Ceará», «na Bahia»
        info = dict(info, em_estado=em(estados[info["local"]]) if info.get("local") in estados else "")
        if f in abertos:
            c, cid = abertos[f]
            corpo = pagina_aberta(c, hoje, cid, nav(info) + paginas_guias.nota_curso(c), parecidos(info, f))
            onde = "on-line" if c.get("modalidade") == "online" else (", ".join(cid[:3]) or c.get("regiao") or "")
            titulo = f"{c['titulo']} – curso gratuito" + (f" em {onde}" if onde and onde != "on-line" else " on-line") + \
                f" | {cfg['nome']}"
            desc = (f"{c['titulo']}, de {c.get('entidade', '')}: curso gratuito"
                    + (" on-line" if c.get("modalidade") == "online" else f" presencial em {onde}")
                    + f". {situacao_texto(c, hoje)}. Requisitos, como se inscrever e o link oficial.")
        else:
            corpo = pagina_encerrada(info, nav(info), parecidos(info, f))
            titulo = f"{info.get('titulo', '')} – inscrições encerradas | {cfg['nome']}"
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
        with open(os.path.join(docs, f), "w", encoding="utf-8") as fh:
            fh.write(montar(corpo, e(titulo), desc, f))
        datas[f] = (info.get("ultimo") or hoje)[:10]
    return datas, mapa
