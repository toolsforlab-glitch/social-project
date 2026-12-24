"""Páginas de área profissional (regra M37; decisões do responsável de 24/12/2026). Em PRÉVIA: as páginas são gravadas
com «noindex», fora do sitemap e sem links a partir do resto do site, até o responsável aprovar os casos.

- Uma página por assunto e estado (todas, para os três casos: completo, mediano e escasso) e uma por assunto e cidade
  com 3 cursos presenciais ou mais na área. Um curso conta no assunto principal e no «Assunto também».
- Ordem: título; eixo do MEC; aviso de que a ordem é sugestão do site; presenciais em degraus (agrupados por cidade
  nas páginas de estado, 5 por cidade e o resto em «Ver mais»); até 3 on-line da área; outras cidades do estado da
  mais perto à mais longe (até 150 km à vista, ou as 3 mais perto se nenhuma estiver a 150 km, o resto em «Ver
  cidades mais longe»); «Para se destacar na área», marcado com uma estrela e ligado à escada quando vem logo depois
  dela; links finais.
"""
import html
import os
import re

import json

import janela
import paginas_lugar as pl

PREFIXO = "area-"
MIN_CIDADE = 3
RAIO_VISTA = 150
MAX_ONLINE = 3
POR_CIDADE = 5
DEGRAUS = [("Para começar ou aperfeiçoar", "1", "Cursos de menos de 160 horas"),
           ("Qualificação profissional", "2", "160 horas ou mais"),
           ("Curso técnico", "3", "Nível médio, com nome do catálogo do MEC"),
           ("Duração não informada", "", "A página da instituição não informa a carga horária")]
# o que ajuda quem trabalha em qualquer área (bloco «Para se destacar»)
LATERAIS = ["Vendas, atendimento e comércio", "Empreendedorismo e pequenos negócios", "Finanças, contabilidade e crédito",
            "Informática básica e escritório digital", "Design, fotografia e comunicação"]
FORA = "Não é formação profissional"


def assuntos_do(c, areas):
    a = areas.get(c.get("id")) or {}
    return [x for x in (a.get("assunto"), a.get("tambem")) if x and x not in ("—", FORA)]


def e(t):
    return html.escape(str(t or ""))


def ul(itens):
    return '<ul class="lista lista-estatica">\n' + "\n".join(itens) + "\n</ul>\n"


def item(c, hoje, onde):
    cid = pl.cidades_do_curso(c, hoje) or pl.cidades_futuras(c)
    return pl.item_html(c, hoje, onde, cid)


def item_longe(km, cidade_curso, base_cidade, c, hoje, uf, por_terra=True):
    pagina = pl.FICHEIRO_CURSO.get(c.get("id"))
    p = pl.prazo_do_curso(c, hoje)
    factos = [x for x in [str(c.get("duracao") or ""), f"Inscrições até {pl.data_br(p)}" if p else "Inscrições abertas"] if x]
    nome = f'<a href="{pagina}">{e(c.get("titulo"))}</a>' if pagina else e(c.get("titulo"))
    return (f'<li class="curso"><h3>{nome}</h3>\n<p class="meta"><strong>Em {e(cidade_curso)}, a {round(km)} km de '
            f'{e(base_cidade)}</strong></p>\n<p class="meta">{e(c.get("entidade"))} · {e(" · ".join(factos))}</p></li>')


