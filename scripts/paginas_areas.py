"""Páginas de área profissional (regra M37; decisões do responsável de 24/12/2026). Em PRÉVIA: as páginas são gravadas
no sitemap e indexáveis desde 24/12/2026 (pedido do responsável); as páginas de cidade levam a elas.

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
# «Para se destacar»: para cada área, as áreas laterais da mais útil para a menos útil (regra M37 (9), aprovada pelo
# responsável em 24/12/2026). Critério, por esta ordem de peso: (1) o que a profissão exige por lei (NRs do Ministério
# do Trabalho, Anvisa); (2) como as pessoas trabalham na área (por conta própria: negócio, vendas e dinheiro primeiro;
# com carteira: informática e atendimento primeiro); (3) a formação complementar do Catálogo Nacional de Cursos
# Técnicos (MEC) e as competências pessoais da CBO. A fonte de cada lista está no segundo elemento.
V, EMP, FIN, INF, DES = ("Vendas, atendimento e comércio", "Empreendedorismo e pequenos negócios",
                         "Finanças, contabilidade e crédito", "Informática básica e escritório digital",
                         "Design, fotografia e comunicação")
SEG, ADM, SAU, EDU = ("Segurança do trabalho e vigilância", "Administração e escritório", "Saúde e cuidado de pessoas",
                      "Educação e trabalho social")
LATERAIS_POR_AREA = {
    "Beleza e estética": ([EMP, V, FIN, DES], "trabalho por conta própria (salão, atendimento em casa)"),
    "Saúde e cuidado de pessoas": ([SEG, EDU, INF, ADM], "NR-32 (segurança em serviços de saúde); CBO de cuidadores"),
    "Meio ambiente": ([SEG, INF, "Agricultura e pecuária", ADM], "CNCT, eixo Ambiente e Saúde"),
    "Eletricidade e energia": ([SEG, "Eletrônica e automação", EMP, INF], "NR-10 (eletricidade); muitos autônomos"),
    "Mecânica e manutenção": ([SEG, "Eletricidade e energia", EMP, INF], "NR-12 (máquinas); oficinas próprias"),
    "Eletrônica e automação": ([SEG, "Eletricidade e energia", "Programação, dados e sistemas", INF], "NR-10 e NR-12; CNCT"),
    "Educação e trabalho social": ([INF, SAU, "Música, artes e cultura", ADM], "CBO de educadores sociais"),
    "Administração e escritório": ([INF, FIN, "Recursos humanos", V], "CNCT, eixo Gestão e Negócios; trabalho com carteira"),
    "Vendas, atendimento e comércio": ([INF, DES, FIN, EMP], "CBO de vendedores; CNCT"),
    "Empreendedorismo e pequenos negócios": ([FIN, V, DES, INF], "trabalho por conta própria"),
    "Finanças, contabilidade e crédito": ([INF, ADM, EMP, V], "CNCT, eixo Gestão e Negócios"),
    "Logística e estoque": ([INF, "Transporte e condução", SEG, ADM], "NR-11 (movimentação de cargas); trabalho com carteira"),
    "Recursos humanos": ([ADM, INF, EDU, FIN], "CNCT, eixo Gestão e Negócios"),
    "Informática básica e escritório digital": ([ADM, "Programação, dados e sistemas", V, DES], "trabalho com carteira; CNCT"),
    "Programação, dados e sistemas": ([DES, "Redes, suporte e manutenção de computadores", EMP, ADM], "CNCT, eixo Informação e Comunicação"),
    "Redes, suporte e manutenção de computadores": (["Programação, dados e sistemas", "Eletrônica e automação", V, EMP], "CNCT; muitos autônomos"),
    "Construção civil e reformas": ([SEG, "Eletricidade e energia", EMP, FIN], "NR-18 (obras) e NR-35 (altura); muitos autônomos"),
    "Transporte e condução": ([SEG, "Logística e estoque", "Mecânica e manutenção", V], "CTB e NRs; CBO de motoristas"),
    "Panificação, confeitaria e alimentos": ([EMP, V, FIN, DES], "Anvisa (boas práticas); trabalho por conta própria"),
    "Artesanato": ([EMP, V, DES, FIN], "trabalho por conta própria"),
    "Design, fotografia e comunicação": ([INF, EMP, V, "Música, artes e cultura"], "trabalho por conta própria; CNCT"),
    "Música, artes e cultura": ([EMP, DES, EDU, FIN], "trabalho por conta própria"),
    "Costura e moda": ([EMP, V, FIN, DES], "trabalho por conta própria (costura em casa)"),
    "Indústria e produção": ([SEG, "Mecânica e manutenção", "Logística e estoque", INF], "NR-12 (máquinas); trabalho com carteira"),
    "Jardinagem e paisagismo": ([EMP, "Agricultura e pecuária", SEG, V], "trabalho por conta própria; NR-31"),
    "Cuidados com animais": ([EMP, V, FIN, "Agricultura e pecuária"], "trabalho por conta própria (banho e tosa)"),
    "Agricultura e pecuária": ([EMP, FIN, SEG, "Mecânica e manutenção"], "NR-31 (trabalho rural); agricultura familiar"),
    "Pesca e aquicultura": ([EMP, SEG, "Panificação, confeitaria e alimentos", FIN], "NR-30 e NR-31; pesca artesanal"),
    "Mineração": ([SEG, "Mecânica e manutenção", "Eletricidade e energia", "Meio ambiente"], "NR-22 (mineração)"),
    "Segurança do trabalho e vigilância": ([SAU, INF, ADM, "Transporte e condução"], "CBO de vigilantes (primeiros socorros)"),
    "Cozinha, gastronomia e bar": (["Panificação, confeitaria e alimentos", EMP, V, FIN], "Anvisa (boas práticas); CNCT"),
    "Turismo, hotelaria e eventos": ([V, "Cozinha, gastronomia e bar", INF, DES], "CNCT, eixo Turismo, Hospitalidade e Lazer"),
}
LATERAIS = sorted({x for v, _ in LATERAIS_POR_AREA.values() for x in v})
# o que cada área lateral ensina, para a frase do bloco
FRASE_LATERAL = {
    V: "vender bem", EMP: "ter o próprio negócio", FIN: "cuidar do dinheiro", INF: "usar o computador",
    DES: "divulgar o trabalho", SEG: "trabalhar com segurança", ADM: "organizar o trabalho",
    SAU: "cuidar de pessoas e dar os primeiros socorros", EDU: "ensinar e lidar com pessoas",
    "Agricultura e pecuária": "cuidar da terra e dos animais", "Eletrônica e automação": "lidar com equipamentos eletrônicos",
    "Eletricidade e energia": "fazer instalações elétricas", "Mecânica e manutenção": "consertar máquinas",
    "Música, artes e cultura": "trabalhar com arte", "Recursos humanos": "lidar com equipes",
    "Programação, dados e sistemas": "programar", "Redes, suporte e manutenção de computadores": "cuidar de computadores e redes",
    "Transporte e condução": "transportar pessoas e cargas", "Logística e estoque": "controlar estoque e entregas",
    "Panificação, confeitaria e alimentos": "preparar e vender alimentos", "Meio ambiente": "cuidar do meio ambiente",
    "Cozinha, gastronomia e bar": "cozinhar",
}
SEG_TRABALHO = re.compile(r"seguran[cç]a (do|no) trabalho|\bNR[- ]?\d|preven[cç]|primeiros socorros|\bEPI|acidente|"
                          r"brigad|inc[eê]ndio|sa[uú]de e seguran", re.I)
# cursos feitos para um público próprio (servidores, professores) não servem de lateral para quem trabalha na área
PUBLICO_PROPRIO = re.compile(r"servi[cç]o p[uú]blico|setor p[uú]blico|administra[cç][aã]o p[uú]blica|servidor|"
                             r"na escola|escolar\b|docente|doc[eê]ncia|professor|educa[cç][aã]o infantil|sala de aula|pedag[oó]g", re.I)
# dentro de cada área lateral, os temas que mais servem a quem trabalha noutra profissão vêm antes
PREFERIDOS = {
    EMP: re.compile(r"\bMEI\b|microempreend|empreend|abrir (o |um |seu )?neg[oó]cio|pequeno neg", re.I),
    FIN: re.compile(r"finan[cç]as (pessoais|para empreend)|fluxo de caixa|precifica|pre[cç]o de venda|custos|dinheiro|"
                    r"controle financeiro", re.I),
    V: re.compile(r"atendimento|vendas?\b|vender|cliente", re.I),
    DES: re.compile(r"redes sociais|marketing digital|divulga|fotografia|instagram|whatsapp", re.I),
    INF: re.compile(r"inform[aá]tica b[aá]sica|computador|internet|excel|word|digital", re.I),
    SEG: re.compile(r"primeiros socorros|\bNR[- ]?\d|EPI|preven[cç]", re.I),
}
BASICO = re.compile(r"b[aá]sic|introdu|\binicia[cç]|fundamentos|primeiros passos|essencia", re.I)


def ordenar_laterais(lista, laterais, areas, n):
    """Um curso de cada área lateral, na ordem da área, antes de repetir alguma; dentro da mesma área lateral,
    certificado gratuito primeiro, depois os de nível básico, depois os mais curtos (regra M37 (9))."""
    import classificar_areas as ca
    grupos = {l: [] for l in laterais}
    for c in lista:
        # só o assunto principal: o «Assunto também» puxava cursos de outra profissão (Bartender em beleza)
        meus = [(areas.get(c.get("id")) or {}).get("assunto")]
        if PUBLICO_PROPRIO.search(c.get("titulo") or ""):
            continue
        for l in laterais:
            if l in meus:
                # a área «Segurança do trabalho e vigilância» junta vigilante e segurança do trabalho; como lateral
                # só conta a segurança do trabalho (NRs, prevenção, primeiros socorros)
                if l == SEG and not SEG_TRABALHO.search(c.get("titulo") or ""):
                    continue
                grupos[l].append(c)
                break
    for l in grupos:
        pref = PREFERIDOS.get(l)
        grupos[l].sort(key=lambda c: (not (pref and pref.search(c.get("titulo") or "")), c.get("certificado") != "gratuito",
                                      not BASICO.search(c.get("titulo") or ""),
                                      ca.horas(c.get("duracao")) or 999, (c.get("titulo") or "").lower()))
    vistos, out = set(), []
    while len(out) < n and any(grupos.values()):
        for l in laterais:
            while grupos[l]:
                c = grupos[l].pop(0)
                k = re.sub(r"\W+", " ", (c.get("titulo") or "").lower()).strip()[:30]
                if k in vistos:
                    continue
                vistos.add(k)
                out.append(c)
                break
            if len(out) >= n:
                break
    return out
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


def frase_laterais(laterais):
    f = [FRASE_LATERAL[l] for l in laterais[:3] if l in FRASE_LATERAL]
    return ", ".join(f[:-1]) + " e " + f[-1] if len(f) > 1 else (f[0] if f else "")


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
        laterais = LATERAIS_POR_AREA.get(a, ([V, EMP, FIN, INF], ""))[0]
        lat_pres = [c for c in presenciais if c.get("local") == uf and id(c) not in ja and not janela.so_por_abrir(c, hoje)
                    and set(assuntos_do(c, areas)) & set(laterais) and a not in assuntos_do(c, areas)
                    and (not cidade or cidade in (pl.cidades_do_curso(c, hoje) or pl.cidades_futuras(c)))]
        lat_on = [c for c in online if set(assuntos_do(c, areas)) & set(laterais) and a not in assuntos_do(c, areas)
                  and c.get("certificado") == "gratuito" and not janela.so_por_abrir(c, hoje)]
        lat_pres = ordenar_laterais(lat_pres, laterais, areas, 4)
        lat_on = ordenar_laterais(lat_on, laterais, areas, 3)
        if not lat_pres and not lat_on:
            return ""
        onde_txt = f" em {e(cidade)}" if cidade else f" {e(pl.em(estados[uf]))}"
        # o bloco entra na escada com uma estrela no lugar do número (pedido do responsável, 24/12/2026: um «4» diria
        # que vem depois do curso técnico e um «+» parecia botão de abrir); logo depois da última etapa, a linha da
        # escada chega até a estrela, tracejada (estilo.css)
        out = ('<section class="degrau destacar">\n<h2><span class="degrau-num degrau-estrela" aria-hidden="true"></span> '
               f"Para se destacar na área</h2>\n<p>Cursos de outras áreas que ajudam quem trabalha com "
               f"{e(a.lower())}: {e(frase_laterais(laterais))}.</p>\n")
        if lat_pres:
            out += f"<h3>Presenciais{onde_txt}</h3>\n" + ul(item(c, hoje, uf) for c in lat_pres)
        if lat_on:
            out += "<h3>On-line, de qualquer lugar</h3>\n" + ul(item(c, hoje, "online") for c in lat_on)
        return out + "</section>\n"

    def bloco_online(a):
        v = melhores_online([c for c in online_area.get(a, []) if not janela.so_por_abrir(c, hoje)])
        if not v:
            return ""
        return ("<h2 id=\"online\">Também dá para fazer de casa, on-line</h2>\n<p class=\"meta\">Precisa de internet. Confira na página "
                "do curso se funciona no celular.</p>\n" + ul(item(c, hoje, "online") for c in v))

    def gravar(ficheiro, titulo, descricao, conteudo):
        pagina = montar(conteudo, html.escape(titulo), descricao, ficheiro)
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
                # curto, para o primeiro curso subir; a área e o estado já estão no título (pedido do responsável, 24/12/2026)
                corpo = '<p class="aviso-area">Não achamos cursos presenciais abertos agora.</p>\n'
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
    inserir_nos_cursos(docs, ativos, areas, por_area_uf, online, estados, hoje, ca)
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


# «Depois deste curso» na página de cada curso (pedido do responsável, 25/12/2026). Em prévia só nestas páginas,
# escolhidas para cobrir os casos (curto, qualificação, técnico, várias cidades, etapa seguinte vazia, sem duração);
# com a lista vazia, vale para todos os cursos.
PREVIA_CURSOS = {
    "curso-esmaltacao-em-gel-c-1d541fc7.html", "curso-manicure-e-pedicure-c-eb046089.html",
    "curso-tecnico-em-podologia-c-bbfc0ae1.html", "curso-tecnico-em-podologia-belem-psa-sectet-2027-01-c-ef0e8ba1.html",
    "curso-maquiagem-c-73dfca6e.html", "curso-piscicultura-sistemas-de-cultivo-c-67b96b51.html",
    "curso-auxiliar-administrativo-c-90035789.html", "curso-costureiro-c-3b70e98d.html",
    "curso-cuidador-de-idoso-c-05fd07fd.html", "curso-maquiagem-produtos-c-977d210e.html",
}
ORDEM_DEGRAUS = [d[0] for d in DEGRAUS[:3]]
# especialização técnica pede o curso técnico antes: não é sugestão de qualificação para quem está começando
POS_TECNICO = re.compile(r"especializa[cç][aã]o t[eé]cnica|p[oó]s[- ]t[eé]cnic", re.I)


def sugestao_segura(x, a, areas, degrau_alvo):
    """Limite do responsável (25/12/2026: «o que julgar estranho não crie»): o cartão só entra se o curso é da
    área pelo assunto principal (não pelo «Assunto também»), se a classificação não ficou em dúvida ou com certeza
    baixa, e se não é uma especialização técnica fora do lugar."""
    info = areas.get(x.get("id")) or {}
    if info.get("assunto") != a:
        return False
    como = (info.get("como") or "").lower()
    if como.startswith("dúvida") or "baixa" in como:
        return False
    if POS_TECNICO.search(x.get("titulo") or "") and degrau_alvo != "Curso técnico":
        return False
    return True


def inserir_nos_cursos(docs, ativos, areas, por_area_uf, online, estados, hoje, ca):
    """Bloco «Depois deste curso»: a escada da área com «Você está aqui» no degrau do curso e, no degrau seguinte,
    até 2 cursos abertos no estado (os da cidade da primeira turma primeiro). No curso técnico, o último degrau, mostra
    «Para se destacar». Sem duração, só o link da trilha. Curso fora das áreas profissionais e curso on-line para
    todo o Brasil não têm bloco (não há trilha nacional)."""
    feitos, filtrados = 0, [0]
    for c in ativos:
        pagina = pl.FICHEIRO_CURSO.get(c.get("id"))
        if not pagina or (PREVIA_CURSOS and pagina not in PREVIA_CURSOS):
            continue
        a = (areas.get(c.get("id")) or {}).get("assunto")
        como = ((areas.get(c.get("id")) or {}).get("como") or "").lower()
        if como.startswith("dúvida") or "baixa" in como:
            continue  # área do próprio curso incerta: sem bloco (limite do responsável)
        uf = c.get("local")
        if a not in ca.ASSUNTOS or uf not in estados or pl.online_nacional(c):
            continue
        caminho = os.path.join(docs, pagina)
        if not os.path.exists(caminho):
            continue
        cidades = list(pl.cidades_do_curso(c, hoje) or pl.cidades_futuras(c) or [])
        cid0 = cidades[0] if cidades else ""
        trilha = f"{PREFIXO}{pl.slug(a)}-{pl.slug(cid0)}-{uf[3:].lower()}.html" if cid0 else ""
        onde_trilha = f"em {cid0}"
        if not trilha or not os.path.exists(os.path.join(docs, trilha)):
            trilha, onde_trilha = f"{PREFIXO}{pl.slug(a)}-{pl.slug(estados[uf])}.html", pl.em(estados[uf])
        link = (f'<p class="depois-link"><a href="{trilha}">Ver a trilha de {e(a.lower())} {e(onde_trilha)}</a></p>\n')
        d = c.get("_degrau")
        def sugestao(x):
            pag = pl.FICHEIRO_CURSO.get(x.get("id"))
            cid = list(pl.cidades_do_curso(x, hoje) or pl.cidades_futuras(x) or [])
            onde = ("on-line" if pl.online_nacional(x) else
                    "em " + (cid0 if cid0 in cid else ", ".join(cid[:2])) if cid else "")
            partes = [re.sub(r"\s*\(.*$", "", x.get("entidade") or ""), (x.get("duracao") or "").strip(), onde]
            nome = f'<a href="{pag}">{e(x.get("titulo"))}</a>' if pag else e(x.get("titulo"))
            return f'<li>{nome}<span>{e(" · ".join(p for p in partes if p))}</span></li>'

        # «Para se destacar» em todos os cursos (pedido do responsável, 25/12/2026: não há razão para só o técnico ter)
        laterais = LATERAIS_POR_AREA.get(a, ([V, EMP, FIN, INF], ""))[0]
        lat = [x for x in online if set(assuntos_do(x, areas)) & set(laterais) and a not in assuntos_do(x, areas)
               and x.get("certificado") == "gratuito" and not janela.so_por_abrir(x, hoje)]
        lat = ordenar_laterais(lat, laterais, areas, 2)
        destaque = ('<div class="depois-passo destacar"><span class="degrau-num degrau-estrela" aria-hidden="true"></span>'
                    '<p class="depois-nome">Para se destacar</p><p class="meta">'
                    f'Para {e(frase_laterais(laterais))}. On-line, com certificado gratuito:</p>'
                    '<ul class="depois-lista">' + "".join(sugestao(x) for x in lat) + "</ul></div>") if lat else ""
        if d not in ORDEM_DEGRAUS:
            bloco = (f'<section class="depois-curso"><h2>Depois deste curso</h2>\n<p>Este curso faz parte da trilha de '
                     f'{e(a.lower())}, que vai do curso curto ao técnico.</p>\n'
                     + (f'<div class="depois-escada">{destaque}</div>\n' if destaque else "") + link + "</section>\n")
        else:
            i = ORDEM_DEGRAUS.index(d)

            passos = []
            chave = lambda x: re.sub(r"\W+", " ", (x.get("titulo") or "").lower()).strip()
            for j, (nome, num, sub) in enumerate(DEGRAUS[:3]):
                # Uma regra para todas as etapas que não são a do curso (revisão de 25/12/2026, pedido do
                # responsável): até 2 cartões de cursos presenciais abertos no estado, os da cidade da primeira turma
                # primeiro, sem repetir este curso nem títulos; «Ver os N» quando há mais; sem presenciais, até 2
                # on-line da mesma etapa; sem nenhum, a frase diz isso. Bolinha azul-escura = há cartões (ou é a etapa
                # do próprio curso); cinza = nenhum curso.
                cls, extra = "", ""
                if j == i:
                    passos.append(f'<div class="depois-passo aqui com-cursos"><span class="degrau-num">{num}</span>'
                                  f'<p class="depois-nome">{e(nome)} <span class="aqui-tag">Você está aqui</span></p>'
                                  f'<p class="meta">{e(sub)}, como este.</p></div>')
                    continue
                if j == i + 1:
                    cls, rotulo = " proximo", "O próximo passo"
                elif j > i + 1:
                    rotulo = f"Para depois da {DEGRAUS[j - 1][0].lower()}"
                else:
                    rotulo = "Para aperfeiçoar"
                vistos, cand = {chave(c)}, []
                todos = [x for x in por_area_uf.get((a, uf), []) if x.get("_degrau") == nome and x is not c
                         and not janela.so_por_abrir(x, hoje)]
                pres = [x for x in todos if sugestao_segura(x, a, areas, nome)]
                filtrados[0] += len(todos) - len(pres)
                pres.sort(key=lambda x: (cid0 not in (pl.cidades_do_curso(x, hoje) or []), pl.prazo_do_curso(x, hoje) or "9999"))
                for x in pres:
                    if chave(x) not in vistos:
                        vistos.add(chave(x))
                        cand.append(x)
                if cand:
                    na_cidade = cid0 and cid0 in (pl.cidades_do_curso(cand[0], hoje) or [])
                    txt = e(rotulo) + (f", em {e(cid0)}:" if na_cidade else
                                       f", em outras cidades {e(pl.de(estados[uf]))}:" if cid0 else
                                       f" {e(pl.em(estados[uf]))}:")
                    extra = '<ul class="depois-lista">' + "".join(sugestao(x) for x in cand[:2]) + "</ul>"
                    if len(cand) > 2:
                        extra += f'<p class="meta"><a href="{trilha}">Ver os {len(cand)} cursos desta etapa</a></p>'
                else:
                    on = [x for x in online if sugestao_segura(x, a, areas, nome) and x.get("_degrau") == nome
                          and not janela.so_por_abrir(x, hoje) and not PUBLICO_PROPRIO.search(x.get("titulo") or "")
                          and chave(x) != chave(c)][:2]
                    txt = (f"{e(rotulo)}. " if j == i + 1 else "") + \
                          f"Nenhum curso presencial aberto nesta etapa {e(pl.em(estados[uf]))} agora."
                    if on:
                        txt += " On-line, de qualquer lugar:"
                        extra = '<ul class="depois-lista">' + "".join(sugestao(x) for x in on) + "</ul>"
                if extra:
                    cls += " com-cursos"
                passos.append(f'<div class="depois-passo{cls}"><span class="degrau-num">{num}</span><p class="depois-nome">'
                              f'{e(nome)}</p><p class="meta">{txt}</p>{extra}</div>')
            if destaque:
                passos.append(destaque)
            bloco = (f'<section class="depois-curso"><h2>Depois deste curso</h2>\n<p>Este curso faz parte da trilha de '
                     f'{e(a.lower())}, que vai do curso curto ao técnico.</p>\n<div class="depois-escada">'
                     + "\n".join(passos) + "</div>\n" + link + "</section>\n")
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        texto = re.sub(r'<section class="depois-curso">.*?</section>\n', "", texto, flags=re.S)
        if "</article>" not in texto:
            continue
        texto = texto.replace("</article>", "</article>\n" + bloco, 1)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
        feitos += 1
    print(f"Bloco «Depois deste curso»: {feitos} páginas{' (prévia)' if PREVIA_CURSOS else ''}; "
          f"{filtrados[0]} sugestões deixadas de fora pelo limite (área só pelo «também», dúvida, especialização).")
