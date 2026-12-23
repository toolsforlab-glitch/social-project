"""Feeds RSS para parceiros (pedido do responsável, 19/12/2026).

Prefeituras, CRAS, ONGs e escolas que divulgam cursos podem pôr a lista no próprio site (o bloco «RSS» do WordPress,
por exemplo), num leitor de notícias ou numa ferramenta de automação, e recebem sozinhos os cursos novos.

Um feed para cada combinação de lugar e tema:
- lugar: todo o Brasil (presenciais e on-line), só on-line (para todo o Brasil) ou um estado (presenciais e as
  ofertas on-line do próprio estado, como na página do estado);
- tema: todos ou um dos 12 temas das páginas de tema.
Ficheiros em docs/feeds/<lugar>[_<tema>].xml: «brasil», «online», «sp», «brasil_digital», «sp_tecnologia»…

Medição: cada link de curso leva «?de=rss_<lugar>[_<tema>]»; o app.js mede a chegada no evento chegada_partilhada,
com essa origem (dimensão «Origem da partilha»). Não há como saber quem assina um feed: o leitor busca o ficheiro
direto no servidor, sem passar pelo Google Analytics, e o GitHub Pages não mostra esses acessos.

O conteúdo só muda quando os cursos mudam (sem a hora da construção), para não criar alterações vazias no git.
"""
import datetime
import html
import os
import re

import paginas_lugar as pl

MAX_ITENS = 40
# o ícone clássico de feed (laranja, ponto e dois arcos), desenhado aqui; decorativo, o texto ao lado diz o que é
ICONE_RSS = ('<svg class="icone-rss" viewBox="0 0 16 16" width="22" height="22" aria-hidden="true" focusable="false">'
             '<rect width="16" height="16" rx="3" fill="#E8730C"/><circle cx="4.3" cy="11.7" r="1.6" fill="#fff"/>'
             '<path d="M2.7 6.9a6.4 6.4 0 0 1 6.4 6.4h2.1A8.5 8.5 0 0 0 2.7 4.8z" fill="#fff"/>'
             '<path d="M2.7 2.7a10.6 10.6 0 0 1 10.6 10.6h2A12.6 12.6 0 0 0 2.7.7z" fill="#fff"/></svg>')
PASTA = "feeds"
_DIAS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_MESES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def data_rss(iso):
    """«2026-12-11» → «Fri, 11 Dec 2026 08:00:00 -0300» (a hora é fixa: só se guarda o dia em que o curso entrou)."""
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except ValueError:
        return ""
    return f"{_DIAS[d.weekday()]}, {d.day:02d} {_MESES[d.month - 1]} {d.year} 08:00:00 -0300"


def resumo(c, hoje):
    """Uma linha com quem oferece, onde, o prazo e o certificado, e o começo da descrição."""
    partes = [c.get("entidade") or ""]
    if c.get("modalidade") == "online":
        partes.append("On-line" if pl.online_nacional(c) else "On-line, oferta do estado (confirme se aceitam alunos de fora)")
    else:
        cid = pl.cidades_do_curso(c, hoje)
        if cid:
            partes.append(("Presencial e on-line em " if c.get("modalidade") == "misto" else "Presencial em ")
                          + ", ".join(cid[:6]) + (" e outras cidades" if len(cid) > 6 else ""))
        elif c.get("regiao"):
            partes.append("Presencial: " + c["regiao"])
    if c.get("duracao"):
        partes.append(str(c["duracao"]))
    p = pl.prazo_do_curso(c, hoje)
    partes.append(f"Inscrições até {pl.data_br(p)}" if p else "Inscrições abertas")
    if c.get("certificado") == "gratuito":
        partes.append("Certificado gratuito")
    if c.get("exclusivo_para"):
        partes.append(str(c["exclusivo_para"]))
    texto = ". ".join(x.strip().rstrip(".") for x in partes if x and x.strip()) + "."
    desc = re.sub(r"\s+", " ", c.get("descricao") or "").strip()
    if len(desc) > 200:
        desc = desc[:200].rsplit(" ", 1)[0] + "…"
    return texto + (" " + desc if desc else "")


