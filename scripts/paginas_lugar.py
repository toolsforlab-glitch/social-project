"""Páginas fixas por lugar, para buscadores e assistentes de IA (pedido do responsável, 29/11/2026).

A lista de cursos do site é desenhada no navegador pelo app.js, a partir de dados/cursos.json. O Google executa
JavaScript, mas os robôs dos assistentes de IA (ChatGPT, Claude, Perplexity) não: para eles a página de cursos parece
vazia. Estas páginas escrevem a lista no próprio HTML:

- uma página por estado com cursos presenciais abertos (cursos-gratuitos-<estado>.html);
- uma página por cidade com 3 ou mais cursos presenciais abertos (cursos-gratuitos-<cidade>-<uf>.html);
- uma página dos cursos on-line (cursos-gratuitos-online.html);
- um índice (cursos-por-lugar.html) e o sitemap.xml.

Só há página onde há cursos de verdade, e cada página mostra os cursos daquele lugar: páginas iguais com só o nome
da cidade trocado são o que o Google chama «doorway abuse». Uma cidade que fica com menos de 3 cursos perde a página
na construção seguinte (os ficheiros antigos são apagados antes de gravar os novos).
"""
import datetime
import html
import os
import re
import unicodedata

MIN_CURSOS_CIDADE = 3
PREFIXO = "cursos-gratuitos-"
TODO_ESTADO = re.compile(r"^(todo o estado|todos os munic|em todo o|capital e interior|escolas .* capital)", re.I)
NOMES_COM_E = ["Pontes e Lacerda"]  # o mesmo que app.js: municípios com « e » no nome não se partem


_DO = {"Acre", "Amapá", "Amazonas", "Ceará", "Distrito Federal", "Espírito Santo", "Maranhão", "Mato Grosso",
       "Mato Grosso do Sul", "Pará", "Paraná", "Piauí", "Rio de Janeiro", "Rio Grande do Norte", "Rio Grande do Sul",
       "Tocantins"}
_DA = {"Bahia", "Paraíba"}


def em(estado):
    """«no Ceará», «na Bahia», «em São Paulo»."""
    return ("no " if estado in _DO else "na " if estado in _DA else "em ") + estado