def bloco_degraus(lista, hoje, onde, agrupar_cidade=False):
    """Degraus só com cursos de inscrições abertas; os que só têm turmas por abrir vão para «abrem em breve» (regra
    da auditoria automática: nenhum curso por abrir na lista de abertos)."""
    futuros = [c for c in lista if janela.so_por_abrir(c, hoje)]
    lista = [c for c in lista if not janela.so_por_abrir(c, hoje)]
    partes = []
    por_degrau = {}
    for c in lista:
        por_degrau.setdefault(c["_degrau"], []).append(c)
    for nome, num, sub in DEGRAUS:
        v = por_degrau.get(nome, [])
        # cada etapa numa seção; as três ligadas por uma linha vertical, como uma escada (pedido do responsável,
        # 24/12/2026: a borda do último curso colava no título da etapa seguinte e parecia uma régua solta)
        rotulo = (f'<span class="degrau-num">{num}</span> ' if num else "") + e(nome)
        if not v:
            if num:
                partes.append(f'<section class="degrau etapa-vazia"><h3>{rotulo}</h3>\n<p class="meta">{e(sub)}. '
                              f'Nenhum curso nesta etapa agora.</p></section>\n')
            continue
        v = sorted(v, key=lambda c: (pl.prazo_do_curso(c, hoje) or "9999", (c.get("titulo") or "").lower()))
        classe = "degrau" if num else "degrau sem-num"
        partes.append(f'<section class="{classe}"><h3>{rotulo} ({len(v)})</h3>\n<p class="meta">{e(sub)}.</p>\n')
        if not agrupar_cidade or len(v) <= 10:
            partes.append(ul(item(c, hoje, onde) for c in v) + "</section>\n")
            continue
        grupos = {}
        for c in v:
            cid = (pl.cidades_do_curso(c, hoje) or pl.cidades_futuras(c) or ["outras cidades"])[0]
            grupos.setdefault(cid, []).append(c)
        for cid, g in sorted(grupos.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            partes.append(f"<h4>{e(cid)} ({len(g)})</h4>\n" + ul(item(c, hoje, onde) for c in g[:POR_CIDADE]))
            if len(g) > POR_CIDADE:
                partes.append(f"<details><summary>Ver mais {len(g) - POR_CIDADE} cursos em {e(cid)}</summary>\n"
                              + ul(item(c, hoje, onde) for c in g[POR_CIDADE:]) + "</details>\n")
        partes.append("</section>\n")
    return "".join(partes) + pl.secao_em_breve(futuros, onde)


def melhores_online(lista, n=MAX_ONLINE):
    """Até n on-line, com certificado gratuito primeiro, sem repetir o mesmo título."""
    vistos, out = set(), []
    for c in sorted(lista, key=lambda c: (c.get("certificado") != "gratuito", (c.get("titulo") or "").lower())):
        k = re.sub(r"\W+", " ", (c.get("titulo") or "").lower()).strip()[:30]
        if k in vistos:
            continue
        vistos.add(k)
        out.append(c)
        if len(out) >= n:
            break
    return out


REGISTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "paginas_areas.json")


def ler_registo():
    try:
        with open(REGISTO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"cidades": {}}