def link_do_curso(c, url_site, origem):
    pagina = pl.FICHEIRO_CURSO.get(c.get("id"))
    marca = "de=" + origem
    if pagina:
        return f"{url_site}{pagina}?{marca}"
    ancora = "curso-" + re.sub(r"[^\w-]", "", str(c.get("id") or ""))
    return f"{url_site}cursos.html?{marca}#{ancora}"


def xml_feed(chave, titulo, descricao, cursos, url_site, nome, hoje):
    e = lambda t: html.escape(str(t), quote=False)
    origem = "rss_" + chave
    itens = sorted(cursos, key=lambda c: (str(c.get("primeiro_visto") or ""), str(c.get("titulo") or "")), reverse=True)[:MAX_ITENS]
    endereco = f"{url_site}{PASTA}/{chave}.xml"
    datas = [str(c.get("primeiro_visto") or "")[:10] for c in itens if c.get("primeiro_visto")]
    linhas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
              "<channel>",
              f"<title>{e(titulo)} | {e(nome)}</title>",
              f"<link>{e(url_site)}feeds.html</link>",
              f'<atom:link href="{e(endereco)}" rel="self" type="application/rss+xml"/>',
              f"<description>{e(descricao)}</description>",
              "<language>pt-BR</language>",
              "<ttl>720</ttl>"]
    if datas:
        linhas.append(f"<lastBuildDate>{data_rss(max(datas))}</lastBuildDate>")
    for c in itens:
        linhas += ["<item>",
                   f"<title>{e(c.get('titulo') or '')}</title>",
                   f"<link>{e(link_do_curso(c, url_site, origem))}</link>",
                   f'<guid isPermaLink="false">{e(c.get("id") or "")}</guid>',
                   f"<description>{e(resumo(c, hoje))}</description>"]
        if data_rss(c.get("primeiro_visto")):
            linhas.append(f"<pubDate>{data_rss(c.get('primeiro_visto'))}</pubDate>")
        linhas.append("</item>")
    linhas += ["</channel>", "</rss>", ""]
    return "\n".join(linhas)


def gerar(cursos, cfg, docs):
    """Grava docs/feeds/*.xml e devolve {chave: (título, número de cursos)} para a página feeds.html."""
    hoje = pl.janela.hoje()
    url_site = (cfg.get("url_site") or "").rstrip("/") + "/"
    nome = cfg["nome"]
    estados = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "") for l in cfg["cursos"]["locais"]
               if str(l.get("id", "")).startswith("BR-")}
    abertos = [c for c in cursos if not pl.janela.so_por_abrir(c, hoje)]
    lugares = [("brasil", "Todo o Brasil", "em todo o Brasil, presenciais e on-line", lambda c: True),
               ("online", "On-line", "on-line, para fazer de qualquer lugar do Brasil", pl.online_nacional)]
    for uf in sorted(estados, key=lambda u: estados[u]):
        lugares.append((uf[3:].lower(), estados[uf], pl.em(estados[uf]),
                        lambda c, uf=uf: not pl.online_nacional(c) and c.get("local") == uf))
    temas = [(None, None)] + [(t, pl.TEMAS_TITULO[t]) for t in pl.TEMAS]
    pasta = os.path.join(docs, PASTA)
    os.makedirs(pasta, exist_ok=True)
    for f in os.listdir(pasta):
        if f.endswith(".xml"):
            os.remove(os.path.join(pasta, f))
    feitos = {}
    for chave_l, rotulo, onde, filtro in lugares:
        do_lugar = [c for c in abertos if filtro(c)]
        for tid, ttitulo in temas:
            lista = do_lugar if tid is None else [c for c in do_lugar if tid in (c.get("necessidades") or [])]
            chave = chave_l if tid is None else f"{chave_l}_{tid}"
            titulo = (f"Cursos gratuitos {onde}" if tid is None else f"{ttitulo} {onde}").replace("  ", " ")
            if chave_l not in ("brasil", "online"):
                titulo = (f"Cursos gratuitos presenciais {onde}" if tid is None else f"{ttitulo} {onde} (presenciais)")
            descricao = ("Cursos e oficinas gratuitos com inscrições abertas, conferidos em fontes oficiais e de confiança. "
                         f"Mostra os {MAX_ITENS} mais recentes; a lista é atualizada todo dia. Antes de se inscrever, "
                         "confira as datas e os requisitos na página da instituição.")
            with open(os.path.join(pasta, chave + ".xml"), "w", encoding="utf-8") as fh:
                fh.write(xml_feed(chave, titulo, descricao, lista, url_site, nome, hoje))
            feitos[chave] = (titulo, len(lista))
    return feitos


