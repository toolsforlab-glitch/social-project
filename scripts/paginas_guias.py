"""Páginas fixas dos guias (30/11/2026, regra M21 do REGRAS.md).

Dois tipos de guia, cada um com a sua página escrita no HTML (os buscadores e os assistentes de IA leem-na sem
correr JavaScript):
- os guias «Antes de começar» da planilha (CPF, conta gov.br, CadÚnico, Jovem Aprendiz), que já saíam só com
  Estado = Publicado e eram mostrados pelo app.js em antes.html;
- os guias sobre os programas de cursos gratuitos (PSG do Senac, gratuidade do SENAI, EJA, cursos FIC dos institutos
  federais, Senar, cursos on-line com certificado), escritos em conteudo/guias_programas.json com as fontes.

As páginas dos cursos e as de tema ligam para o guia que explica o programa daquele curso.
"""
import html
import json
import os
import re

import seo

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO_PROGRAMAS = os.path.join(AQUI, "..", "conteudo", "guias_programas.json")
INDICE = "guias.html"


def e(t):
    return html.escape(str(t or ""), quote=True)


def data_br(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


def ficheiro(gid):
    return f"guia-{gid}.html"


def guias_programas():
    try:
        with open(FICHEIRO_PROGRAMAS, encoding="utf-8") as f:
            return [g for g in json.load(f)["guias"] if (g.get("estado") or "").strip() == "Publicado"]
    except (OSError, ValueError, KeyError):
        return []


# que guia explica o programa de cada curso (pela entidade escrita na planilha)
REGRAS_CURSO = [
    (re.compile(r"Programa Senac de Gratuidade", re.I), "programa-senac-de-gratuidade"),
    (re.compile(r"Gratuidade Regimental", re.I), "gratuidade-regimental-senai"),
    (re.compile(r"\bSenar\b", re.I), "senar-cursos-gratuitos-campo"),
    (re.compile(r"Instituto Federal|Rede Federal|\bIF[A-Z]{1,5}\b|\bIfap\b|\bIFMS\b", re.I), "cursos-fic-institutos-federais"),
]


def guias_do_curso(c):
    """[(ficheiro, título)] dos guias que ajudam a entender um curso."""
    ids = {g["id"]: g for g in guias_programas()}
    achados = []
    texto = c.get("entidade") or ""
    for rx, gid in REGRAS_CURSO:
        if rx.search(texto) and gid in ids:
            achados.append(gid)
    if "escola" in (c.get("necessidades") or []) and "eja-como-voltar-a-estudar" in ids:
        achados.append("eja-como-voltar-a-estudar")
    if c.get("modalidade") == "online" and "cursos-online-gratuitos-com-certificado" in ids:
        achados.append("cursos-online-gratuitos-com-certificado")
    vistos = []
    for gid in achados:
        if gid not in vistos:
            vistos.append(gid)
    return [(ficheiro(g), ids[g]["titulo"]) for g in vistos]


def nota_guias(lista):
    if not lista:
        return ""
    return ('<p class="nota-pagina">Para entender como funciona: '
            + " · ".join(f'<a href="{f}">{e(t)}</a>' for f, t in lista) + '.</p>\n')


def nota_curso(c):
    return nota_guias(guias_do_curso(c))


def nota_tema(tid):
    return nota_guias([(ficheiro(g["id"]), g["titulo"]) for g in guias_programas() if tid in (g.get("temas") or [])])


AVISO = ('<p class="nota-pagina">As regras podem mudar. Antes de se inscrever, confira sempre o edital ou a página '
         'oficial do curso. Encontrou um erro? <a href="sobre.html#sugestoes">Avise-nos</a>.</p>')


# links dentro do texto dos guias (19/12/2026, guia «Ajuda para estudar»): [texto](pagina.html) ou [texto](https://…);
# o resto do texto continua escapado
_LINK = re.compile(r"\[([^\]\n]+)\]\(((?:https://|[a-z0-9-]+\.html)[^)\s\"<>]*)\)")


def com_links(t):
    return _LINK.sub(lambda m: f'<a href="{m.group(2)}"'
                     + (' rel="noopener"' if m.group(2).startswith("https://") else "") + f">{m.group(1)}</a>", e(t))


def pagina_programa(g, temas, outros):
    partes = [f"<h1>{e(g['titulo'])}</h1>", f"<p>{e(g.get('resumo'))}</p>"]
    for s in g.get("secoes", []):
        partes.append(f"<h2>{e(s['titulo'])}</h2>")
        for p in s.get("texto", []):
            partes.append(f"<p>{com_links(p)}</p>")
        # «tabela» (19/12/2026, pedido do responsável: valores do Pé-de-Meia em tabela); no celular cada linha vira um
        # bloco, com o nome da coluna antes de cada valor (data-l)
        if s.get("tabela"):
            cab = s["tabela"]["cabecalho"]
            partes.append('<table class="tabela-guia"><thead><tr>' + "".join(f'<th scope="col">{e(c)}</th>' for c in cab)
                          + "</tr></thead><tbody>" + "".join(
                              "<tr>" + "".join(f'<td data-l="{e(cab[i])}">{com_links(v)}</td>' for i, v in enumerate(linha))
                              + "</tr>" for linha in s["tabela"]["linhas"]) + "</tbody></table>")
        if s.get("itens"):
            partes.append("<ul>" + "".join(f"<li>{com_links(i)}</li>" for i in s["itens"]) + "</ul>")
        for p in s.get("texto_depois", []):  # parágrafos depois da tabela ou da lista
            partes.append(f'<p class="discreto">{com_links(p)}</p>' if p.startswith("Fonte") else f"<p>{com_links(p)}</p>")
        # «blocos» (19/12/2026, pedido do responsável): itens longos, um por estado, cada um com o seu título, separados
        for b in s.get("blocos", []):
            partes.append(f'<h3 class="bloco-guia">{e(b["titulo"])}</h3><p>{com_links(b["texto"])}</p>')
        if s.get("botao"):  # um botão para uma busca do site (ex.: cursos com ajuda de custo)
            b = s["botao"]
            if re.fullmatch(r"[a-z0-9-]+\.html(?:\?[a-z_]+=[a-z0-9_,-]+(?:&[a-z_]+=[a-z0-9_,-]+)*)?", b.get("url", "")):
                partes.append(f'<p><a class="botao secundario" href="{e(b["url"])}">{e(b["texto"])}</a></p>')
    ligs = [f'<a href="{temas[t][0]}">{e(temas[t][1])}</a>' for t in g.get("temas", []) if t in temas]
    if ligs:
        partes.append("<h2>Cursos com inscrições abertas</h2><p>" + " · ".join(ligs)
                      + ' · <a href="cursos.html">todos os cursos, com filtros</a>.</p>')
    partes.append("<h2>Fontes oficiais</h2><ul>" + "".join(
        f'<li><a href="{e(f["url"])}" rel="noopener">{e(f["nome"])}</a></li>' for f in g.get("fontes", [])) + "</ul>")
    partes.append(f'<p class="discreto">Conferido em {data_br(g.get("verificado_em"))} nas fontes acima.</p>')
    partes.append(AVISO)
    partes.append(outros)
    return "\n".join(partes)


def pagina_planilha(g, outros):
    partes = [f"<h1>{e(g['titulo'])}</h1>"]
    if g.get("para_que"):
        partes.append(f"<p>{e(g['para_que'])}</p>")
    if g.get("passos"):
        partes.append("<h2>Passo a passo</h2><ol>" + "".join(f"<li>{e(p)}</li>" for p in g["passos"]) + "</ol>")
    for rotulo, chave in (("Onde fazer", "onde"), ("Quanto custa", "custo"), ("Quanto tempo leva", "tempo")):
        if g.get(chave):
            partes.append(f"<h2>{rotulo}</h2><p>{e(g[chave])}</p>")
    if g.get("fonte"):
        partes.append(f'<h2>Fonte oficial</h2><p><a href="{e(g["fonte"])}" rel="noopener">{e(g["fonte"])}</a></p>')
    if g.get("verificado_em"):
        partes.append(f'<p class="discreto">Conferido em {data_br(g["verificado_em"])} na fonte acima.</p>')
    partes.append(AVISO)
    partes.append(outros)
    return "\n".join(partes)


def gerar(montar, docs, guias_planilha, temas, nome_site, url_site=""):
    """Grava uma página por guia e o índice guias.html. Devolve a lista de ficheiros gravados."""
    for f in os.listdir(docs):
        if f.startswith("guia-") and f.endswith(".html"):
            os.remove(os.path.join(docs, f))
    programas = guias_programas()
    todos = ([(ficheiro(g["id"]), g["titulo"]) for g in programas]
             + [(ficheiro(g["id"]), g["titulo"]) for g in guias_planilha])

    def outros(proprio):
        ligs = [f'<li><a href="{f}">{e(t)}</a></li>' for f, t in todos if f != proprio]
        return ("<h2>Outros guias</h2><ul>" + "".join(ligs) + "</ul>") if ligs else ""

    gravados = []

    def gravar(f, titulo, descricao, conteudo, guia=None):
        # dados estruturados (regra M22): Article nos guias e migalhas
        nome_pag = guia["titulo"] if guia else "Guias"
        passos = [(nome_site, "index.html")] + ([("Guias", INDICE)] if guia else []) + [(nome_pag, None)]
        conteudo += "\n" + seo.bloco(seo.migalhas(url_site, passos))
        if guia:
            conteudo += seo.bloco(seo.artigo(guia, url_site, f, nome_site))
        with open(os.path.join(docs, f), "w", encoding="utf-8") as fh:
            # o guia «Ajuda para estudar» tem link próprio no menu (pedido do responsável, 19/12/2026)
            fh.write(montar(conteudo, e(titulo), descricao, f,
                            pagina="ajuda" if guia and guia.get("id") == "ajuda-para-estudar" else "antes"))
        gravados.append(f)

    for g in programas:
        f = ficheiro(g["id"])
        gravar(f, f"{g['titulo']} | {nome_site}", g.get("resumo", ""), pagina_programa(g, temas, outros(f)), g)
    for g in guias_planilha:
        f = ficheiro(g["id"])
        gravar(f, f"{g['titulo']}: passo a passo | {nome_site}", (g.get("para_que") or g["titulo"])[:300],
               pagina_planilha(g, outros(f)), g)

    conteudo = ["<h1>Guias: como funcionam os cursos gratuitos e o que preparar</h1>",
                "<p>Explicações curtas, em linguagem simples, conferidas nas páginas oficiais.</p>"]
    if programas:
        conteudo.append("<h2>Como funcionam os programas de cursos gratuitos</h2><ul>" + "".join(
            f'<li><a href="{ficheiro(g["id"])}">{e(g["titulo"])}</a>: {e(g.get("resumo"))}</li>' for g in programas)
            + "</ul>")
    if guias_planilha:
        conteudo.append("<h2>Documentos e cadastros que os cursos pedem</h2><ul>" + "".join(
            f'<li><a href="{ficheiro(g["id"])}">{e(g["titulo"])}</a></li>' for g in guias_planilha) + "</ul>")
    conteudo.append('<p class="nota-pagina">Para ver os cursos com inscrições abertas, use a '
                    '<a href="cursos.html">página de cursos</a> ou veja os '
                    '<a href="cursos-por-lugar.html">cursos por tema, estado e cidade</a>.</p>')
    gravar(INDICE, f"Guias sobre cursos gratuitos: Senac, SENAI, EJA, institutos federais e mais | {nome_site}",
           "Como funcionam o Programa Senac de Gratuidade, a gratuidade do SENAI, a EJA, os cursos FIC dos institutos "
           "federais, o Senar e os cursos on-line com certificado; e como tirar CPF, conta gov.br e CadÚnico.",
           "\n".join(conteudo))
    return gravados


def destaque_antes():
    """Topo de antes.html (19/12/2026, pedido do responsável: o guia «Ajuda para estudar» estava escondido na linha de
    links do fim da página): o guia de auxílios em destaque e, a seguir, os outros guias em páginas próprias."""
    programas = guias_programas()
    if not programas:
        return ""
    ajuda = [g for g in programas if g["id"] == "ajuda-para-estudar"]
    outros = [g for g in programas if g["id"] != "ajuda-para-estudar"]
    partes = []
    if ajuda:
        partes.append(f'<p class="destaque-ajuda"><strong><a href="{ficheiro("ajuda-para-estudar")}">Ajuda para estudar</a></strong>: '
                      "auxílios, isenções e bolsas para quem tem baixa renda, como o Pé-de-Meia, o ProUni, o Enem sem "
                      "pagar a taxa e programas dos estados.</p>")
    if outros:
        partes.append('<p class="discreto">Outros guias: ' + " · ".join(
            f'<a href="{ficheiro(g["id"])}">{e(g["titulo"].split(":")[0])}</a>' for g in outros)
            + f' · <a href="{INDICE}">todos os guias</a>.</p>')
    return "\n".join(partes)


def lista_estatica_antes(guias_planilha):
    """Links escritos no HTML de antes.html, para quem não corre JavaScript."""
    programas = guias_programas()
    if not programas and not guias_planilha:
        return ""
    return ('<p>Guias em páginas próprias: '
            + " · ".join(f'<a href="{ficheiro(g["id"])}">{e(g["titulo"])}</a>' for g in guias_planilha + programas)
            + f'. <a href="{INDICE}">Todos os guias</a>.</p>')