def gerar(cursos, areas, cfg, montar, docs):
    """cursos: os de cursos.json; areas: id → {assunto, tambem, eixo, degrau}. Devolve os ficheiros gravados."""
    hoje = janela.hoje()
    for f in os.listdir(docs):
        if f.startswith(PREFIXO) and f.endswith(".html"):
            os.remove(os.path.join(docs, f))
    estados = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "") for l in cfg["cursos"]["locais"]
               if str(l.get("id", "")).startswith("BR-")}
    import classificar_areas as ca
    eixo_de = {a: v[0] for a, v in ca.ASSUNTOS.items()}
    ativos = [c for c in cursos if c.get("id") in areas]
    for c in ativos:
        c["_degrau"] = (areas[c["id"]].get("degrau") or "Duração não informada")
    presenciais = [c for c in ativos if not pl.online_nacional(c) and c.get("local") in estados]
    online = [c for c in ativos if pl.online_nacional(c)]
    por_area_uf, por_area_cid = {}, {}
    for c in presenciais:
        for a in assuntos_do(c, areas):
            por_area_uf.setdefault((a, c["local"]), []).append(c)
            for cid in set(pl.cidades_do_curso(c, hoje) or pl.cidades_futuras(c)):
                por_area_cid.setdefault((a, c["local"], cid), []).append(c)
    online_area = {}
    for c in online:
        for a in assuntos_do(c, areas):
            online_area.setdefault(a, []).append(c)
    # página de área de cidade não sai do ar (pedido do responsável, 24/12/2026): a cidade que um dia teve 3 cursos
    # na área fica no registo; quando tiver menos, a página diz isso e leva aos cursos on-line e às cidades perto
    registo = ler_registo()
    for (a, uf, cidade), lista in por_area_cid.items():
        if len(lista) >= MIN_CIDADE and a in ca.ASSUNTOS:
            registo["cidades"].setdefault(f"{a}|{uf}|{cidade}", hoje)
    gravados = []
    aviso = ('<p class="aviso-area">Os cursos estão em ordem, do mais curto ao mais longo. Essa ordem é uma sugestão do '
             'Estudar de Graça, não da instituição. Antes de se inscrever, confira os requisitos na página oficial.</p>\n')

    def destacar(a, uf, cidade, ja):
        lat_pres = [c for c in presenciais if c.get("local") == uf and id(c) not in ja and not janela.so_por_abrir(c, hoje)
                    and set(assuntos_do(c, areas)) & set(LATERAIS) and a not in assuntos_do(c, areas)
                    and (not cidade or cidade in (pl.cidades_do_curso(c, hoje) or pl.cidades_futuras(c)))]
        lat_on = [c for c in online if set(assuntos_do(c, areas)) & set(LATERAIS) and a not in assuntos_do(c, areas)
                  and c.get("certificado") == "gratuito" and not janela.so_por_abrir(c, hoje)]
        if not lat_pres and not lat_on:
            return ""
        onde_txt = f" em {e(cidade)}" if cidade else f" {e(pl.em(estados[uf]))}"
        # o bloco entra na escada com uma estrela no lugar do número (pedido do responsável, 24/12/2026: um «4» diria
        # que vem depois do curso técnico e um «+» parecia botão de abrir); logo depois da última etapa, a linha da
        # escada chega até a estrela, tracejada (estilo.css)
        out = ('<section class="degrau destacar">\n<h2><span class="degrau-num degrau-estrela" aria-hidden="true"></span> '
               f"Para se destacar na área</h2>\n<p>Cursos de outras áreas que ajudam quem trabalha com "
               f"{e(a.lower())}: atender bem, vender, divulgar e cuidar do dinheiro do próprio negócio.</p>\n")
        if lat_pres:
            out += f"<h3>Presenciais{onde_txt}</h3>\n" + ul(item(c, hoje, uf) for c in melhores_online(lat_pres, 4))
        if lat_on:
            out += "<h3>On-line, de qualquer lugar</h3>\n" + ul(item(c, hoje, "online") for c in melhores_online(lat_on, 3))
        return out + "</section>\n"

    def bloco_online(a):
        v = melhores_online([c for c in online_area.get(a, []) if not janela.so_por_abrir(c, hoje)])
        if not v:
            return ""
        return ("<h2 id=\"online\">Também dá para fazer de casa, on-line</h2>\n<p class=\"meta\">Precisa de internet. Confira na página "
                "do curso se funciona no celular.</p>\n" + ul(item(c, hoje, "online") for c in v))

    def gravar(ficheiro, titulo, descricao, conteudo):
        pagina = montar(conteudo, html.escape(titulo), descricao, ficheiro)
        pagina = pagina.replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1)  # prévia (M37)
        with open(os.path.join(docs, ficheiro), "w", encoding="utf-8") as fh:
            fh.write(pagina)
        gravados.append(ficheiro)

    nome_site = cfg["nome"]
    for a in sorted(ca.ASSUNTOS):
        eixo = eixo_de[a]
        for uf, nome_uf in estados.items():
            lista = por_area_uf.get((a, uf), [])
            titulo = f"Cursos gratuitos de {a.lower()} {pl.em(nome_uf)}"
            cab = (f"<h1>{e(titulo)}</h1>\n<p>{e(a)} faz parte do eixo {e(eixo)}, na organização dos cursos "
                   f"profissionais do MEC.</p>\n")
            if len(lista) >= MIN_CIDADE:
                corpo = (aviso + f"<h2>Na sua área, {e(pl.em(nome_uf))}</h2>\n"
                         + bloco_degraus(lista, hoje, uf, agrupar_cidade=True))
            elif lista:
                corpo = (f'<p class="aviso-area">{pl.em(nome_uf)[:1].upper() + pl.em(nome_uf)[1:]} há só {len(lista)} curso'
                         f'{"s" if len(lista) > 1 else ""} presencia{"is" if len(lista) > 1 else "l"} de {e(a.lower())} com inscrições '
                         f'abertas agora. Para completar, mostramos cursos on-line e de áreas que ajudam.</p>\n'
                         + f"<h2>Na sua área, {e(pl.em(nome_uf))}</h2>\n" + bloco_degraus(lista, hoje, uf))
            else:
                corpo = (f'<p class="aviso-area">Não achamos curso presencial de {e(a.lower())} com inscrições abertas '
                         f'{e(pl.em(nome_uf))} agora. Veja abaixo o que dá para fazer enquanto isso.</p>\n')
            corpo += bloco_online(a) + destacar(a, uf, "", {id(c) for c in lista})
            if not lista:
                corpo += ('<h2>Quer saber quando abrir?</h2>\n<p>Salve a busca na <a href="cursos.html">página de '
                          'cursos</a> ou siga o canal do Estudar de Graça no WhatsApp: os cursos novos saem lá toda semana.</p>\n')
            corpo += (f'<p class="nota-pagina"><a href="{pl.PREFIXO}{pl.slug(nome_uf)}.html">Todos os cursos gratuitos '
                      f'{e(pl.em(nome_uf))}</a></p>\n')
            gravar(f"{PREFIXO}{pl.slug(a)}-{pl.slug(nome_uf)}.html", f"{titulo} | {nome_site}",
                   f"{titulo}: presenciais por etapa, on-line e cursos que ajudam a se destacar, com o link oficial.",
                   cab + corpo)
        # cidades com 3 cursos ou mais na área
        cidades_a = sorted({tuple(k.split("|", 2)[1:]) for k in registo["cidades"] if k.split("|", 1)[0] == a})
        for uf, cidade in cidades_a:
            if uf not in estados:
                continue
            lista = por_area_cid.get((a, uf, cidade), [])
            sigla = uf[3:]
            titulo = f"Cursos gratuitos de {a.lower()} em {cidade} ({sigla})"
            cab = (f"<h1>{e(titulo)}</h1>\n<p>{e(a)} faz parte do eixo {e(eixo)}, na organização dos cursos "
                   f"profissionais do MEC.</p>\n")
            area_uf = f"{PREFIXO}{pl.slug(a)}-{pl.slug(estados[uf])}.html"
            if len(lista) >= MIN_CIDADE:
                corpo = aviso + f"<h2>Na sua área, em {e(cidade)}</h2>\n" + bloco_degraus(lista, hoje, uf)
            else:
                abertos = [c for c in lista if not janela.so_por_abrir(c, hoje)]
                agora = (f"há só {len(abertos)} curso{'s' if len(abertos) > 1 else ''} presencia"
                         f"{'is' if len(abertos) > 1 else 'l'} de {e(a.lower())} com inscrições abertas em {e(cidade)}"
                         if abertos else f"não há curso presencial de {e(a.lower())} com inscrições abertas em {e(cidade)}")
                corpo = (f'<p class="aviso-area">Neste momento {agora}. As inscrições abrem várias vezes por ano e esta '
                         f'página é atualizada todos os dias. Enquanto isso, veja os <a href="#online">cursos on-line</a>, '
                         f'os <a href="#perto">cursos em cidades perto</a> ou <a href="{area_uf}">{e(a.lower())} em todo o '
                         f'estado</a>.</p>\n')
                if lista:
                    corpo += f"<h2>Na sua área, em {e(cidade)}</h2>\n" + bloco_degraus(lista, hoje, uf)
            corpo += bloco_online(a)
            centro = pl.coordenadas(uf, cidade)
            if centro:
                outras = []
                ids = {id(c) for c in lista}
                for (a2, u2, cid2), l2 in por_area_cid.items():
                    if a2 != a or u2 != uf or cid2 == cidade:
                        continue
                    pos = pl.coordenadas(uf, cid2)
                    if not pos:
                        continue
                    km = pl.distancia_km(centro, pos)
                    for c in l2:
                        if id(c) not in ids and not janela.so_por_abrir(c, hoje):
                            outras.append((km, cid2, c))
                            ids.add(id(c))
                outras.sort(key=lambda x: (x[0], x[1]))
                if outras:
                    vista = [x for x in outras if x[0] <= RAIO_VISTA] or outras[:3]
                    resto = outras[len(vista):]
                    corpo += (f"<h2 id=\"perto\">Em outras cidades {e(pl.de(estados[uf]))}, da mais perto à mais longe</h2>\n"
                              f'<p class="meta">Distâncias em linha reta a partir de {e(cidade)}: o caminho de verdade, '
                              f'por estrada ou de barco, costuma ser maior.</p>\n'
                              + ul(item_longe(km, c2, cidade, c, hoje, uf) for km, c2, c in vista[:12]))
                    resto = vista[12:] + resto
                    if resto:
                        corpo += (f"<details><summary>Ver cidades mais longe ({len(resto)} cursos)</summary>\n"
                                  + ul(item_longe(km, c2, cidade, c, hoje, uf) for km, c2, c in resto[:40]) + "</details>\n")
            corpo += destacar(a, uf, cidade, {id(c) for c in lista})
            pag_cidade = f"{pl.PREFIXO}{pl.slug(cidade)}-{sigla.lower()}.html"
            corpo += (f'<p class="nota-pagina"><a href="{area_uf}">{e(a)} '
                      f'em todo o estado</a>' + (f' · <a href="{pag_cidade}">Todos os cursos gratuitos em {e(cidade)}</a>'
                                                 if os.path.exists(os.path.join(docs, pag_cidade)) else "") + '</p>\n')
            # o aviso só leva a blocos que existem nesta página
            if 'id="perto"' not in corpo:
                corpo = re.sub(r', os <a href="#perto">cursos em cidades perto</a>', "", corpo)
            if 'id="online"' not in corpo:
                corpo = re.sub(r'veja os <a href="#online">cursos on-line</a>(, | ou )', "veja ", corpo)
            gravar(f"{PREFIXO}{pl.slug(a)}-{pl.slug(cidade)}-{sigla.lower()}.html", f"{titulo} | {nome_site}",
                   f"{titulo}: presenciais por etapa, on-line, outras cidades perto e cursos que ajudam a se destacar.",
                   cab + corpo)
    for c in ativos:
        c.pop("_degrau", None)
    inserir_nas_cidades(docs, por_area_cid, estados, hoje, ca)
    with open(REGISTO, "w", encoding="utf-8") as f:
        json.dump(registo, f, ensure_ascii=False, indent=1, sort_keys=True)
    return gravados


