"""Auditoria automática do site publicado (8/12/2026, pedido do responsável depois da auditoria do ChatGPT).

Corre depois de gerar o site, a cada publicação, e confere em docs/ as mesmas coisas que a auditoria externa achou:
1. curso da lista com data de inscrição já passada ou turma encerrada (janela.py);
2. página de curso aberto que diz «encerradas», ou que nenhuma outra página liga;
3. links internos quebrados (HTML, llms.txt e os links fixos de app.js);
4. título ou descrição que dizem «gratuito» num curso sem prova de gratuidade;
5. contagem escrita («eram N oportunidades presenciais») diferente do número de itens presenciais da lista;
6. números do dia diferentes entre llms.txt, resumo-busca.json e dados/cursos.json;
7. dados estruturados (JSON-LD) inválidos e data da página diferente da do sitemap;
8. palavras de Portugal nos textos que o próprio site escreve (modelos em site/ e scripts/);
9. títulos repetidos (só informa);
10. cartão com uma lista de cursos dentro, fora das exceções da M8 (12/12/2026).
Só avisa, nunca impede a publicação: grava estado/auditoria_site.json e, se houver problemas graves, abre uma
pendência em «Pendências para verificar» (a tarefa diária trata). Sem planilha (uso local), só imprime.
Uso: python3 auditar_site.py [pasta docs] [--sem-planilha]
"""
import collections
import datetime
import json
import os
import re
import sys

import janela

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
PT_PT = ["secção", "secções", "ficheiro", "telemóvel", "ecrã", "utilizador", "noutro", "noutra", "contacto", "registo ",
         "equipa ", "equipa,", "equipa.", "equipas", "palavra-passe", "descarregar", "até à ", "está a ", "estão a "]
# M8 (12/12/2026): cartões gerais com a lista de cursos dentro que continuam permitidos, cada um com o motivo.
ENTIDADES_CARTAO_GERAL = ["Fundação Bradesco"]  # catálogo por escola e lista de espera, sem turmas nem datas (10/12)
CARTAO_GERAL_PERMITIDO = {
    "C-6bd83298": "Fundação Paulistana: catálogo com pré-inscrição contínua, sem turmas nem datas (como a Fundação Bradesco)",
    "C-65877a6d": "Senac RJ (PROPAG): cartão único atualizado turma a turma pelo leitor senac_rj_navegador.py",
    "C-1fba6d23": "FADEX, Qualifica Piauí: 8 cursos em 28 cidades, mas o edital não diz que curso há em que cidade (as turmas ainda vão ser divulgadas)",
}

# M34 (21/12/2026, pedido do responsável): o botão leva direto ao portal de inscrição; a notícia oficial só fica quando
# não há onde se inscrever. Cada exceção com o motivo; ao abrir o portal, troca-se o destino e o curso sai daqui.
NOTICIA = re.compile(r"/(noticias?|news|imprensa|blog|materias?)(/|$)|^https?://(www\.)?agencia[a-z]*\.|/\d{4}/\d{2}/\d{2}/", re.I)
# Cursos cuja notícia da fonte foi conferida à mão (id: AAAA-MM-DD); ver o bloco «M34, complemento de 28/12/2026»
FONTE_CONFERIDA = {}

NOTICIA_SEM_PORTAL = {
    "C-ad0359ea": "Pré-vestibular da UEL: a página do processo de seleção do SEBEC (com os links de inscrição e o edital) fica em /noticias/",
    "C-1735b440": "IFB Gama: cotas por inscrição presencial e ampla concorrência por envio de documentos, sem portal",
    "C-17e33791": "EJA de Boa Vista: matrícula pelo aplicativo e por telefone",
    "C-b08e2ad1": "Catálogo da UVPR (Paraná): a notícia não dá o endereço do catálogo",
    "C-b61fd1c1": "EJA de Macapá: a 21/12/2026 o processo ainda não estava em escolapublica.ap.gov.br (agenda 28/12)",
    "C-63615286": "EJA do Acre: on-line só em Rio Branco e Cruzeiro do Sul, nos outros municípios é presencial",
    "C-eba6f1e5": "SEEDF: inscrições de 11 a 17/01/2027 «pelo site oficial da SEEDF», sem endereço na notícia (agenda 11/01)",
    "C-1447adf4": "EJA de Mauá: inscrição presencial nas escolas",
    "C-949769b1": "Técnico em Meio Ambiente (Volta Redonda): inscrição presencial na secretaria do colégio",
    "C-a9809ebc": "Conecta MOC (Montes Claros): inscrição presencial na Coordenadoria da Pessoa Idosa",
    "C-6906e86e": "IF Baiano Uruçuca: matrícula presencial ou por e-mail",
}