def de(estado):
    """«do Ceará», «da Bahia», «de São Paulo»."""
    return ("do " if estado in _DO else "da " if estado in _DA else "de ") + estado


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def data_br(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


def turmas_atuais(c, hoje):
    """As turmas que o site mostra hoje (a mesma ideia de turmasAtuais em app.js, sem as que ainda vão abrir)."""
    out = []
    for t in c.get("turmas") or []:
        if t.get("por_abrir"):
            continue
        if t.get("prazo") and t["prazo"] < hoje:
            continue
        if not t.get("prazo") and t.get("inicio") and t["inicio"] <= hoje:
            continue
        out.append(t)
    return out


def separar_cidades(lista):
    out = []
    for s in lista:
        s = str(s or "").strip()
        if not s or TODO_ESTADO.match(s):
            continue
        t = re.sub(r"\([^)]*\)", " ", s)
        for i, n in enumerate(NOMES_COM_E):
            t = t.replace(n, f"§{i}§")
        for x in re.split(r"\s*[,;/]\s*|\s+e\s+(?=[A-ZÁÂÃÉÊÍÓÔÕÚÇ])", t):
            x = re.sub(r"§(\d+)§", lambda m: NOMES_COM_E[int(m.group(1))], x)
            x = re.sub(r"\s+", " ", x)
            x = re.sub(r"^e\s+", "", x)
            x = re.sub(r"\s+e\s+outr[oa]s\b.*$", "", x, flags=re.I)
            x = x.strip().rstrip(". ").strip()
            if x and re.match(r"[A-ZÁÂÃÉÊÍÓÔÕÚÇ]", x) and not TODO_ESTADO.match(x) and x not in out:
                out.append(x)
    return out


def cidades_do_curso(c, hoje):
    if c.get("turmas"):
        brutas = [t.get("cidade") for t in turmas_atuais(c, hoje)]
    else:
        brutas = [c.get("cidade")] + [u.get("municipio") for u in c.get("onde_inscrever") or []]
    return separar_cidades(brutas)


def prazo_do_curso(c, hoje):
    prazos = [t["prazo"] for t in turmas_atuais(c, hoje) if t.get("prazo")]
    if c.get("inscricoes_ate") and not c.get("data_por_confirmar"):
        prazos.append(c["inscricoes_ate"][:10])
    prazos = [p for p in prazos if p >= hoje]
    return min(prazos) if prazos else ""


def item_html(c, hoje, onde, cidades):
    e = html.escape
    factos = []
    if c.get("modalidade") == "online":
        factos.append("On-line")
    elif cidades:
        factos.append("Presencial em " + ", ".join(cidades[:6]) + (" e outras cidades" if len(cidades) > 6 else ""))
    else:
        factos.append("Presencial: " + (c.get("regiao") or ""))
    if c.get("duracao"):
        factos.append(str(c["duracao"]))
    p = prazo_do_curso(c, hoje)
    factos.append(f"Inscrições até {data_br(p)}" if p else "Inscrições abertas")
    cert = c.get("certificado")
    if cert == "gratuito":
        factos.append("Certificado gratuito")
    elif cert == "sem certificado":
        factos.append("Sem certificado")
    if c.get("exclusivo_para"):
        factos.append(str(c["exclusivo_para"]))
    desc = re.sub(r"\s+", " ", c.get("descricao") or "").strip()
    if len(desc) > 220:
        desc = desc[:220].rsplit(" ", 1)[0] + "…"
    ancora = "curso-" + re.sub(r"[^\w-]", "", str(c.get("id") or ""))
    detalhe = f"cursos.html?onde={e(onde)}#{ancora}" if onde else f"cursos.html#{ancora}"
    return (f'<li class="curso"><h3>{e(c.get("titulo") or "")}</h3>\n'
            f'<p class="meta">{e(c.get("entidade") or "")}</p>\n'
            f'<p class="meta">{e(" · ".join(factos))}</p>\n'
            + (f"<p>{e(desc)}</p>\n" if desc else "")
            + f'<p><a href="{detalhe}">Ver os detalhes e como se inscrever</a></p></li>')


def lista_html(cursos, hoje, onde, chave_cidades):
    cursos = sorted(cursos, key=lambda c: (prazo_do_curso(c, hoje) or "9999", (c.get("titulo") or "").lower()))
    return '<ul class="lista lista-estatica">\n' + "\n".join(
        item_html(c, hoje, onde, chave_cidades.get(id(c), [])) for c in cursos) + "\n</ul>"


def instituicoes(cursos, n=4):
    vistas = []
    for c in cursos:
        ent = re.sub(r"\s*\(.*$", "", c.get("entidade") or "").strip()
        if ent and ent not in vistas:
            vistas.append(ent)
    return len(vistas), vistas[:n]


def frase_instituicoes(cursos):
    total, primeiras = instituicoes(cursos)
    if not primeiras:
        return ""
    if total == 1:
        return f" Todos são de {html.escape(primeiras[0])}."
    return (f" São de {total} instituições, entre elas " + html.escape(", ".join(primeiras[:-1])) +
            f" e {html.escape(primeiras[-1])}.") if total > 1 else ""


def plural(n, um, varios):
    return f"{n:,}".replace(",", ".") + " " + (um if n == 1 else varios)


def gerar(cursos, cfg, montar, docs):
    """Grava as páginas por lugar em docs/ e devolve a lista de ficheiros gravados (para o sitemap).
    montar(conteudo, titulo, descricao, ficheiro) devolve a página completa no modelo do site."""
    hoje = datetime.date.today().isoformat()
    hoje_br = data_br(hoje)
    nome_site = cfg["nome"]
    for f in os.listdir(docs):
        if f.startswith(PREFIXO) and f.endswith(".html"):
            os.remove(os.path.join(docs, f))
    estados = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "") for l in cfg["cursos"]["locais"]
               if str(l.get("id", "")).startswith("BR-")}
    cursos = [c for c in cursos if not c.get("so_futuro")]
    online = [c for c in cursos if c.get("modalidade") == "online"]
    por_estado, por_cidade, chave_cidades = {}, {}, {}
    for c in cursos:
        if c.get("modalidade") == "online" or c.get("local") not in estados:
            continue
        por_estado.setdefault(c["local"], []).append(c)
        cid = cidades_do_curso(c, hoje)
        chave_cidades[id(c)] = cid
        for x in cid:
            por_cidade.setdefault((c["local"], x), []).append(c)
    gravados = []

    def gravar(ficheiro, titulo, descricao, conteudo):
        with open(os.path.join(docs, ficheiro), "w", encoding="utf-8") as fh:
            fh.write(montar(conteudo, html.escape(titulo), descricao, ficheiro))
        gravados.append(ficheiro)

    rodape = ('<p class="nota-pagina">Lista atualizada todo dia a partir de fontes oficiais e de confiança. Antes de se '
              'inscrever, confira as datas e os requisitos na página da instituição. Para filtrar por tema, horário ou '
              'duração, use a <a href="cursos.html">página de cursos</a>. Outros lugares: '
              '<a href="cursos-por-lugar.html">cursos por estado e cidade</a>.</p>')

    cidades_ok = {k: v for k, v in por_cidade.items() if len(v) >= MIN_CURSOS_CIDADE}
    ficheiro_estado = {uf: f"{PREFIXO}{slug(estados[uf])}.html" for uf in por_estado}
    ficheiro_cidade = {k: f"{PREFIXO}{slug(k[1])}-{k[0][3:].lower()}.html" for k in cidades_ok}

    for uf, lista in sorted(por_estado.items(), key=lambda x: estados[x[0]]):
        nome_uf = estados[uf]
        cid = sorted(((k[1], len(v)) for k, v in cidades_ok.items() if k[0] == uf), key=lambda x: (-x[1], x[0]))
        ligacoes = (" Cidades com mais cursos: " + ", ".join(
            f'<a href="{ficheiro_cidade[(uf, n)]}">{html.escape(n)}</a> ({q})' for n, q in cid[:40]) + "." if cid else "")
        conteudo = (f"<h1>Cursos e oficinas gratuitos {html.escape(em(nome_uf))}</h1>\n"
                    f"<p>Hoje há {plural(len(lista), 'curso presencial gratuito', 'cursos presenciais gratuitos')} com "
                    f"inscrições abertas {html.escape(em(nome_uf))} (atualizado em {hoje_br}).{frase_instituicoes(lista)}{ligacoes} "
                    f'Há também <a href="{PREFIXO}online.html">{plural(len(online), "curso on-line", "cursos on-line")}</a>, '
                    "que podem ser feitos de qualquer lugar.</p>\n" + lista_html(lista, hoje, uf, chave_cidades) + "\n" + rodape)
        gravar(ficheiro_estado[uf], f"Cursos gratuitos {em(nome_uf)}: {len(lista)} com inscrições abertas | {nome_site}",
               f"{len(lista)} cursos e oficinas presenciais gratuitos com inscrições abertas {em(nome_uf)}, "
               f"com datas, requisitos e o link oficial para se inscrever.", conteudo)

    for (uf, cidade), lista in sorted(cidades_ok.items(), key=lambda x: (estados[x[0][0]], x[0][1])):
        sigla = uf[3:]
        e_cid = html.escape(cidade)
        conteudo = (f"<h1>Cursos e oficinas gratuitos em {e_cid} ({sigla})</h1>\n"
                    f"<p>Hoje há {plural(len(lista), 'curso presencial gratuito', 'cursos presenciais gratuitos')} com "
                    f"inscrições abertas em {e_cid} (atualizado em {hoje_br}).{frase_instituicoes(lista)} "
                    f'Veja também os cursos de <a href="{ficheiro_estado[uf]}">todo o estado {html.escape(de(estados[uf]))}</a> '
                    f'e os <a href="{PREFIXO}online.html">cursos on-line</a>.</p>\n'
                    + lista_html(lista, hoje, uf, chave_cidades) + "\n" + rodape)
        gravar(ficheiro_cidade[(uf, cidade)],
               f"Cursos gratuitos em {cidade} ({sigla}): {len(lista)} com inscrições abertas | {nome_site}",
               f"{len(lista)} cursos e oficinas presenciais gratuitos com inscrições abertas em {cidade} ({sigla}), "
               f"com datas, requisitos e o link oficial para se inscrever.", conteudo)

    if online:
        conteudo = (f"<h1>Cursos e oficinas gratuitos on-line</h1>\n"
                    f"<p>Hoje há {plural(len(online), 'curso on-line gratuito', 'cursos on-line gratuitos')} com "
                    f"inscrições abertas, que podem ser feitos de qualquer lugar do Brasil (atualizado em {hoje_br})."
                    f"{frase_instituicoes(online)}</p>\n" + lista_html(online, hoje, "online", chave_cidades) + "\n" + rodape)
        gravar(f"{PREFIXO}online.html", f"Cursos gratuitos on-line: {len(online)} com inscrições abertas | {nome_site}",
               f"{len(online)} cursos e oficinas on-line gratuitos com inscrições abertas, com o link oficial para se inscrever.",
               conteudo)

    # índice: estados e cidades, com o número de cursos de cada um
    blocos = []
    for uf in sorted(por_estado, key=lambda u: estados[u]):
        cid = sorted(((k[1], len(v)) for k, v in cidades_ok.items() if k[0] == uf), key=lambda x: x[0])
        blocos.append(f'<h2><a href="{ficheiro_estado[uf]}">{html.escape(estados[uf])}</a> ({len(por_estado[uf])})</h2>'
                      + ("<p>" + ", ".join(f'<a href="{ficheiro_cidade[(uf, n)]}">{html.escape(n)}</a> ({q})'
                                           for n, q in cid) + "</p>" if cid else ""))
    sem = sorted(n for u, n in estados.items() if u not in por_estado)
    conteudo = ("<h1>Cursos gratuitos por estado e cidade</h1>\n"
                f"<p>Cursos e oficinas presenciais gratuitos com inscrições abertas hoje ({hoje_br}), por estado e pelas "
                f"cidades com {MIN_CURSOS_CIDADE} ou mais cursos. O número entre parênteses é o de cursos abertos. "
                f'Os <a href="{PREFIXO}online.html">cursos on-line</a> podem ser feitos de qualquer lugar.</p>\n'
                + "\n".join(blocos)
                + (f"<p>Sem cursos presenciais abertos hoje: {html.escape(', '.join(sem))}.</p>" if sem else "")
                + "\n" + rodape)
    with open(os.path.join(docs, "cursos-por-lugar.html"), "w", encoding="utf-8") as fh:
        fh.write(montar(conteudo, html.escape(f"Cursos gratuitos por estado e cidade | {nome_site}"),
                        "Cursos e oficinas gratuitos com inscrições abertas em cada estado e cidade do Brasil.",
                        "cursos-por-lugar.html"))
    gravados.append("cursos-por-lugar.html")
    return gravados


def gravar_sitemap(docs, url_site, ficheiros):
    hoje = datetime.date.today().isoformat()
    base = url_site.rstrip("/") + "/"
    linhas = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for f in ficheiros:
        linhas.append(f"<url><loc>{html.escape(base + ('' if f == 'index.html' else f))}</loc><lastmod>{hoje}</lastmod></url>")
    linhas.append("</urlset>")
    with open(os.path.join(docs, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas) + "\n")