MOSTRAR_AREAS = 6
MARCA_CIDADE = '<h2 class="so-leitor">Cursos com inscrições abertas</h2>'


def inserir_nas_cidades(docs, por_area_cid, estados, hoje, ca):
    """Bloco «Por área profissional» no topo de cada página de cidade (pedido do responsável, 24/12/2026: primeiro
    caminho do site até as páginas de área). Lista as áreas com curso presencial de inscrições abertas na cidade, da
    que tem mais cursos para a que tem menos; cada uma leva à página de área da cidade ou, se ela não existir, à do
    estado. A página de cidade é refeita a cada construção, por isso o bloco entra de novo sempre."""
    por_cidade = {}
    for (a, uf, cidade), lista in por_area_cid.items():
        if a not in ca.ASSUNTOS or uf not in estados:
            continue
        n = sum(1 for c in lista if not janela.so_por_abrir(c, hoje))
        if n:
            por_cidade.setdefault((uf, cidade), []).append((a, n))
    feitas = 0
    for (uf, cidade), areas_cid in por_cidade.items():
        sigla = uf[3:].lower()
        caminho = os.path.join(docs, f"{pl.PREFIXO}{pl.slug(cidade)}-{sigla}.html")
        if not os.path.exists(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        texto = re.sub(r'<section class="por-area">.*?</section>\n', "", texto, flags=re.S)
        if MARCA_CIDADE not in texto:
            continue
        areas_cid.sort(key=lambda x: (-x[1], x[0]))
        def li(a, n):
            pag = f"{PREFIXO}{pl.slug(a)}-{pl.slug(cidade)}-{sigla}.html"
            if not os.path.exists(os.path.join(docs, pag)):
                pag = f"{PREFIXO}{pl.slug(a)}-{pl.slug(estados[uf])}.html"
            return f'<li><a href="{pag}">{e(a)}</a> <span>{n} curso{"s" if n > 1 else ""}</span></li>\n'
        vis = "".join(li(a, n) for a, n in areas_cid[:MOSTRAR_AREAS])
        resto = areas_cid[MOSTRAR_AREAS:]
        bloco = (f'<section class="por-area"><h2>Cursos por área profissional em {e(cidade)}</h2>\n'
                 '<p class="meta">Em cada área, do curso curto ao técnico, com cursos on-line para completar.</p>\n'
                 f'<ul class="areas-lista">\n{vis}</ul>\n')
        if resto:
            bloco += (f'<details><summary>Ver mais {len(resto)} área{"s" if len(resto) > 1 else ""}</summary>\n'
                      f'<ul class="areas-lista">\n{"".join(li(a, n) for a, n in resto)}</ul></details>\n')
        bloco += "</section>\n"
        texto = texto.replace(MARCA_CIDADE, bloco + MARCA_CIDADE, 1)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
        feitas += 1
    print(f"Bloco de áreas nas páginas de cidade: {feitas}.")