def ler(caminho):
    with open(caminho, encoding="utf-8", errors="ignore") as f:
        return f.read()


def auditar(docs):
    dia = janela.hoje()
    graves, avisos = collections.defaultdict(list), collections.defaultdict(list)
    dados = json.load(open(os.path.join(docs, "dados", "cursos.json"), encoding="utf-8"))["cursos"]
    paginas = {f: ler(os.path.join(docs, f)) for f in os.listdir(docs) if f.endswith(".html")}
    ficheiros = set(os.listdir(docs))

    # 1. cursos na lista com a janela de inscrição fechada
    for c in dados:
        est = janela.estado(c, dia)
        if est == "encerrado":
            graves["curso encerrado ainda na lista"].append(f"{c.get('id')} {c.get('titulo', '')[:60]}")
        elif est == "futuro" and not janela.so_por_abrir(c, dia):
            graves["curso só com inscrições por abrir mostrado como aberto"].append(f"{c.get('id')} {c.get('titulo', '')[:60]}")

    # aviso público que não é frase (9/12/2026: a coluna «Turmas abertas (cartão geral)» tinha sido renomeada para
    # «Aviso no site» e 7 cursos mostraram um número como aviso; a contagem M12 sumiu da página Números)
    for c in dados:
        av = str(c.get("aviso") or "").strip()
        if av and (len(av) < 20 or re.fullmatch(r"[\d.,\s]+", av)):
            graves["aviso no site que não é uma frase (coluna da planilha trocada?)"].append(f"{c.get('id')} «{av[:30]}»")
    # cartão geral com uma lista de cursos dentro (M8, 12/12/2026): cursos diferentes com a mesma inscrição entram
    # um a um e o site junta-os (agrupar, app.js). Só as exceções da M8 podem ser um cartão geral.
    for c in dados:
        if c.get("modalidade") != "presencial" or c.get("id") in CARTAO_GERAL_PERMITIDO \
                or any(e in (c.get("entidade") or "") for e in ENTIDADES_CARTAO_GERAL):
            continue
        texto = f"{c.get('titulo') or ''} {c.get('descricao') or ''}"
        n = [int(x) for x in re.findall(r"\b(\d{1,3})\s+cursos\b", texto, re.I)]
        # 15/12/2026: «(2 horas)», «(2h)» são a carga dos módulos de um só curso (Senar RS), não cursos diferentes
        # 22/12/2026: «(8h às 12h)», «(18h30 às 22h)» são horários (EJA do Sesc PE), também não contam
        itens = len(re.findall(r"\((?!\d+\s*h(?:oras?)?\s*\)|\d{1,2}h\d{0,2}\b)\d+(?:\s+vagas?)?(?:[^)]{0,30})\)", c.get("descricao") or ""))
        lista_titulo = re.search(r":([^:]*)$", c.get("titulo") or "")
        lista_desc = re.search(r"\bCursos?:\s*([^.]+)", c.get("descricao") or "")
        if (n and max(n) >= 3) or itens >= 4 or len(re.findall(r"Técnico em ", texto)) >= 3 \
                or (lista_titulo and lista_titulo.group(1).count(",") >= 3) \
                or (lista_desc and lista_desc.group(1).count(",") >= 3):
            graves["cartão com vários cursos dentro (M8: um curso por linha da planilha)"].append(f"{c.get('id')} {c.get('titulo', '')[:60]}")
    # título cortado na fonte (22/12/2026: «/ Peças Íntimas» do Senar MG, «/ INCLUSÃO DIGITAL - …» de Montes Claros)
    for c in dados:
        if re.match(r"^\W", c.get("titulo") or ""):
            graves["título começa por um sinal (nome cortado na fonte)"].append(f"{c.get('id')} {c.get('titulo', '')[:60]}")
    # M34: botão que leva a uma notícia quando há portal de inscrição
    for c in dados:
        u = c.get("url") or ""
        if NOTICIA.search(u) and not re.search(r"\.pdf($|[?#])", u, re.I) and c.get("id") not in NOTICIA_SEM_PORTAL:
            graves["botão leva a uma notícia (M34: ir direto ao portal de inscrição ou pôr em NOTICIA_SEM_PORTAL)"].append(
                f"{c.get('id')} {c.get('titulo', '')[:50]} → {u[:90]}")
    # M34, complemento de 28/12/2026: a notícia (link da fonte, por baixo do botão) tem de ser a do ciclo em vigor.
    # Cartão reaproveitado de um ciclo para o outro (aberto há 300 dias ou mais) ou com ano no título dois ou mais anos
    # à frente do ano da notícia: alguém tem de conferir se a notícia ainda é a atual. Depois de conferida, o curso
    # entra em FONTE_CONFERIDA com a data, e o aviso só volta 300 dias depois.
    for c in dados:
        u = str(c.get("fonte_url") or "")
        if not u.startswith("http"):
            continue
        base_dia = max(str(c.get("primeiro_visto") or "")[:10], FONTE_CONFERIDA.get(c.get("id"), ""))
        try:
            idade = (datetime.date.fromisoformat(dia) - datetime.date.fromisoformat(base_dia)).days
        except ValueError:
            idade = 0
        anos_url = [int(a) for a in re.findall(r"(?<!\d)(20[2-4]\d)(?!\d)", u)]
        ano_titulo = [int(a) for a in re.findall(r"(?<!\d)(20[2-4]\d)(?!\d)", c.get("titulo") or "")]
        if idade >= 300:
            graves["notícia da fonte pode ser de um ciclo anterior (cartão aberto há 300 dias ou mais; conferir e pôr "
                   "em FONTE_CONFERIDA, auditar_site.py)"].append(f"{c.get('id')} {c.get('titulo', '')[:50]} → {u[:90]}")
        elif anos_url and ano_titulo and max(anos_url) <= max(ano_titulo) - 2:
            graves["notícia da fonte com ano anterior ao do curso (M34: trocar o Link pela notícia do ciclo em vigor)"].append(
                f"{c.get('id')} {c.get('titulo', '')[:50]} → {u[:90]}")
    if not any(c.get("turmas_abertas") for c in dados):
        # 28/12/2026: o aviso dizia «coluna da planilha renomeada?», mas também aparece quando nenhuma contagem tem
        # menos de 7 dias (o site só mostra contagens recentes). Foi o caso: as contagens feitas à mão eram de 27/11 a
        # 19/12 e a única automática (Senac RJ) parou a 13/12, porque a página do Senac RJ passou a dizer «Nenhuma
        # turma disponível no momento» (o cartão está «Expirado», certo). O texto do aviso diz agora as duas causas.
        avisos["nenhum cartão geral com contagem de turmas dos últimos 7 dias (normal sem turmas abertas, ex.: Senac RJ "
               "em férias; se durar, ver a leitura do Chrome e o nome da coluna «Turmas abertas (cartão geral)»)"].append("cursos.json")

    # links de entrada de cada página
    entrada = collections.Counter()
    for f, t in paginas.items():
        for h in set(re.findall(r'href="(?:https://estudardegraca\.com\.br/)?([a-z0-9-]+\.html)', t)):
            if h != f:
                entrada[h] += 1
            if h not in ficheiros:
                graves["link interno quebrado"].append(f"{f} → {h}")

    # 2. página de cada curso aberto
    ids = {str(c.get("id", "")).lower(): c for c in dados}
    for f, t in paginas.items():
        m = re.search(r"-c-([0-9a-f]{8})\.html$", f)
        if not m or f"c-{m.group(1)}" not in ids:
            continue
        c = ids[f"c-{m.group(1)}"]
        if "inscrições deste curso estão encerradas" in t:
            graves["página de curso aberto diz «encerradas»"].append(f)
        if not entrada[f]:
            graves["página de curso aberto sem link de outra página"].append(f)
        # 4. «gratuito» sem prova
        if c.get("gratuidade_comprovada") is False:
            cab = t[:t.find("</head>")] if "</head>" in t else t[:3000]
            if re.search(r"curso gratuito", cab, re.I):
                graves["«gratuito» no título ou na descrição sem prova de gratuidade"].append(f)

    # 3. links fixos de app.js e do llms.txt
    for origem in ("app.js", "llms.txt"):
        caminho = os.path.join(docs, origem)
        if os.path.exists(caminho):
            for h in set(re.findall(r'(?:href="|\(|")(?:https://estudardegraca\.com\.br/)?([a-z0-9-]+\.html)', ler(caminho))):
                if h not in ficheiros and not h.startswith(("curso-", "cursos-gratuitos-")):
                    graves["link interno quebrado"].append(f"{origem} → {h}")

    # 5a. curso que ainda vai abrir dentro da lista principal de inscrições abertas (auditoria do ChatGPT de 22/12/2026:
    # 104 cursos «Por abrir» sem turmas em 548 itens de 78 páginas; a lista principal é a primeira «lista-estatica»)
    for f, t in paginas.items():
        lista = re.search(r'<ul class="lista lista-estatica">(.*?)</ul>', t, re.S)
        if lista and "Inscrições a partir de" in lista.group(1):
            graves["curso por abrir na lista de inscrições abertas"].append(f)

    # 5. contagem escrita × itens da lista
    for f, t in paginas.items():
        m = re.search(r"eram ([\d.]+) oportunidades? presencia(?:l|is)", t)
        if not m:
            continue
        lista = re.search(r'<ul class="lista lista-estatica">(.*?)</ul>', t, re.S)
        if not lista:
            continue
        itens = re.findall(r'<li class="curso">.*?</li>', lista.group(1), re.S)
        pres = sum(1 for i in itens if "On-line" not in i)
        n = int(m.group(1).replace(".", ""))
        m2 = re.search(r"eram [\d.]+ oportunidades? presencia(?:l|is) gratuitas? \([^)]*\) em ([\d.]+) cursos \(cada curso", t)
        if m2:  # páginas de estado: curso por cidade, com o número de cursos ao lado (12/12/2026)
            n = int(m2.group(1).replace(".", ""))
        if n != pres and "Ver todos" not in t and "ver a lista completa" not in t.lower():
            avisos["contagem escrita diferente dos itens presenciais"].append(f"{f}: texto {n}, lista {pres}")

    # 5b. cidade de curso presencial que o site não consegue localizar (9/12/2026, pedido do responsável): sem ponto,
    # o curso some do «perto de mim, até 50 km» (e do mapa, quando houver). Corrige-se em paginas_lugar.ALIASES_CIDADE
    # (grafia do IBGE ou distrito do município), conferindo na fonte, ou na própria planilha.
    import paginas_lugar
    for c in dados:
        local = c.get("local") or ""
        if c.get("so_futuro") or c.get("modalidade") == "online" or not local.startswith("BR-"):
            continue
        nomes = [c.get("cidade")] + [t.get("cidade") for t in c.get("turmas") or []] + \
                [u.get("municipio") for u in c.get("onde_inscrever") or [] if isinstance(u, dict)]
        for nome in paginas_lugar.separar_cidades([n for n in nomes if n]):
            if not paginas_lugar.coordenadas(local, nome):
                graves["cidade de curso sem localização"].append(f"{local[3:]} «{nome}» em {c.get('id')} {c.get('titulo', '')[:50]}")

    # 6. números do dia
    # Conta-se com a mesma regra da entrada da busca (construir_site._resumo_busca), para o dia em que o site foi
    # montado: desde 26/12/2026 os cursos «Por abrir» e as turmas fora da janela não contam como «inscrições abertas»,
    # e a contagem simples de cursos.json dava sempre um número maior (aviso falso, corrigido a 28/12/2026).
    abertos = sum(1 for c in dados if not c.get("so_futuro"))
    try:
        resumo_f = json.load(open(os.path.join(docs, "dados", "resumo-busca.json"), encoding="utf-8"))
    except (OSError, ValueError):
        resumo_f = {}
    resumo = resumo_f.get("cursos")
    montado = str(resumo_f.get("atualizado") or "")[:10] or dia
    import construir_site
    contado = construir_site._resumo_busca(dados, montado).get("cursos")
    llms = re.search(r": ([\d.]+) cursos e oficinas", ler(os.path.join(docs, "llms.txt"))) if "llms.txt" in ficheiros else None
    valores = {"cursos.json": contado, "resumo-busca.json": resumo, "llms.txt": int(llms.group(1).replace(".", "")) if llms else None}
    if len({v for v in valores.values() if v is not None}) > 1:
        graves["números do dia diferentes"].append(json.dumps(valores, ensure_ascii=False))
    for d_seg, r_seg in (resumo_f.get("dias") or {}).items():
        c_seg = construir_site._resumo_busca(dados, d_seg).get("cursos")
        if c_seg != r_seg.get("cursos"):
            graves["números do dia diferentes"].append(f"{d_seg}: cursos.json {c_seg}, resumo-busca.json {r_seg.get('cursos')}")

    # 7. JSON-LD e datas
    sitemap = dict(re.findall(r"<loc>https://estudardegraca\.com\.br/([^<]*)</loc><lastmod>([^<]+)</lastmod>",
                              ler(os.path.join(docs, "sitemap.xml")))) if "sitemap.xml" in ficheiros else {}
    for f, t in paginas.items():
        for bloco in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
            try:
                obj = json.loads(bloco.replace("<\\/", "</"))
            except ValueError:
                graves["JSON-LD inválido"].append(f)
                continue
            if isinstance(obj, dict) and obj.get("@type") == "WebPage":
                chave = "" if f == "index.html" else f
                if chave in sitemap and obj.get("dateModified") != sitemap[chave]:
                    avisos["data da página diferente da do sitemap"].append(f)

    # 8. palavras de Portugal nos textos que o próprio site escreve: páginas de lugar, tema, guia e fixas, sem os itens
    # de curso (o texto deles vem das instituições), e os textos de app.js
    def visivel(html_txt):
        html_txt = re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<li class=\"curso\">.*?</li>", " ", html_txt)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_txt))
    for f, t in paginas.items():
        if f.startswith("curso-"):
            continue
        texto = visivel(t).lower()
        for w in PT_PT:
            if w in texto:
                i = texto.find(w)
                avisos["palavra de Portugal num texto do site"].append(f"{f}: «{w.strip()}» em «…{texto[max(0, i - 40):i + 40]}…»")
    js = os.path.join(docs, "app.js")
    if os.path.exists(js):
        for frase in re.findall(r'"([^"\n]*[a-zà-ú][^"\n]* [^"\n]*)"', ler(js)):
            for w in PT_PT:
                if w in frase.lower():
                    avisos["palavra de Portugal num texto do site"].append(f"app.js: «{w.strip()}» em «{frase[:70]}»")

    # 9. títulos repetidos
    titulos = collections.defaultdict(list)
    for f, t in paginas.items():
        m = re.search(r"<title>(.*?)</title>", t, re.S)
        if m:
            titulos[m.group(1).strip()].append(f)
    repetidos = {k: v for k, v in titulos.items() if len(v) > 1}
    if repetidos:
        avisos["títulos repetidos"].append(f"{len(repetidos)} títulos em {sum(len(v) for v in repetidos.values())} páginas")

    return {"data": dia, "paginas": len(paginas), "cursos_abertos": abertos,
            "graves": {k: sorted(set(v)) for k, v in graves.items()},
            "avisos": {k: sorted(set(v)) for k, v in avisos.items()}}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    docs = args[0] if args else os.path.join(RAIZ, "docs")
    r = auditar(docs)
    print(f"Auditoria do site ({r['data']}): {r['paginas']} páginas, {r['cursos_abertos']} cursos abertos.")
    for tipo in ("graves", "avisos"):
        for k, v in r[tipo].items():
            print(f"  {'GRAVE' if tipo == 'graves' else 'aviso'}: {k}: {len(v)}")
            for x in v[:5]:
                print(f"      {x}")
    if not r["graves"] and not r["avisos"]:
        print("  Nenhum problema.")
    with open(os.path.join(RAIZ, "estado", "auditoria_site.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    if r["graves"] and "--sem-planilha" not in sys.argv:
        try:
            from base import Base, registar_pendencia
            resumo = "; ".join(f"{k}: {len(v)}" for k, v in r["graves"].items())
            registar_pendencia(Base(), f"Auditoria automática do site: {resumo}"[:500],
                               "Ver estado/auditoria_site.json no repositório (lista completa) e corrigir a causa no script.",
                               "https://github.com/toolsforlab-glitch/social-project/blob/main/estado/auditoria_site.json",
                               origem="auditar_site.py")
        except Exception as e:  # noqa: BLE001
            print(f"  ! pendência não registada ({e})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
