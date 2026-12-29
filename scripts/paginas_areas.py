"""Trilhas: páginas de área profissional por estado, cidade e para o Brasil todo, e os caminhos até elas (regra M37).

No sitemap e indexáveis desde 24/12/2026. Também grava o bloco «Cursos por área profissional» nas páginas de cidade,
o bloco «Depois deste curso» nas páginas de curso, o índice das áreas nas páginas de profissionalizantes e o
redirecionamento das páginas antigas de informática, tecnologia e empreendedorismo (25/12/2026).

- Uma página por assunto e estado (todas, para os três casos: completo, mediano e escasso) e uma por assunto e cidade
  com 3 cursos presenciais ou mais na área. Um curso conta no assunto principal e no «Assunto também».
- Ordem: título; eixo do MEC; aviso de que a ordem é sugestão do site; presenciais em degraus (agrupados por cidade
  nas páginas de estado, 5 por cidade e o resto em «Ver mais»); até 3 on-line da área; outras cidades do estado da
  mais perto à mais longe (até 150 km à vista, ou as 3 mais perto se nenhuma estiver a 150 km, o resto em «Ver
  cidades mais longe»). Com etapas, «Para se destacar na área» vem logo depois do curso técnico, ligado à escada com
  uma estrela, e «Inscrições que abrem em breve» fica por último; sem etapas, «Para se destacar» fecha a página.
  Links finais.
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
    "Saúde e cuidado de pessoas": (["Segurança do trabalho e vigilância", "Informática básica e escritório digital", "Administração e escritório", "Educação e trabalho social"],
        "ChatGPT, 25/12/2026: NR-32, item 32.1, para serviços de saúde, com aplicação conforme o ambiente de trabalho: | CNCT, Técnico em Cu"),
    "Meio ambiente": ([SEG, INF, "Agricultura e pecuária", ADM], "CNCT, eixo Ambiente e Saúde"),
    "Eletricidade e energia": (["Segurança do trabalho e vigilância", "Empreendedorismo e pequenos negócios", "Eletrônica e automação", "Informática básica e escritório digital"],
        "ChatGPT, 25/12/2026: NR-10, instalações e serviços em eletricidade: | CNCT, Técnico em Eletrotécnica, perfil de projeto e execução "),
    "Mecânica e manutenção": ([SEG, "Eletricidade e energia", EMP, INF], "NR-12 (máquinas); oficinas próprias"),
    "Eletrônica e automação": ([SEG, "Eletricidade e energia", "Programação, dados e sistemas", INF], "NR-10 e NR-12; CNCT"),
    "Educação e trabalho social": (["Saúde e cuidado de pessoas", "Informática básica e escritório digital", "Administração e escritório", "Música, artes e cultura"],
        "ChatGPT, 25/12/2026: Lei 13.722/2018, art. 1º, para os estabelecimentos abrangidos: | CBO 5153-05, Educador Social"),
    "Administração e escritório": (["Informática básica e escritório digital", "Vendas, atendimento e comércio", "Finanças, contabilidade e crédito", "Recursos humanos"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Administração e Técnico em Secretariado, perfis de rotinas administrativas, documentos e aten"),
    "Vendas, atendimento e comércio": ([INF, DES, FIN, EMP], "CBO de vendedores; CNCT"),
    "Empreendedorismo e pequenos negócios": ([FIN, V, DES, INF], "trabalho por conta própria"),
    "Finanças, contabilidade e crédito": ([INF, ADM, EMP, V], "CNCT, eixo Gestão e Negócios"),
    "Logística e estoque": (["Segurança do trabalho e vigilância", "Informática básica e escritório digital", "Transporte e condução", "Administração e escritório"],
        "ChatGPT, 25/12/2026: NR-11, transporte, movimentação, armazenagem e manuseio de materiais, inclusive treinamento específico para op"),
    "Recursos humanos": (["Informática básica e escritório digital", "Administração e escritório", "Finanças, contabilidade e crédito", "Educação e trabalho social"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Recursos Humanos, perfis de rotinas de pessoal e desenvolvimento de pessoas"),
    "Informática básica e escritório digital": (["Administração e escritório", "Vendas, atendimento e comércio", "Design, fotografia e comunicação", "Programação, dados e sistemas"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Administração e Técnico em Secretariado, perfis de documentação e atendimento"),
    "Programação, dados e sistemas": (["Redes, suporte e manutenção de computadores", "Design, fotografia e comunicação", "Administração e escritório", "Empreendedorismo e pequenos negócios"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Desenvolvimento de Sistemas, Técnico em Informática para Internet e Técnico em Redes de Compu"),
    "Redes, suporte e manutenção de computadores": (["Vendas, atendimento e comércio", "Eletrônica e automação", "Programação, dados e sistemas", "Empreendedorismo e pequenos negócios"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Manutenção e Suporte em Informática e Técnico em Redes de Computadores: | CBO, família 3172, "),
    "Construção civil e reformas": ([SEG, "Eletricidade e energia", EMP, FIN], "NR-18 (obras) e NR-35 (altura); muitos autônomos"),
    "Transporte e condução": ([SEG, "Logística e estoque", "Mecânica e manutenção", V], "CTB e NRs; CBO de motoristas"),
    "Panificação, confeitaria e alimentos": (["Cozinha, gastronomia e bar", "Empreendedorismo e pequenos negócios", "Vendas, atendimento e comércio", "Finanças, contabilidade e crédito"],
        "ChatGPT, 25/12/2026: Anvisa, RDC 216/2004, item 4.6.7, para serviços de alimentação: | RDC 275/2002, boas práticas em produtores e "),
    "Artesanato": ([EMP, V, DES, FIN], "trabalho por conta própria"),
    "Design, fotografia e comunicação": (["Empreendedorismo e pequenos negócios", "Vendas, atendimento e comércio", "Finanças, contabilidade e crédito", "Informática básica e escritório digital"],
        "ChatGPT, 25/12/2026: IBGE, PNAD Contínua 2024, trabalho por conta própria no setor cultural: | CNCT, perfis de Técnico em Design Gr"),
    "Música, artes e cultura": ([EMP, DES, EDU, FIN], "trabalho por conta própria"),
    "Costura e moda": ([EMP, V, FIN, DES], "trabalho por conta própria (costura em casa)"),
    "Indústria e produção": ([SEG, "Mecânica e manutenção", "Logística e estoque", INF], "NR-12 (máquinas); trabalho com carteira"),
    "Jardinagem e paisagismo": (["Segurança do trabalho e vigilância", "Empreendedorismo e pequenos negócios", "Vendas, atendimento e comércio", "Agricultura e pecuária"],
        "ChatGPT, 25/12/2026: A NR-31, item 31.2.1, é setorial e cabe às atividades rurais abrangidas, sem aplicação geral à jardinagem urba"),
    "Cuidados com animais": (["Empreendedorismo e pequenos negócios", "Vendas, atendimento e comércio", "Finanças, contabilidade e crédito", "Segurança do trabalho e vigilância"],
        "ChatGPT, 25/12/2026: CBO, família 5193, serviços veterinários, de higiene e estética de animais domésticos: | NR-6 para proteção in"),
    "Agricultura e pecuária": (["Segurança do trabalho e vigilância", "Empreendedorismo e pequenos negócios", "Finanças, contabilidade e crédito", "Mecânica e manutenção"],
        "ChatGPT, 25/12/2026: NR-31, itens 31.2 e 31.12: | Censo Agropecuário 2017, IBGE, agricultura familiar"),
    "Pesca e aquicultura": (["Segurança do trabalho e vigilância", "Panificação, confeitaria e alimentos", "Empreendedorismo e pequenos negócios", "Finanças, contabilidade e crédito"],
        "ChatGPT, 25/12/2026: NR-30, Anexo I, para o trabalho a bordo de embarcações de pesca comercial abrangidas: | NR-31, item 31.2.1, pa"),
    "Mineração": ([SEG, "Mecânica e manutenção", "Eletricidade e energia", "Meio ambiente"], "NR-22 (mineração)"),
    "Segurança do trabalho e vigilância": (["Saúde e cuidado de pessoas", "Informática básica e escritório digital", "Administração e escritório", "Recursos humanos"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Segurança do Trabalho, e CBO, família 5173: | A habilitação de vigilante segue a Lei 14.967/2"),
    "Cozinha, gastronomia e bar": (["Panificação, confeitaria e alimentos", EMP, V, FIN], "Anvisa (boas práticas); CNCT"),
    "Turismo, hotelaria e eventos": (["Vendas, atendimento e comércio", "Informática básica e escritório digital", "Design, fotografia e comunicação", "Cozinha, gastronomia e bar"],
        "ChatGPT, 25/12/2026: CNCT, Técnico em Guia de Turismo, Técnico em Hospedagem e Técnico em Eventos"),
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
    FIN: re.compile(r"fluxo de caixa|precifica|pre[cç]o|custos|controle financeiro|nota fiscal|finan[cç]as (para|do|da) "
                    r"(empreend|neg[oó]cio|empresa)|\bMEI\b", re.I),
    V: re.compile(r"atendimento (ao|a) (cliente|p[uú]blico)|vendas?\b|vender|t[eé]cnicas de venda", re.I),
    DES: re.compile(r"redes sociais|marketing digital|divulga|fotografia|instagram|whatsapp", re.I),
    INF: re.compile(r"inform[aá]tica b[aá]sica|computador|internet|excel|word|digital", re.I),
    SEG: re.compile(r"primeiros socorros|\bNR[- ]?\d|EPI|preven[cç]", re.I),
}
# laterais são complementos curtos: fora formações longas de outra profissão (auditoria do ChatGPT, 25/12/2026)
LONGA = re.compile(r"t[eé]cnico em|integrado|proeja|\beja\b|ensino m[eé]dio|subsequente|concomitante|gradua[cç]|"
                   r"especializa[cç]", re.I)
# fichas que juntam vários cursos ou anunciam uma programação, não um curso
# 26/12/2026 (auditoria): «^programação» tirava os cursos de programação (Python, Java…); agora só a agenda
# («Programação de cursos…»). Qualquer título que começa por «Cursos» é uma ficha de vários cursos.
AGREGADA = re.compile(r"^cursos\b|programa .* de gratuidade|^(janeiro|fevereiro|mar[cç]o|abril|"
                      r"maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b.*\d{4}|^agenda|"
                      r"^programa[cç][aã]o\s+(de|do|da)\s+(cursos|oficinas|atividades|eventos|janeiro|fevereiro|mar[cç]o|"
                      r"abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)", re.I)
# genéricos que a auditoria achou pouco úteis: vão para o fim da fila da sua área lateral
# 26/12/2026 (auditoria das páginas de área): temas especializados que apareciam primeiro como complemento de outra
# profissão (Análise de Balanços para MEI, Power BI em suporte, Visual Merchandising em escritório…) também vão para o fim
GENERICOS = re.compile(r"finan[cç]as pessoais|ser[aá] que sou empreendedor|engajamento do cliente|atitude empreendedora|"
                       r"an[aá]lise de balan[cç]os|visual merchandising|power bi|an[aá]lise de dados|gest[aã]o de projetos|"
                       r"modelos de neg[oó]cio para moda|design de intera[cç][aã]o|\bux\b|contas a pagar|tesouraria|"
                       r"planejamento e gest[aã]o empresarial|avaliando as vendas", re.I)
# segurança do trabalho como complemento de saúde: só o que vale nos serviços de saúde (NR-32, EPI, primeiros
# socorros), não NR-35 (altura) nem NR-33 (auditoria de 26/12/2026)
SEG_POR_AREA = {"Saúde e cuidado de pessoas": re.compile(r"NR[- ]?(32|6)\b|primeiros socorros|biosseg|ergonom|\bEPI\b|"
                                                          r"preven[cç][aã]o de (acidentes|infec)", re.I)}
# áreas laterais técnicas: o curso só entra se o tema bater com o que a lateral ensina (melhor vazio que forçado)
TEMA_LATERAL = {
    "Eletricidade e energia": re.compile(r"eletricista|instala[cç][aã]o el[eé]trica|instala[cç][oõ]es el[eé]tricas|NR[- ]?10|"
                                         r"comandos el[eé]tricos|eletricidade b[aá]sica", re.I),
    "Mecânica e manutenção": re.compile(r"manuten[cç]|mec[aâ]nic|lubrifica|soldag|hidr[aá]ulic|pneum", re.I),
    "Meio ambiente": re.compile(r"res[ií]duo|ambient|reciclag|licenciamento|recupera[cç][aã]o de [aá]reas|[aá]gua", re.I),
    "Agricultura e pecuária": re.compile(r"solo|plant|irriga|horta|cultivo|aduba|mudas|jardin", re.I),
    "Eletrônica e automação": re.compile(r"eletr[oô]nic|automa[cç]|arduino|\bCLP\b|sensor", re.I),
    "Panificação, confeitaria e alimentos": re.compile(r"boas pr[aá]ticas|manipula[cç][aã]o|manipulador|higiene|alimentos seguros|"
                                                       r"panifica|confeit|bolo|p[aã]es", re.I),
    "Cozinha, gastronomia e bar": re.compile(r"cozinh|boas pr[aá]ticas|manipula|gastronom|card[aá]pio|alimentos seguros", re.I),
    "Transporte e condução": re.compile(r"condu[cç]|dire[cç][aã]o defensiva|motorista|transporte", re.I),
    # a auditoria achou «Fotografia de produto» em caixa, programação e comércio exterior, e «Diretrizes do SUS» em
    # treinamento: como laterais, design só vale para divulgar, e saúde só para primeiros socorros e cuidados
    "Design, fotografia e comunicação": re.compile(r"redes sociais|marketing digital|divulga|instagram|whatsapp|"
                                                   r"identidade visual|design gr[aá]fico|interface|\bUX\b", re.I),
    "Saúde e cuidado de pessoas": re.compile(r"primeiros socorros|socorr|ergonomia|sa[uú]de do trabalhador|cuidados? b[aá]sicos", re.I),
}
BASICO = re.compile(r"b[aá]sic|introdu|\binicia[cç]|fundamentos|primeiros passos|essencia", re.I)


def ordenar_laterais(lista, laterais, areas, n, area=None):
    """Um curso de cada área lateral, na ordem da área, antes de repetir alguma; dentro da mesma área lateral,
    certificado gratuito primeiro, depois os de nível básico, depois os mais curtos (regra M37 (9))."""
    import classificar_areas as ca
    grupos = {l: [] for l in laterais}
    for c in lista:
        # só o assunto principal: o «Assunto também» puxava cursos de outra profissão (Bartender em beleza)
        meus = [(areas.get(c.get("id")) or {}).get("assunto")]
        tit = c.get("titulo") or ""
        if PUBLICO_PROPRIO.search(tit) or LONGA.search(tit) or AGREGADA.search(tit):
            continue
        if (ca.horas(c.get("duracao")) or 0) >= 160:
            continue
        for l in laterais:
            if l in meus:
                # a área «Segurança do trabalho e vigilância» junta vigilante e segurança do trabalho; como lateral
                # só conta a segurança do trabalho (NRs, prevenção, primeiros socorros)
                if l == SEG and not SEG_TRABALHO.search(c.get("titulo") or ""):
                    continue
                if l == SEG and area in SEG_POR_AREA and not SEG_POR_AREA[area].search(c.get("titulo") or ""):
                    continue
                if l in TEMA_LATERAL and not TEMA_LATERAL[l].search(c.get("titulo") or ""):
                    continue
                grupos[l].append(c)
                break
    for l in grupos:
        pref = PREFERIDOS.get(l)
        grupos[l].sort(key=lambda c: (bool(GENERICOS.search(c.get("titulo") or "")),
                                      not (pref and pref.search(c.get("titulo") or "")), c.get("certificado") != "gratuito",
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
    p = pl.prazo_do_curso(c, hoje, cidade_curso)  # o prazo da cidade onde o curso é dado, não o da página
    factos = [x for x in [str(c.get("duracao") or ""), pl.rotulo_inscricao(c, p)] if x]
    nome = f'<a href="{pagina}">{e(c.get("titulo"))}</a>' if pagina else e(c.get("titulo"))
    return (f'<li class="curso"><h3>{nome}</h3>\n<p class="meta"><strong>{e(pl.onde_e_distancia(cidade_curso, km, base_cidade))}'
            f'</strong></p>\n<p class="meta">{e(c.get("entidade"))} · {e(" · ".join(factos))}</p></li>')


def bloco_degraus(lista, hoje, onde, agrupar_cidade=False, separar=False):
    """Degraus só com cursos de inscrições abertas; os que só têm turmas por abrir vão para «abrem em breve» (regra
    da auditoria automática: nenhum curso por abrir na lista de abertos)."""
    import classificar_areas as ca
    futuros = [c for c in lista if janela.so_por_abrir(c, hoje)]
    lista = [c for c in lista if not janela.so_por_abrir(c, hoje)]
    # fichas que juntam vários cursos (Fundação Paulistana, «Cursos técnicos a distância…») não são um degrau: saem
    # das etapas e ficam numa linha no fim (pedido do responsável, 26/12/2026, depois da auditoria do ChatGPT)
    agregadas = [c for c in lista if AGREGADA.search(c.get("titulo") or "")]
    lista = [c for c in lista if not AGREGADA.search(c.get("titulo") or "")]
    partes = []
    por_degrau = {}
    for c in lista:
        por_degrau.setdefault(c["_degrau"], []).append(c)
    # as três etapas vazias: uma frase só, para as alternativas subirem (auditoria de 26/12/2026)
    todas_vazias = not any(por_degrau.get(nome) for nome, num, _ in DEGRAUS if num)
    if todas_vazias:
        partes.append('<p class="meta etapas-vazias">Nenhum curso nas etapas, do curso curto ao técnico, com inscrições '
                      'abertas agora.</p>\n')
    for nome, num, sub in DEGRAUS:
        v = por_degrau.get(nome, [])
        # cada etapa numa seção; as três ligadas por uma linha vertical, como uma escada (pedido do responsável,
        # 24/12/2026: a borda do último curso colava no título da etapa seguinte e parecia uma régua solta)
        rotulo = (f'<span class="degrau-num">{num}</span> ' if num else "") + e(nome)
        ancora = f' id="etapa-{num or "sem-duracao"}"'
        if not v:
            if num and not todas_vazias:
                partes.append(f'<section class="degrau etapa-vazia"{ancora}><h3>{rotulo}</h3>\n<p class="meta">{e(sub)}. '
                              f'Nenhum curso nesta etapa agora.</p></section>\n')
            continue
        # do mais curto ao mais longo também dentro da etapa (auditoria de 26/12/2026: Corte Masculino, 60 h, vinha
        # antes de Design de Sobrancelhas, 40 h); sem carga horária, no fim da etapa
        v = sorted(v, key=lambda c: (ca.horas(c.get("duracao")) or 99999, pl.prazo_do_curso(c, hoje) or "9999",
                                     (c.get("titulo") or "").lower()))
        classe = "degrau" if num else "degrau sem-num"
        nota_datas = (" Inclui curso curto pelo período informado, sem carga horária publicada."
                      if num == "1" and any(ca.horas(c.get("duracao")) is None for c in v) else "")
        partes.append(f'<section class="{classe}"{ancora}><h3>{rotulo} ({len(v)})</h3>\n<p class="meta">{e(sub)}.{nota_datas}</p>\n')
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
    fim = ""
    if agregadas:
        def lig(c):
            pag = pl.FICHEIRO_CURSO.get(c.get("id"))
            return f'<li><a href="{pag}">{e(c.get("titulo"))}</a></li>' if pag else f"<li>{e(c.get('titulo'))}</li>"
        fim = ('<section class="programas"><h2>Programas com várias ofertas nesta área</h2>\n'
               '<p class="meta">Cada um reúne vários cursos: na página, veja quais estão abertos.</p>\n'
               f'<ul>{"".join(lig(c) for c in agregadas)}</ul></section>\n')
        # revisão de 26/12/2026: quando o programa é tudo o que há no lugar (Costura no Acre), ele vem primeiro, no
        # lugar da frase das etapas vazias, e não no fim da página
        if todas_vazias and not por_degrau.get("Duração não informada"):
            partes, fim = [fim.replace("<h2>", "<h3>").replace("</h2>", "</h3>")], ""
    # separar=True devolve (etapas, «abrem em breve»): a página põe o «abrem em breve» por último (M37, ordem)
    if separar:
        return "".join(partes), pl.secao_em_breve(futuros, onde) + fim
    return "".join(partes) + pl.secao_em_breve(futuros, onde) + fim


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


def frase_dos_cartoes(cursos, areas, laterais):
    """A frase do «Para se destacar» diz o que os cartões mostrados ensinam (auditoria do ChatGPT: a frase dizia
    «trabalhar com segurança» e os cartões eram de finanças)."""
    vistas = []
    for c in cursos:
        a = (areas.get(c.get("id")) or {}).get("assunto")
        if a in FRASE_LATERAL and a not in vistas:
            vistas.append(a)
    return frase_laterais(vistas or laterais)


def frase_laterais(laterais):
    f = [FRASE_LATERAL[l] for l in laterais[:3] if l in FRASE_LATERAL]
    return ", ".join(f[:-1]) + " e " + f[-1] if len(f) > 1 else (f[0] if f else "")


# id do curso -> (página da área, «beleza e estética em Maceió»): o cartão da busca mostra o link (28/12/2026, pedido do
# responsável: «senão a pessoa só vê a trilha via busca Google»). Mesmas condições do bloco «Depois deste curso».
CAMINHOS = {}
REDIRECIONADAS = []  # páginas antigas de tema que agora levam às áreas (fora do sitemap)


def pagina_nacional(a):
    return f"{PREFIXO}{pl.slug(a)}-online.html"


def dias_do_periodo(txt):
    """«de 27/01 a 05/02/2027» → 10 (dias corridos, contando os dois); None se não houver as duas datas."""
    import datetime as dt
    m = re.search(r"(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\s*(?:a|até)\s*(\d{1,2})/(\d{1,2})/(\d{4})", txt or "")
    if not m:
        return None
    d1, m1, a1, d2, m2, a2 = m.groups()
    try:
        fim = dt.date(int(a2), int(m2), int(d2))
        ini = dt.date(int(a1 or a2), int(m1), int(d1))
        if ini > fim and not a1:
            ini = ini.replace(year=ini.year - 1)
    except ValueError:
        return None
    return (fim - ini).days + 1 if ini <= fim else None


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
        # ensino médio técnico e técnico integrado são curso técnico, mesmo com o Degrau antigo da planilha
        if ca.TECNICO.search(c.get("titulo") or "") and c["_degrau"] != "Curso técnico":
            c["_degrau"] = "Curso técnico"
        # sem carga horária, mas com período de até 19 dias: não cabem 160 horas (M37)
        if c["_degrau"] == "Duração não informada" and (dias_do_periodo(c.get("duracao")) or 99) <= 19:
            c["_degrau"] = "Para começar ou aperfeiçoar"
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
        lat_pres = ordenar_laterais(lat_pres, laterais, areas, 4, a)
        lat_on = ordenar_laterais(lat_on, laterais, areas, 3, a)
        if not lat_pres and not lat_on:
            return ""
        onde_txt = f" em {e(cidade)}" if cidade else (f" {e(pl.em(estados[uf]))}" if uf in estados else "")
        # o bloco entra na escada com uma estrela no lugar do número (pedido do responsável, 24/12/2026: um «4» diria
        # que vem depois do curso técnico e um «+» parecia botão de abrir); logo depois da última etapa, a linha da
        # escada chega até a estrela, tracejada (estilo.css)
        out = ('<section class="degrau destacar">\n<h2><span class="degrau-num degrau-estrela" aria-hidden="true"></span> '
               f"Para se destacar na área</h2>\n<p>Cursos de outras áreas que ajudam quem trabalha com "
               f"{e(a.lower())}: {e(frase_dos_cartoes(lat_pres + lat_on, areas, laterais))}.</p>\n")
        if lat_pres:
            out += f"<h3>Presenciais{onde_txt}</h3>\n" + ul(item(c, hoje, uf) for c in lat_pres)
        if lat_on:
            out += "<h3>On-line, de qualquer lugar</h3>\n" + ul(item(c, hoje, "online") for c in lat_on)
        return out + "</section>\n"

    def bloco_online(a):
        todos_on = [c for c in online_area.get(a, []) if not janela.so_por_abrir(c, hoje)]
        v = melhores_online(todos_on)
        if not v:
            return ""
        mais = (f'<p><a href="{pagina_nacional(a)}">Ver todos os {len(todos_on)} cursos on-line de {e(a.lower())}</a></p>\n'
                if len(todos_on) > len(v) else "")
        return ("<h2 id=\"online\">Também dá para fazer de casa, on-line</h2>\n<p class=\"meta\">Precisa de internet. Confira na página "
                "do curso se funciona no celular.</p>\n" + ul(item(c, hoje, "online") for c in v) + mais)

    def gravar(ficheiro, titulo, descricao, conteudo):
        # a data da lista, como nas outras páginas (auditoria dos números, 26/12/2026: as páginas de área não tinham)
        conteudo += f'<p class="meta">Lista atualizada em {hoje[8:10]}/{hoje[5:7]}/{hoje[:4]}.</p>\n'
        pagina = montar(conteudo, html.escape(titulo), descricao, ficheiro)
        with open(os.path.join(docs, ficheiro), "w", encoding="utf-8") as fh:
            fh.write(pagina)
        gravados.append(ficheiro)

    nome_site = cfg["nome"]
    for a in sorted(ca.ASSUNTOS):
        eixo = eixo_de[a]
        pl.CIDADE_PAGINA = None
        for uf, nome_uf in estados.items():
            lista = por_area_uf.get((a, uf), [])
            titulo = f"Cursos gratuitos de {a.lower()} {pl.em(nome_uf)}"
            cab = (f"<h1>{e(titulo)}</h1>\n<p>{e(a)} faz parte do eixo {e(eixo)}, na organização dos cursos "
                   f"profissionais do MEC.</p>\n")
            breve = ""
            if len(lista) >= MIN_CIDADE:
                etapas, breve = bloco_degraus(lista, hoje, uf, agrupar_cidade=True, separar=True)
                corpo = aviso + f"<h2>Na sua área, {e(pl.em(nome_uf))}</h2>\n" + etapas
            elif lista:
                corpo = (f'<p class="aviso-area">{pl.em(nome_uf)[:1].upper() + pl.em(nome_uf)[1:]} há só {len(lista)} curso'
                         f'{"s" if len(lista) > 1 else ""} presencia{"is" if len(lista) > 1 else "l"} de {e(a.lower())} com inscrições '
                         f'abertas agora. Para completar, mostramos cursos on-line e de áreas que ajudam.</p>\n'
                         + f"<h2>Na sua área, {e(pl.em(nome_uf))}</h2>\n")
                etapas, breve = bloco_degraus(lista, hoje, uf, separar=True)
                corpo += etapas
            else:
                # curto, para o primeiro curso subir; a área e o estado já estão no título (pedido do responsável, 24/12/2026)
                corpo = '<p class="aviso-area">Não achamos cursos presenciais abertos agora.</p>\n'
            # com etapas: «Para se destacar» logo depois do curso técnico, depois o que dá para fazer agora e por
            # último o que ainda vai abrir (pedido do responsável, 25/12/2026)
            if lista:
                corpo += destacar(a, uf, "", {id(c) for c in lista}) + bloco_online(a) + breve
            else:
                corpo += bloco_online(a) + destacar(a, uf, "", set())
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
            pl.CIDADE_PAGINA = cidade
            if uf not in estados:
                continue
            lista = por_area_cid.get((a, uf, cidade), [])
            sigla = uf[3:]
            titulo = f"Cursos gratuitos de {a.lower()} em {cidade} ({sigla})"
            cab = (f"<h1>{e(titulo)}</h1>\n<p>{e(a)} faz parte do eixo {e(eixo)}, na organização dos cursos "
                   f"profissionais do MEC.</p>\n")
            area_uf = f"{PREFIXO}{pl.slug(a)}-{pl.slug(estados[uf])}.html"
            if len(lista) >= MIN_CIDADE:
                etapas, breve = bloco_degraus(lista, hoje, uf, separar=True)
                corpo = aviso + f"<h2>Na sua área, em {e(cidade)}</h2>\n" + etapas
            else:
                abertos = [c for c in lista if not janela.so_por_abrir(c, hoje)]
                agora = (f"há só {len(abertos)} curso{'s' if len(abertos) > 1 else ''} presencia"
                         f"{'is' if len(abertos) > 1 else 'l'} de {e(a.lower())} com inscrições abertas em {e(cidade)}"
                         if abertos else f"não há curso presencial de {e(a.lower())} com inscrições abertas em {e(cidade)}")
                corpo = (f'<p class="aviso-area">Neste momento {agora}. As inscrições abrem várias vezes por ano e esta '
                         f'página é atualizada todos os dias. Enquanto isso, veja os <a href="#online">cursos on-line</a>, '
                         f'os <a href="#perto">cursos em cidades perto</a> ou <a href="{area_uf}">{e(a.lower())} em todo o '
                         f'estado</a>.</p>\n')
                breve = ""
                if lista:
                    etapas, breve = bloco_degraus(lista, hoje, uf, separar=True)
                    corpo += f"<h2>Na sua área, em {e(cidade)}</h2>\n" + etapas
            if lista:
                corpo += destacar(a, uf, cidade, {id(c) for c in lista})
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
                    lugares = "regiões" if uf == "BR-DF" else "cidades"  # o DF não tem municípios (auditoria 26/12)
                    corpo += (f"<h2 id=\"perto\">Em outras {lugares} {e(pl.de(estados[uf]))}, da mais perto à mais longe</h2>\n"
                              f'<p class="meta">Distâncias em linha reta a partir de {e(cidade)}: o caminho de verdade, '
                              f'por estrada ou de barco, costuma ser maior.</p>\n'
                              + ul(item_longe(km, c2, cidade, c, hoje, uf) for km, c2, c in vista[:12]))
                    resto = vista[12:] + resto
                    if resto:
                        corpo += (f"<details><summary>Ver cidades mais longe ({len(resto)} cursos)</summary>\n"
                                  + ul(item_longe(km, c2, cidade, c, hoje, uf) for km, c2, c in resto[:40]) + "</details>\n")
            corpo += breve if lista else destacar(a, uf, cidade, set())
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
    pl.CIDADE_PAGINA = None
    inserir_nos_cursos(docs, ativos, areas, por_area_uf, online, estados, hoje, ca)
    # páginas nacionais de cada área: on-line para todo o Brasil e o caminho para os presenciais de cada estado
    # (pedido do responsável, 25/12/2026: «fecham o buraco de quem não tem curso perto»)
    def conta_uf(a2, uf2):
        return sum(1 for c in por_area_uf.get((a2, uf2), []) if not janela.so_por_abrir(c, hoje))

    def lista_estados(a2, ancora=""):
        cont = sorted(((conta_uf(a2, u), n, u) for u, n in estados.items()), key=lambda x: (-x[0], x[1]))
        def li(n_, nome_):
            return (f'<li><a href="{PREFIXO}{pl.slug(a2)}-{pl.slug(nome_)}.html">{e(nome_)}</a> '
                    f'<span>{n_} curso{"s" if n_ != 1 else ""}</span></li>\n')
        com = "".join(li(n_, nome_) for n_, nome_, _ in cont if n_)
        sem = "".join(f'<li><a href="{PREFIXO}{pl.slug(a2)}-{pl.slug(nome_)}.html">{e(nome_)}</a></li>\n'
                      for n_, nome_, _ in cont if not n_)
        out = f'<h2{ancora}>Presencial: escolha o seu estado</h2>\n'
        out += (f'<ul class="areas-lista">\n{com}</ul>\n' if com else
                f'<p class="meta">Nenhum curso presencial de {e(a2.lower())} aberto agora em nenhum estado.</p>\n')
        if sem:
            out += f'<details><summary>Estados sem curso presencial agora</summary>\n<ul class="areas-lista">\n{sem}</ul></details>\n'
        return out

    for a in sorted(ca.ASSUNTOS):
        on = [c for c in online_area.get(a, [])]
        abertos_on = [c for c in on if not janela.so_por_abrir(c, hoje)]
        corpo = (f'<p class="meta">Eixo {e(eixo_de[a])}, na organização dos cursos profissionais do MEC.</p>\n'
                 '<p class="aviso-area">Cursos on-line para fazer de qualquer lugar do Brasil. Precisa de internet; confira '
                 'na página do curso se funciona no celular. A ordem, do mais curto ao mais longo, é uma sugestão do '
                 'Estudar de Graça.</p>\n')
        if abertos_on:
            etapas, breve = bloco_degraus(on, hoje, "online", separar=True)
            corpo += f"<h2>On-line, de qualquer lugar ({len(abertos_on)})</h2>\n" + etapas
        else:
            breve = pl.secao_em_breve([c for c in on if janela.so_por_abrir(c, hoje)], "online")
            corpo += (f'<p>Nenhum curso on-line de {e(a.lower())} aberto agora. '
                      '<a href="#presencial">Veja os presenciais por estado</a>.</p>\n')
        corpo += destacar(a, None, "", set())
        corpo += lista_estados(a, ' id="presencial"') + breve
        corpo += ('<p class="nota-pagina"><a href="cursos-profissionalizantes-gratuitos.html">Todas as áreas profissionais</a> · '
                  '<a href="cursos-gratuitos-online.html">Todos os cursos on-line</a></p>\n')
        titulo = f"Cursos gratuitos de {a.lower()}: on-line e por estado"
        gravar(pagina_nacional(a), f"{titulo} | {nome_site}",
               f"Cursos gratuitos de {a.lower()} para fazer on-line de qualquer lugar do Brasil, do curso curto ao técnico, "
               "e os presenciais de cada estado.", f"<h1>{e(titulo)}</h1>\n" + corpo)

    # as 63 páginas antigas de tema entram nas regras novas (pedido do responsável, 25/12/2026: «não quero deixar
    # nada desatualizado e antigo para trás»): profissionalizantes viram o índice das áreas; informática, tecnologia
    # e empreendedorismo levam à área correspondente
    def indice_areas(uf2):
        cont = sorted(((conta_uf(a2, uf2) if uf2 else sum(conta_uf(a2, u) for u in estados), a2) for a2 in ca.ASSUNTOS),
                      key=lambda x: (-x[0], x[1]))
        def li(n_, a2):
            pag = f"{PREFIXO}{pl.slug(a2)}-{pl.slug(estados[uf2])}.html" if uf2 else pagina_nacional(a2)
            return f'<li><a href="{pag}">{e(a2)}</a> <span>{n_} curso{"s" if n_ != 1 else ""} presencia{"is" if n_ != 1 else "l"}</span></li>\n'
        com = "".join(li(n_, a2) for n_, a2 in cont if n_)
        sem = "".join(re.sub(r" <span>.*?</span>", "", li(n_, a2)) for n_, a2 in cont if not n_)
        out = ('<section class="por-area"><h2>Escolha a área profissional</h2>\n<p class="meta">Em cada área, os cursos '
               'em ordem, do curso curto ao técnico, com cursos on-line para completar.</p>\n'
               f'<ul class="areas-lista">\n{com}</ul>\n')
        if sem:
            out += (f'<details><summary>Áreas sem curso presencial agora ({len(sem.splitlines())})</summary>\n'
                    f'<ul class="areas-lista">\n{sem}</ul></details>\n')
        return out + "</section>\n"

    MARCA_LISTA = re.compile(r'<h2 class="so-leitor">Cursos com inscrições abertas</h2>\n<ul class="lista lista-estatica">.*?</ul>\n', re.S)
    for uf, nome_uf in estados.items():
        caminho = os.path.join(docs, f"cursos-profissionalizantes-gratuitos-{pl.slug(nome_uf)}.html")
        if os.path.exists(caminho):
            with open(caminho, encoding="utf-8") as f:
                t = f.read()
            t2 = MARCA_LISTA.sub(lambda m: indice_areas(uf), t, count=1)
            if t2 != t:
                with open(caminho, "w", encoding="utf-8") as f:
                    f.write(t2)
    caminho = os.path.join(docs, "cursos-profissionalizantes-gratuitos.html")
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            t = f.read()
        i0 = t.find("<h2>On-line, de qualquer lugar")
        i1 = t.find('<p class="nota-pagina">', i0)
        if i0 > 0 and i1 > i0:
            t = t[:i0] + indice_areas(None) + t[i1:]
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(t)
    REDIRECIONADAS.clear()
    destino_tema = {"informatica": "Informática básica e escritório digital", "tecnologia": "Programação, dados e sistemas",
                    "empreendedorismo": "Empreendedorismo e pequenos negócios"}
    url_site = (cfg.get("url") or "https://estudardegraca.com.br").rstrip("/") + "/"
    for tema, a in destino_tema.items():
        alvos = {f"cursos-gratuitos-de-{tema}.html": pagina_nacional(a)}
        for uf, nome_uf in estados.items():
            alvos[f"cursos-gratuitos-de-{tema}-{pl.slug(nome_uf)}.html"] = f"{PREFIXO}{pl.slug(a)}-{pl.slug(nome_uf)}.html"
        for antigo, novo in alvos.items():
            caminho = os.path.join(docs, antigo)
            if not os.path.exists(caminho) or not os.path.exists(os.path.join(docs, novo)):
                continue
            pagina = montar(f'<h1>Esta página mudou</h1>\n<p>Os cursos de {e(a.lower())} agora ficam em '
                            f'<a href="{novo}">{e(a)}</a>.</p>\n', html.escape(f"{a} | {nome_site}"),
                            f"Cursos gratuitos de {a.lower()}.", antigo)
            pagina = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url_site}{novo}">', pagina)
            pagina = pagina.replace("<head>", f'<head>\n<meta http-equiv="refresh" content="0; url={novo}">', 1)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(pagina)
            REDIRECIONADAS.append(antigo)
    print(f"Páginas nacionais de área: 32; páginas antigas de tema levadas às áreas: {len(REDIRECIONADAS)}.")
    inserir_nas_cidades(docs, por_area_cid, estados, hoje, ca)
    inserir_nos_estados(docs, por_area_uf, estados, hoje, ca)
    for c in ativos:
        c.pop("_degrau", None)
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
            # «presencial» junto do número (auditoria dos números, 26/12/2026: «53 cursos» não dizia que recorte era)
            return f'<li><a href="{pag}">{e(a)}</a> <span>{n} curso{"s presenciais" if n > 1 else " presencial"}</span></li>\n'
        vis = "".join(li(a, n) for a, n in areas_cid[:MOSTRAR_AREAS])
        resto = areas_cid[MOSTRAR_AREAS:]
        # cidade com o nome do estado (São Paulo, Rio de Janeiro): «na cidade de …», para não repetir o título da página do
        # estado (auditoria dos números, 26/12/2026)
        onde_cid = f"na cidade de {e(cidade)}" if cidade == estados.get(uf) else f"em {e(cidade)}"
        bloco = (f'<section class="por-area"><h2>Cursos por área profissional {onde_cid}</h2>\n'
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


def inserir_nos_estados(docs, por_area_uf, estados, hoje, ca):
    """O mesmo bloco «Cursos por área profissional» no topo de cada página de estado (pedido do responsável,
    25/12/2026; pesa uns 4 KB numa página de centenas). Cada área leva à página de área do estado ou, se ela não
    existir, à página nacional on-line da área."""
    feitas = 0
    for uf, nome_uf in estados.items():
        areas_uf = []
        for a in ca.ASSUNTOS:
            n = sum(1 for c in por_area_uf.get((a, uf), []) if not janela.so_por_abrir(c, hoje))
            if n:
                areas_uf.append((a, n))
        caminho = os.path.join(docs, f"{pl.PREFIXO}{pl.slug(nome_uf)}.html")
        if not areas_uf or not os.path.exists(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        texto = re.sub(r'<section class="por-area">.*?</section>\n', "", texto, flags=re.S)
        if MARCA_CIDADE not in texto and "</h1>" not in texto:
            continue
        areas_uf.sort(key=lambda x: (-x[1], x[0]))
        def li(a, n):
            pag = f"{PREFIXO}{pl.slug(a)}-{pl.slug(nome_uf)}.html"
            if not os.path.exists(os.path.join(docs, pag)):
                pag = f"{PREFIXO}{pl.slug(a)}-online.html"
            # «presencial» junto do número (auditoria dos números, 26/12/2026: «53 cursos» não dizia que recorte era)
            return f'<li><a href="{pag}">{e(a)}</a> <span>{n} curso{"s presenciais" if n > 1 else " presencial"}</span></li>\n'
        vis = "".join(li(a, n) for a, n in areas_uf[:MOSTRAR_AREAS])
        resto = areas_uf[MOSTRAR_AREAS:]
        bloco = (f'<section class="por-area"><h2>Cursos por área profissional {e(pl.em(nome_uf))}</h2>\n'
                 '<p class="meta">Em cada área, do curso curto ao técnico, com cursos on-line para completar.</p>\n'
                 f'<ul class="areas-lista">\n{vis}</ul>\n')
        if resto:
            bloco += (f'<details><summary>Ver mais {len(resto)} área{"s" if len(resto) > 1 else ""}</summary>\n'
                      f'<ul class="areas-lista">\n{"".join(li(a, n) for a, n in resto)}</ul></details>\n')
        bloco += "</section>\n"
        # logo depois do título (pedido do responsável, 26/12/2026): o parágrafo longo com as cidades empurrava o
        # bloco para baixo da primeira tela no celular
        if re.search(r"</h1>\s*", texto):
            texto = re.sub(r"(</h1>\s*)", lambda m: m.group(1) + bloco, texto, count=1)
        else:
            texto = texto.replace(MARCA_CIDADE, bloco + MARCA_CIDADE, 1)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
        feitas += 1
    print(f"Bloco de áreas nas páginas de estado: {feitas}.")


# «Depois deste curso» na página de cada curso (pedido do responsável, 25/12/2026). Com a lista vazia, vale para
# todos os cursos; com nomes de ficheiros, só para eles (prévia).
PREVIA_CURSOS = set()  # vazio: todos os cursos (o responsável aprovou levar a todos em 25/12/2026). A prévia de
# 10 páginas está no histórico do git; para voltar a ela, ponha os nomes dos ficheiros aqui.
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
    import familias_cursos as fc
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
        # cidades com turma aberta e com turma por abrir: a busca mostra o curso em todas elas
        todas_cidades = set(pl.cidades_do_curso(c, hoje) or []) | set(pl.cidades_futuras(c) or [])
        # 29/12/2026 (achado da auditoria): curso com turmas em várias cidades vai para a página do estado; a da primeira
        # cidade mandava quem procurou em Mogi Guaçu para a área de Taboão da Serra
        trilha = f"{PREFIXO}{pl.slug(a)}-{pl.slug(cid0)}-{uf[3:].lower()}.html" if cid0 and len(todas_cidades) == 1 else ""
        onde_trilha = f"em {cid0}"
        if not trilha or not os.path.exists(os.path.join(docs, trilha)):
            trilha, onde_trilha = f"{PREFIXO}{pl.slug(a)}-{pl.slug(estados[uf])}.html", pl.em(estados[uf])
        CAMINHOS[c["id"]] = (trilha, f"{a.lower()} {onde_trilha}")
        link = (f'<p class="depois-link"><a href="{trilha}">Ver todos os cursos de {e(a.lower())} {e(onde_trilha)}</a></p>\n')
        d = c.get("_degrau")
        centro = pl.coordenadas(uf, cid0) if cid0 else None

        def perto(x):
            """(km, cidade) da turma mais perto da cidade deste curso; None sem coordenadas."""
            cid = list(pl.cidades_do_curso(x, hoje) or pl.cidades_futuras(x) or [])
            if cid0 in cid:
                return 0, cid0
            dist = [(pl.distancia_km(centro, pos), c2) for c2 in cid for pos in [pl.coordenadas(uf, c2)] if pos]
            return min(dist) if dist else None

        def sugestao(x):
            pag = pl.FICHEIRO_CURSO.get(x.get("id"))
            cid = list(pl.cidades_do_curso(x, hoje) or pl.cidades_futuras(x) or [])
            onde = ("on-line" if pl.online_nacional(x) else
                    "em " + (cid0 if cid0 in cid else ", ".join(cid[:2])) if cid else "")
            # sempre com a distância (pedido do responsável, 25/12/2026)
            if centro and not pl.online_nacional(x) and cid0 not in cid:
                p_ = perto(x)
                if p_:
                    onde = pl.onde_e_distancia(p_[1], p_[0], cid0)
                    onde = onde[:1].lower() + onde[1:]
            partes = [re.sub(r"\s*\(.*$", "", x.get("entidade") or ""), (x.get("duracao") or "").strip(), onde]
            nome = f'<a href="{pag}">{e(x.get("titulo"))}</a>' if pag else e(x.get("titulo"))
            return f'<li>{nome}<span>{e(" · ".join(p for p in partes if p))}</span></li>'

        # «Para se destacar» em todos os cursos (pedido do responsável, 25/12/2026: não há razão para só o técnico ter)
        laterais = LATERAIS_POR_AREA.get(a, ([V, EMP, FIN, INF], ""))[0]
        lat = [x for x in online if set(assuntos_do(x, areas)) & set(laterais) and a not in assuntos_do(x, areas)
               and x.get("certificado") == "gratuito" and not janela.so_por_abrir(x, hoje)]
        lat = ordenar_laterais(lat, laterais, areas, 2, a)
        destaque = ('<div class="depois-passo destacar"><span class="degrau-num degrau-estrela" aria-hidden="true"></span>'
                    '<p class="depois-nome">Para se destacar</p><p class="meta">'
                    f'Para {e(frase_dos_cartoes(lat, areas, laterais))}. On-line, com certificado gratuito:</p>'
                    '<ul class="depois-lista">' + "".join(sugestao(x) for x in lat) + "</ul></div>") if lat else ""
        if d not in ORDEM_DEGRAUS:
            bloco = (f'<section class="depois-curso"><h2>Depois deste curso</h2>\n<p>Este curso é da área de '
                     f'{e(a.lower())}.</p>\n'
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
                                  + (f'<p class="meta">Curso curto pelo período informado; a carga horária não foi publicada.</p></div>'
                                     if num == "1" and ca.horas(c.get("duracao")) is None
                                     else f'<p class="meta">{e(sub)}, como este.</p></div>'))
                    continue
                if j == i + 1:
                    cls, rotulo = " proximo", "O próximo passo"
                elif j > i + 1:
                    rotulo = "Para ir além"  # «Para depois da …» soava como pré-requisito (auditoria do ChatGPT)
                else:
                    rotulo = "Para aperfeiçoar"
                vistos, cand = {chave(c)}, []
                todos = [x for x in por_area_uf.get((a, uf), []) if x.get("_degrau") == nome and x is not c
                         and not janela.so_por_abrir(x, hoje)]
                # mesma família de cursos pelo título (familias_cursos.py): a área do MEC é larga demais
                pres = [x for x in todos if sugestao_segura(x, a, areas, nome)
                        and fc.mesma_familia(c.get("titulo"), x.get("titulo"))]
                filtrados[0] += len(todos) - len(pres)
                # só até 150 km da cidade deste curso, do mais perto ao mais longe (pedido do responsável, 25/12/2026:
                # o «próximo passo» de um curso em Paranaguá levava a cidades a 270–460 km)
                if centro:
                    pres = [x for x in pres if (perto(x) or (9999,))[0] <= RAIO_VISTA]
                pres.sort(key=lambda x: ((perto(x) or (9999,))[0] if centro else cid0 not in (pl.cidades_do_curso(x, hoje) or []),
                                         pl.prazo_do_curso(x, hoje) or "9999"))
                for x in pres:
                    if chave(x) not in vistos:
                        vistos.add(chave(x))
                        cand.append(x)
                if cand:
                    # o lugar no título da etapa só quando todos os cartões mostrados são dessa cidade; senão, cada
                    # cartão diz a sua (auditoria do ChatGPT: «em Araranguá» com um cartão de outra cidade)
                    todos_na_cidade = cid0 and all(cid0 in (pl.cidades_do_curso(x, hoje) or []) for x in cand[:2])
                    txt = e(rotulo) + (f", em {e(cid0)}:" if todos_na_cidade else
                                       f", a até {RAIO_VISTA} km de {e(cid0)} (em linha reta; por estrada costuma ser mais):"
                                       if centro else ":")
                    extra = '<ul class="depois-lista">' + "".join(sugestao(x) for x in cand[:2]) + "</ul>"
                    if len(cand) > 2:
                        # 26/12/2026 (auditoria): «Ver os N» levava a uma página com mais cursos que N (sem os 150 km)
                        # revisão de 26/12/2026: os cartões vêm de até 150 km, e a página da cidade pode ter esta etapa
                        # vazia (22 links assim); só vai à página da cidade quando todos os cursos são dela
                        so_cidade = cid0 and all(cid0 in (pl.cidades_do_curso(x, hoje) or []) for x in cand)
                        alvo = trilha if so_cidade else f"{PREFIXO}{pl.slug(a)}-{pl.slug(estados[uf])}.html"
                        onde_alvo = f"de {cid0}" if so_cidade and alvo == trilha and "-" + uf[3:].lower() + ".html" in alvo else pl.de(estados[uf])
                        extra += (f'<p class="meta"><a href="{alvo}#etapa-{num}">Ver esta etapa na página da área '
                                  f'{e(onde_alvo)}</a></p>')
                else:
                    on = [x for x in online if sugestao_segura(x, a, areas, nome) and x.get("_degrau") == nome
                          and not janela.so_por_abrir(x, hoje) and not PUBLICO_PROPRIO.search(x.get("titulo") or "")
                          and chave(x) != chave(c) and fc.mesma_familia(c.get("titulo"), x.get("titulo"))][:2]
                    # sem «O próximo passo» antes de uma etapa vazia; «no estado de …» para não confundir com a capital
                    txt = (f"Nenhum curso presencial aberto nesta etapa a até {RAIO_VISTA} km de {e(cid0)} agora." if centro
                           else f"Nenhum curso presencial aberto nesta etapa no estado {e(pl.de(estados[uf]))} agora.")
                    if on:
                        txt += " On-line, de qualquer lugar:"
                        extra = '<ul class="depois-lista">' + "".join(sugestao(x) for x in on) + "</ul>"
                        extra += (f'<p class="meta"><a href="{pagina_nacional(a)}">Ver os cursos on-line de '
                                  f'{e(a.lower())}</a></p>')
                if extra:
                    cls += " com-cursos"
                    if nome == "Curso técnico":
                        extra += ('<p class="meta">Confira os requisitos de cada curso técnico: costumam pedir uma '
                                  'escolaridade mínima.</p>')
                passos.append(f'<div class="depois-passo{cls}"><span class="degrau-num">{num}</span><p class="depois-nome">'
                              f'{e(nome)}</p><p class="meta">{txt}</p>{extra}</div>')
            if destaque:
                passos.append(destaque)
            bloco = (f'<section class="depois-curso"><h2>Depois deste curso</h2>\n<p>Os cursos de '
                     f'{e(a.lower())}, do mais curto ao mais longo (uma sugestão do Estudar de Graça):</p>\n<div class="depois-escada">'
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