def bloco_pagina(feitos, cfg):
    """O formulário de escolha (lugar e tema) e a lista de todos os endereços, para quem não corre JavaScript."""
    url_site = (cfg.get("url_site") or "").rstrip("/") + "/"
    e = html.escape
    estados = sorted(((l["id"][3:].lower(), re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or ""))
                      for l in cfg["cursos"]["locais"] if str(l.get("id", "")).startswith("BR-")), key=lambda x: x[1])
    temas = [(n["id"], n.get("rotulo", "")) for n in cfg["cursos"]["necessidades"] if n.get("id") in pl.TEMAS]
    op_lugar = ('<option value="brasil">Todo o Brasil (presenciais e on-line)</option>'
                '<option value="online">Só cursos on-line</option>'
                + "".join(f'<option value="{s}">{e(n)} (presenciais)</option>' for s, n in estados))
    op_tema = '<option value="">Todos os temas</option>' + "".join(f'<option value="{t}">{e(r)}</option>' for t, r in temas)
    primeiro = url_site + PASTA + "/brasil.xml"
    form = (f'<form id="feed-escolha" class="filtros filtros-kit" onsubmit="return false" data-base="{e(url_site + PASTA)}/">\n'
            f'  <div class="campo"><label for="feed-lugar">Onde</label><select id="feed-lugar">{op_lugar}</select></div>\n'
            f'  <div class="campo"><label for="feed-tema">Tema</label><select id="feed-tema">{op_tema}</select></div>\n'
            "</form>\n"
            '<div class="feed-resultado">\n'
            '  <label for="feed-endereco">Endereço do feed</label>\n'
            f'  <input type="text" id="feed-endereco" readonly value="{e(primeiro)}">\n'
            f'  <p class="discreto" id="feed-conta" aria-live="polite">{e(contagem(feitos.get("brasil")))}</p>\n'
            '  <p class="kit-acoes"><button type="button" class="botao" id="feed-copiar">Copiar o endereço</button> '
            f'<a class="botao secundario" id="feed-abrir" href="{e(primeiro)}" target="_blank" rel="noopener">Ver o feed</a></p>\n'
            '  <p class="discreto" id="feed-copiado" aria-live="polite"></p>\n'
            "</div>\n")
    contas = ",".join(f'"{k}":{v[1]}' for k, v in sorted(feitos.items()))
    form += f'<script type="application/json" id="feed-contas">{{{contas}}}</script>\n'
    def li(chave, rot):
        return f'<li><a href="{PASTA}/{chave}.xml">{e(rot)}</a></li>'
    lista = ('<section class="feeds-todos" aria-labelledby="lista-feeds">\n'
             f'<h2 id="lista-feeds" class="titulo-feed">{ICONE_RSS}Lista de feeds</h2>\n'
             "<h3>Por lugar, todos os temas</h3><ul>"
             + li("brasil", "Todo o Brasil") + li("online", "Só on-line")
             + "".join(li(s, n) for s, n in estados) + "</ul>\n"
             "<h3>Por tema, todo o Brasil</h3><ul>"
             + "".join(li(f"brasil_{t}", r) for t, r in temas) + "</ul>\n"
             "<p>Para um tema num estado, use a escolha «Onde» e «Tema» acima, que monta o endereço certo "
             "(por exemplo, <code>" + e(url_site + PASTA) + "/sp_tecnologia.xml</code>).</p></section>\n")
    return form + lista


def contagem(par):
    if not par:
        return ""
    n = par[1]
    if n == 0:
        return "Neste momento não há cursos abertos com essa escolha. O feed continua válido e mostra os cursos quando abrirem."
    if n == 1:
        return "1 curso aberto hoje com essa escolha."
    return f"{n} cursos abertos hoje com essa escolha" + (f"; o feed mostra os {MAX_ITENS} mais recentes." if n > MAX_ITENS else ".")
