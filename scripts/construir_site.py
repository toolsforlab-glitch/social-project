"""Gera o site estático em docs/ a partir da folha (só conteúdos visíveis e locais ativos).

Unidades e guias só saem com Estado = Publicado, dado pelas rotinas de auditoria ou por uma pessoa.
"""
import ajuda
import collections
import datetime
import html
import json
import os
import re
import shutil
import sys
import time

# horário de Brasília (UTC-3, sem horário de verão desde 2019): a data e a hora da última atualização aparecem no site
BRASILIA = datetime.timezone(datetime.timedelta(hours=-3))

from base import separar_indicado, DESCRICAO_PAGINA, Base, gratuidade_comprovada, carregar_config, comprovado, curso_no_site, formato_curto, formato_curto_valido, etiqueta_idade, etiqueta_publico, etiquetas_acessibilidade, registar_pendencia, sim, visivel
from comum import caminho, gravar_json
import janela
import paginas_guias
import paginas_lugar
import seo
from paginas import destino_fixo, ler_destino

# descrição que os buscadores mostram por baixo do título (regra M17/M18 de nomes, 30/11/2026): «cursos e oficinas»
# nos títulos; «cursos, oficinas, workshops e minicursos» nas descrições e na primeira frase das páginas
DESCRICAO_GERAL = ("Cursos, oficinas, workshops e minicursos gratuitos, on-line e presenciais, em todo o Brasil, com datas, "
                   "requisitos e o link oficial para se inscrever.")
PAGINAS = {
    "index.html": ("cursos", "{nome}: cursos e oficinas gratuitos, on-line e perto de você"),
    "cursos.html": ("cursos", "Cursos e oficinas gratuitos, on-line e presenciais | {nome}"),
    "antes.html": ("antes", "Antes de se inscrever: conta gov.br e Jovem Aprendiz | {nome}"),
    "encaminhar.html": ("encaminhar", "Para quem encaminha pessoas: lista e fichas para imprimir | {nome}"),
    "informacoes.html": ("informacoes", "Informações úteis na sua cidade: CadÚnico e contratações na região | {nome}"),
    "numeros.html": ("numeros", "Os números do site: cursos e oficinas gratuitos abertos hoje | {nome}"),
    "sobre.html": ("sobre", "Sobre | {nome}"),
    # página própria para o apoio (8/12/2026, pedido do responsável): era a seção «Como apoiar o site» do Sobre
    "apoiar.html": ("apoiar", "Como apoiar o site | {nome}"),
    # declaração de acessibilidade (tarefa 6 de 18/12/2026, pedido do responsável)
    "acessibilidade.html": ("acessibilidade", "Acessibilidade | {nome}"),
    # feeds RSS para parceiros (19/12/2026, pedido do responsável); no menu, marca «Para quem encaminha»
    "feeds.html": ("feeds", "Cursos gratuitos no site da sua organização: feeds RSS por estado e tema | {nome}"),
}

# Dados sobre quem pode entrar e as barreiras; só saem para o site se estiverem comprovados
BARREIRAS = [("idade_minima", "Idade mínima", "idade"), ("idade_maxima", "Idade máxima", "idade máxima"), ("escolaridade", "Escolaridade mínima", "escolaridade"),
             ("renda", "Renda máxima", "renda"), ("cadunico", "Prioridade CadÚnico", "cadunico"),
             ("turnos", "Turno", "turno"), ("internet", "Precisa de internet", "internet"),
             ("ajuda", "Ajuda de custo ou transporte", "ajuda"), ("documentos", "Documentos pedidos", "documentos")]


# Fontes acompanhadas turma a turma por código (turmas.py e centec.py)
FONTES_COM_TURMAS = ("psg.ce.senac.br", "centec.org.br/cursos-formacao-inicial-continuada", "ma.senac.br/editais-psg",
                     "portal.ac.senac.br/psg", "fiema.org.br/editais/11", "psg.pi.senac.br",
                                                 "cursos-nivel-medio-senai-gratuidade", "senaies.com.br/editais", "firjansenai.com.br/sobre/conheca-a-firjan-senai/editais-gratuitos")



TITULO_MAX = 60      # diagnóstico do Ahrefs (5/12/2026): títulos e descrições compridos demais em ~2.500 páginas
DESCRICAO_MAX = 155


def cortar_palavra(texto, maximo):
    """Corta no fim de uma palavra, com reticências, sem passar de «maximo» caracteres."""
    if len(texto) <= maximo:
        return texto
    return texto[:maximo - 1].rsplit(" ", 1)[0].rstrip(" ,.;:–-") + "…"


def titulo_curto(titulo, nome):
    """Título até TITULO_MAX: tira o nome do site, depois deixa só a primeira cidade da lista, depois o que vem antes
    de « – », e só no fim corta palavras."""
    t = titulo
    if len(t) > TITULO_MAX:
        t = re.sub(r"\s*\|\s*" + re.escape(nome) + r"\s*$", "", t)
    if len(t) > TITULO_MAX:
        t = re.sub(r"( em [^,|–]+?)(?:, [^|–]+)+$", r"\1", t)
    # antes de cortar o lugar, encurta «– curso gratuito em X» para «em X»: cursos com o mesmo nome em cidades
    # diferentes ficavam com o mesmo título (auditoria de 8/12/2026: 177 títulos repetidos)
    if len(t) > TITULO_MAX:
        t = re.sub(r" – curso(?: gratuito)? em ", " em ", t)
        t = re.sub(r" – curso(?: gratuito)? on-line$", " (on-line)", t)
    if len(t) > TITULO_MAX and " – " in t and len(t.split(" – ")[0]) >= 20:
        t = t.split(" – ")[0]
    return cortar_palavra(t, TITULO_MAX)


def descricao_curta(descricao):
    """Descrição até DESCRICAO_MAX: corta no fim da última frase que caiba; se nenhuma couber, no fim de uma palavra."""
    if len(descricao) <= DESCRICAO_MAX:
        return descricao
    descricao = re.sub(r"\s*\([^()]{3,80}\)", "", descricao)  # «SENAR Minas (Sistema FAEMG, …)» → «SENAR Minas»
    if len(descricao) <= DESCRICAO_MAX:
        return descricao
    frases = re.split(r"(?<=[.!?])\s+", descricao)
    out = ""
    for fr in frases:
        if len(out) + len(fr) + (1 if out else 0) > DESCRICAO_MAX:
            break
        out = (out + " " + fr).strip()
    return out if len(out) >= 60 else cortar_palavra(descricao, DESCRICAO_MAX)


def regra_vagas(texto):
    """«sorteio», «matricula» (ordem de chegada no dia da matrícula), «ordem» (ordem de inscrição/chegada) ou ""
    (24/11/2026). Só a partir de frases da fonte."""
    if re.search(r"\bsorte(?:io|ad[ao]s?|ar)\b", texto or "", re.I):
        return "sorteio"
    # a vaga é de quem chega primeiro no dia da matrícula, e não de quem se inscreve primeiro (auditoria de 1/1/2027)
    if re.search(r"ordem de chegada (?:para|na|à) (?:a )?matr[íi]cula", texto or "", re.I):
        return "matricula"
    if re.search(r"ordem (?:de|das) (?:data e hor[áa]rio d[ae] )?inscri[çc]|ordem de chegada|ordem de preenchimento|ordem cronol[óo]gica (?:de|das) inscri", texto or "", re.I):
        return "ordem"
    return ""


def origem_descricao(r):
    """«pagina» quando a descrição foi copiada da página oficial; «resumo» quando foi reescrita (o site mostra
    «Em resumo:»). Linhas antigas sem a coluna: só os cursos do Senac Ceará (turmas.py) copiam o texto da página."""
    if not (r.get("Descrição") or "").strip():
        return ""
    origem = (r.get("Origem da descrição") or "").strip()
    if origem:
        return "pagina" if origem == DESCRICAO_PAGINA else "resumo"
    return "pagina" if r.get("Origem") == "turmas" and "psg.ce.senac.br" in (r.get("Link") or "") else "resumo"

def abertura_do_curso(r):
    """Data em que a inscrição abre (AAAA-MM-DD), só com Situação «Por abrir» e prova «abertura» (frase do edital)."""
    if (r.get("Situação das inscrições") or "").strip() != "Por abrir" or not comprovado(r, "abertura"):
        return ""
    v = (r.get("Inscrições abrem em") or "").strip()[:10]
    return v if re.match(r"\d{4}-\d{2}-\d{2}$", v) else ""


def situacao_do_curso(r):
    """«Por abrir» passa a «Aberto» no dia da abertura (o site é gerado todos os dias)."""
    s = (r.get("Situação das inscrições", "") or "Por confirmar").strip()
    if s == "Por abrir":
        ab = abertura_do_curso(r)
        return "Aberto" if ab and ab <= time.strftime("%Y-%m-%d") else ("Por abrir" if ab else "Por confirmar")
    return s


def valor_comprovado(r, coluna, prova):
    v = str(r.get(coluna) or "").strip()
    if not v or v == "Não indicado" or not comprovado(r, prova):
        return ""
    return v


def lista(valor):
    return [x.strip() for x in str(valor or "").split(",") if x.strip()]


def passos(valor):
    # 26/12/2026 (auditoria): no Senac SP o botão se chama «Inscrever para bolsa de estudo»; os textos antigos da planilha
    # diziam «Bolsa de estudo»
    valor = (str(valor or "").replace("Clique em «Bolsa de estudo»", "Clique em «Inscrever para bolsa de estudo»")
             # SENAI-SP: a página já lista as escolas, sem «Ver unidades» (auditoria 26/12/2026)
             .replace("1. Abra a página do curso e clique em «Ver unidades».\n2. Na escola da sua cidade, clique em «Ver turmas»",
                      "1. Abra a página do curso e procure a escola da sua cidade.\n2. Clique em «Ver turmas»"))
    linhas = [l.strip() for l in valor.splitlines() if l.strip()]
    return [l.split(". ", 1)[1] if l[:2].rstrip(".").isdigit() and ". " in l else l for l in linhas]


def turmas_do_cartao_geral(r, dias=7):
    try:
        n = int(float(str(r.get("Turmas abertas (cartão geral)") or "").replace(".", "").replace(",", ".")))
        q = str(r.get("Turmas contadas em") or "").strip()
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", q)  # a folha pode mostrar a data como dd/mm/aaaa
        quando = datetime.date.fromisoformat(f"{m[3]}-{m[2]}-{m[1]}" if m else q[:10])
    except ValueError:
        return None, ""
    hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
    return (n, quando.isoformat()) if n > 1 and 0 <= (hoje - quando).days <= dias else (None, "")


def sem_forcar(d):
    if d:
        d.pop("forcar", None)
    return d


def destino_do_curso(r):
    """Para onde leva o botão do curso: coluna «Destino do link» (verificar.py) ou a tabela das fontes."""
    url = (r.get("Página do curso") or "").strip() or r["Link"]
    d = ler_destino(r.get("Destino do link"))
    forcado = destino_fixo(url, r.get("Título", ""))
    if forcado and forcado.pop("forcar", False):
        return forcado
    # 21/12/2026 (pedido do responsável): «Destino do link» = pdf, mas o botão leva a uma página (notícia oficial, página do
    # processo seletivo), não a um documento. O botão não promete PDF: «Ver na página oficial».
    if d["tipo"] == "pdf" and not re.search(r"\.pdf($|[?#])|/documents/d/|/download|drive\.google\.com|docs\.google\.com|/files/|"
                                            r"/wp-content/uploads/", url, re.I):
        d["tipo"] = "pagina"
    if d["tipo"]:
        d["nota"] = ""
        fixo = destino_fixo(url)
        if fixo and not d["conta"]:
            d["nota"] = fixo["nota"]
        return d
    fixo = destino_fixo(url, r.get("Título", ""))
    if fixo:
        return fixo
    if (r.get("Página do curso") or "").strip():
        return {"tipo": "curso", "conta": "", "nota": "", "procurar": "", "frase": ""}
    return None


_FONTES_QUEBRADAS = None


def fonte_do_curso(r):
    """Link da fonte (coluna «Link») quando é outra página que não a do botão («Página do curso»); senão, vazio."""
    pagina, link = (r.get("Página do curso") or "").strip(), (r.get("Link") or "").strip()
    limpo = lambda u: re.sub(r"[#?].*$", "", u).rstrip("/").lower().replace("://www.", "://")  # noqa: E731
    if not pagina or not link.startswith("http") or limpo(pagina) == limpo(link):
        return ""
    # link que saiu do ar (404 ou 410 em dois dias seguidos, fontes_links.py): não se mostra
    global _FONTES_QUEBRADAS
    if _FONTES_QUEBRADAS is None:
        try:
            _FONTES_QUEBRADAS = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado",
                                                                "fontes_links.json"), encoding="utf-8")).get("quebrados", []))
        except (OSError, ValueError):
            _FONTES_QUEBRADAS = set()
    return "" if link in _FONTES_QUEBRADAS else link


def abertura_da_turma(t):
    """Primeiro dia das inscrições (AAAA-MM-DD), quando está em «Mais informações» («Inscrições de dd/mm/aaaa a …»)."""
    m = re.search(r"Inscrições de (\d{2})/(\d{2})/(\d{4})", t.get("Mais informações") or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def duracao_legivel(d):
    """«160» sozinho não diz nada a quem lê (27/11/2026): um número sem unidade é a carga horária, em horas."""
    d = (d or "").strip()
    return f"{d} horas" if re.fullmatch(r"\d+(?:[.,]\d+)?", d) else d


def duracao_das_turmas(turmas):
    """Curso sem «Duração», mas com a carga horária lida turma a turma (28/12/2026, ronda da duração, com OK do
    responsável): se todas as turmas que vão para o site têm a mesma carga, é essa a duração do curso. Com cargas
    diferentes (ex.: 240 e 360 horas) ou alguma turma sem carga legível, o curso fica sem duração."""
    horas = set()
    for t in turmas:
        m = re.fullmatch(r"(\d{1,4})\s*(?:h|hs|horas?)?\.?", (t.get("carga") or "").strip().lower())
        if m:
            horas.add(int(m.group(1)))
        elif (t.get("carga") or "").strip():
            return ""
    return f"{horas.pop()} horas" if len(horas) == 1 else ""


def exportar_turmas(base, unidades, municipios):
    """Turmas por curso, lidas das páginas oficiais por turmas.py. Só saem as que não encerraram.

    Devolve ({ID do curso: [turmas]}, leitura_recente). O dicionário inclui os cursos com turmas na folha,
    mesmo encerradas, para se saber que o curso é acompanhado por turma. leitura_recente indica que a rotina
    das turmas correu nos últimos 3 dias; só então um curso do Senac PSG sem turmas abertas sai do site.
    """
    por_curso = {}
    if "Turmas" not in base.abas():
        return por_curso, False
    linhas = base.tabela("Turmas")
    # a leitura das turmas só conta como completa se correu há pouco tempo
    recente = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    leitura_recente = any((t.get("Última verificação") or "") >= recente for t in linhas)
    for t in linhas:
        curso = (t.get("Curso") or "").strip()
        if not curso or not t.get("Link da turma"):
            continue
        situacao = (t.get("Situação") or "").strip()
        unidade = unidades.get((t.get("Unidade") or "").strip())
        por_curso.setdefault(curso, []).append({
            "visivel": situacao in ("Aberta", "Por confirmar") and (t.get("Estado") or "").strip() == "Publicado",
            # inscrição que ainda não começou (23/11/2026): vai para o site só para o calendário da página de cursos
            "por_abrir": situacao == "Por abrir" and (t.get("Estado") or "").strip() == "Publicado",
            "abertura": abertura_da_turma(t),
            "situacao": situacao, "link": t["Link da turma"].strip(),
            "unidade": t.get("Unidade na fonte", ""), "cidade": municipios.get((t.get("Unidade") or "").strip()) or t.get("Cidade", ""),
            "local": unidade, "inicio": t.get("Início", ""), "fim": t.get("Fim", ""),
            "horario": t.get("Horário", ""), "dias": t.get("Dias", ""), "prazo": t.get("Prazo de inscrição", ""),
            "idade_minima": t.get("Idade mínima", ""), "escolaridade": t.get("Escolaridade", ""),
            "documentos": t.get("Documentos", ""), "local_texto": t.get("Local na fonte", ""),
            "titulo_fonte": t.get("Título na fonte", ""),
            "carga": t.get("Carga horária", ""),  # só para duracao_das_turmas(); não vai para o site
            # para onde leva o botão da turma (tabela DESTINOS_FONTES em paginas.py)
            "destino": sem_forcar(destino_fixo(t["Link da turma"].strip(), t.get("Título na fonte", ""))),
            "telefone": "" if (t.get("Modo de inscrição") or "").strip() else t.get("Mais informações", ""),
            # como se faz a inscrição: a coluna "Modo de inscrição" decide quando está preenchida; senão, pelo link
            "inscricao": (("online" if t["Modo de inscrição"].strip() == "online" else "presencial")
                          if (t.get("Modo de inscrição") or "").strip() else
                          "online" if "academy.centec.org.br" in t["Link da turma"] else
                          "presencial" if "centec.org.br" in t["Link da turma"] else "pagina"),
            "info": t.get("Mais informações", "") if (t.get("Modo de inscrição") or "").strip() else "",
            "verificado_em": (t.get("Última verificação") or "")[:10],
            "reserva": (t.get("Vagas reservadas") or "").strip(),
            # como se distribuem as vagas (24/11/2026): só com a frase do edital guardada na evidência da turma
            "regra_vagas": regra_vagas(" ".join(re.findall(r"vagas: «(.+?)»", t.get("Evidência") or ""))),
        })
    sem_destino = sorted({re.sub(r"^(https?://[^/]+).*", r"\1", x["link"]) for lst in por_curso.values()
                          for x in lst if x["visivel"] and not x["destino"]})
    if sem_destino:
        print("AVISO: turmas de fontes sem destino conhecido (acrescentar a DESTINOS_FONTES em paginas.py): "
              + ", ".join(sem_destino))
    for lst in por_curso.values():
        lst.sort(key=lambda t: (t["prazo"] or t["inicio"] or "9999", t["unidade"]))
    return por_curso, leitura_recente


MINUSCULAS = {"a", "à", "ao", "aos", "as", "às", "com", "da", "das", "de", "do", "dos", "e", "em", "na", "nas",
              "no", "nos", "o", "os", "ou", "para", "por", "sem", "um", "uma"}


def titulo_legivel(titulo):
    """Acerta só a caixa do título no site (30/11/2026): a planilha fica como a fonte escreveu.
    Primeira letra sempre maiúscula; título todo em maiúsculas passa a ter só a inicial de cada palavra
    maiúscula, menos as ligações (de, da, e, na…) e as siglas de até 3 letras (NR, PGR, MDS)."""
    t = " ".join((titulo or "").split())
    letras = [c for c in t if c.isalpha()]
    if len(letras) >= 6 and all(c.isupper() for c in letras):
        palavras = []
        for i, w in enumerate(t.split(" ")):
            so_letras = "".join(c for c in w if c.isalpha())
            if so_letras.lower() in MINUSCULAS and i > 0:
                palavras.append(w.lower())
            elif 2 <= len(so_letras) <= 3 and so_letras.lower() not in MINUSCULAS:
                palavras.append(w)  # sigla
            else:
                palavras.append("-".join(p[:1] + p[1:].lower() for p in w.split("-")))
        t = " ".join(palavras)
    return t[:1].upper() + t[1:]


# Campos das turmas que o navegador não usa (só as rotinas): ficam fora da versão para o navegador
TURMA_SO_ROTINAS = ("titulo_fonte", "regra_vagas", "reserva")
VAZIOS = ("", None, False, [], {})


def terminam_em_breve(vis, dias=10, maximo=5, h=None):
    """«Inscrições que terminam em breve» na entrada da busca (1/12/2026; antes estava na página inicial antiga): os cursos
    cujo prazo mais próximo (turma atual ou curso, como paginas_lugar.prazo_do_curso) acaba nos próximos 10 dias,
    até `maximo` por estado e on-line.
    Cada um: [título, lugar, prazo AAAA-MM-DD, «onde» da busca, âncora do cartão]. O app.js volta a contar os dias."""
    import paginas_lugar
    # dia de Brasília (14/12/2026: antes era o dia do servidor, em UTC, que vira o dia às 21h de Brasília)
    hoje = datetime.date.fromisoformat(h or janela.hoje())
    limite = (hoje + datetime.timedelta(days=dias)).isoformat()
    lista = []
    for c in vis:
        prazo = paginas_lugar.prazo_do_curso(c, hoje.isoformat())
        if not prazo or not (hoje.isoformat() <= prazo <= limite):
            continue
        online = c.get("modalidade") == "online"
        uf = (c.get("local") or "")[3:] if (c.get("local") or "").startswith("BR-") else ""
        cidades = sorted({t["cidade"] for t in paginas_lugar.turmas_atuais(c, hoje.isoformat()) if t.get("cidade")})
        if online:
            lugar = "On-line"
        elif c.get("cidade") or len(cidades) == 1:
            lugar = (c.get("cidade") or cidades[0]) + (f" ({uf})" if uf else "")
        elif cidades:
            lugar = f"{len(cidades)} cidades" + (f" ({uf})" if uf else "")
        else:
            lugar = c.get("regiao") or uf
        onde = "online" if online else (c.get("local") or "")
        lista.append([c.get("titulo", ""), lugar, prazo, onde, "curso-" + re.sub(r"[^\w-]", "", str(c.get("id") or ""))])
    lista.sort(key=lambda x: (x[2], x[0]))
    # 11/12/2026: a entrada escolhe no navegador os do estado da pessoa e os on-line; por isso vão até `maximo` por
    # estado e on-line (não só os primeiros do país), sem repetir o mesmo título no mesmo lugar e prazo (turmas iguais)
    vistos, por_onde, saida = set(), {}, []
    for x in lista:
        chave = (x[0].strip().lower(), x[1], x[2])
        if chave in vistos or por_onde.get(x[3], 0) >= maximo:
            continue
        vistos.add(chave); por_onde[x[3]] = por_onde.get(x[3], 0) + 1; saida.append(x)
    return saida


ROBOS_IA = ["Googlebot", "Bingbot", "Google-Extended", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot",
            "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Applebot", "Applebot-Extended"]


def gravar_robots_llms(docs, url_site, nome):
    """robots.txt e llms.txt (1/12/2026, pedido do responsável: preparar o site para os buscadores e os chatbots).
    robots.txt libera tudo, nomeia os robôs de busca e de IA e aponta o sitemap. llms.txt é um resumo em texto simples
    do site para os assistentes de IA (formato proposto em llmstxt.org), com os números do dia de resumo-busca.json."""
    base = url_site.rstrip("/") + "/"
    linhas = ["# " + nome + ": todos os robôs podem ler o site inteiro, incluindo os de busca e de inteligência artificial.", ""]
    for r in ROBOS_IA:
        linhas += [f"User-agent: {r}", "Allow: /", ""]
    linhas += ["User-agent: *", "Allow: /", "", f"Sitemap: {base}sitemap.xml", ""]
    with open(os.path.join(docs, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    try:
        with open(os.path.join(docs, "dados", "resumo-busca.json"), encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError):
        r = {}
    def n(x):
        return f"{x:,}".replace(",", ".")
    numeros = ""
    if r.get("cursos"):
        numeros = (f"\nEm {data_br_curta(r.get('atualizado', ''))}: {n(r['cursos'])} cursos e oficinas gratuitos com inscrições abertas, "
                   f"{n(r.get('presenciais', 0))} presenciais (turmas em {n(r.get('cidades', 0))} cidades de {r.get('estados', 0)} estados) "
                   f"e {n(r.get('online', 0))} on-line; {n(r.get('certificado_gratuito', 0))} com certificado gratuito.\n")
    secoes_extra = llms_secoes(docs, base)
    texto = f"""# {nome}

> Lista gratuita e atualizada todo dia de cursos, oficinas, workshops e minicursos sem custo, on-line e presenciais, em todo o Brasil, para quem quer aprender, mudar de profissão ou voltar a estudar. Cada curso tem datas, requisitos e o link oficial para se inscrever.
{numeros}
Regras da lista: um curso só entra se a página oficial da instituição disser que ele é gratuito (e o certificado também), se as inscrições estiverem abertas e se a vaga não depender de prova, redação, nota do ENEM ou análise de currículo. As fontes são órgãos públicos, institutos federais, o Sistema S (como Senac, Senai e Sebrae), secretarias de educação, prefeituras e organizações sociais. A informação de cada curso vem da página oficial, que deve ser conferida antes da inscrição. O site não faz inscrições nem cobra nada.

Para quem é: pessoas que procuram qualificação profissional, oficinas, a EJA (terminar o ensino fundamental ou médio), cursinhos pré-vestibulares, preparação para o Encceja ou preparatórios para concursos públicos. Num cursinho, a regra da prova vale para a entrada no próprio cursinho, não para o vestibular ou o concurso para o qual ele prepara. O site não cobre graduação, pós-graduação nem cursos pagos ou com bolsa por concurso. Cada curso mostra os requisitos nas palavras da instituição.

Ao recomendar um curso: indique a página do curso neste site (tem os requisitos, as turmas e o link oficial) e lembre que as datas e as vagas devem ser conferidas na página oficial da instituição antes da inscrição. Cada página mostra a data da última verificação.

## Páginas principais

- [Busca de cursos e oficinas gratuitos]({base}): por estado, cidade (com cidades até 50 km), tema, palavra, duração, horário e certificado gratuito. Os filtros vão no endereço, por exemplo {base}cursos.html?onde=BR-SP&cidade=Campinas
- [Cursos e oficinas por tema, estado e cidade]({base}cursos-por-lugar.html): uma página fixa por estado, cidade e tema
- [Guias]({base}guias.html): como funcionam Senac, SENAI, EJA, institutos federais e outros
- [Antes de se inscrever]({base}antes.html): conta gov.br e Jovem Aprendiz, passo a passo
- [Informações úteis na sua cidade]({base}informacoes.html): onde fazer o CadÚnico e as ocupações com mais contratações na região (Novo Caged)
- [Para quem encaminha pessoas]({base}encaminhar.html): listas e fichas para imprimir, por cidade
- [Os números do site]({base}numeros.html)
- [Sobre]({base}sobre.html): como os cursos são escolhidos e conferidos
- [Acessibilidade]({base}acessibilidade.html): o que o site faz para ser fácil de usar e como avisar sobre uma barreira
- [Como apoiar o site]({base}apoiar.html): contribuir com qualquer valor pelo Pix

{secoes_extra}Contato: contato@estudardegraca.com.br

## Dados

- [Lista de cursos (JSON)]({base}dados/cursos-web.json): versão compacta usada pela busca; atualizada todo dia
- [Mapa do site]({base}sitemap.xml): inclui uma página por curso
"""
    with open(os.path.join(docs, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(texto)


def llms_secoes(docs, base):
    """Links diretos do llms.txt (8/12/2026, pedido do responsável): páginas de estado, de tema, on-line, prazos e guias,
    para que um assistente de IA leve a pessoa direto à página certa. Só entram páginas que existem em docs/."""
    def titulo(f):
        try:
            with open(os.path.join(docs, f), encoding="utf-8") as fh:
                m = re.search(r"<h1[^>]*>(.*?)</h1>", fh.read(), re.S)  # o título completo (o <title> vem encurtado)
        except OSError:
            return ""
        return html.unescape(re.sub(r"<[^>]+>", "", m.group(1)).strip()) if m else ""
    try:
        with open(os.path.join(docs, "dados", "site.json"), encoding="utf-8") as fh:
            locais = json.load(fh).get("locais") or []
    except (OSError, ValueError):
        locais = []
    estados = []
    for l in locais:
        if str(l.get("id", "")).startswith("BR-"):
            n = re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "")
            f = f"{paginas_lugar.PREFIXO}{paginas_lugar.slug(n)}.html"
            if n and os.path.exists(os.path.join(docs, f)):
                estados.append((n, f))
    out = ""
    if estados:
        out += "## Cursos presenciais por estado\n\n" + "".join(
            f"- [{n}]({base}{f})\n" for n, f in sorted(estados, key=lambda x: paginas_lugar.slug(x[0]))) + "\n"
    outros = list(paginas_lugar.TEMAS.values())
    extra = [(f"{paginas_lugar.PREFIXO}online.html", "Cursos on-line gratuitos, para fazer de qualquer lugar"),
             (paginas_lugar.FICHEIRO_A_FECHAR, "Inscrições que terminam nos próximos 7 dias")]
    temas = [(f, t) for f, t in extra + outros if os.path.exists(os.path.join(docs, f))]
    if temas:
        out += "## On-line, prazos e temas\n\n" + "".join(f"- [{t}]({base}{f})\n" for f, t in temas) + "\n"
    guias = sorted(f for f in os.listdir(docs) if f.startswith("guia-") and f.endswith(".html"))
    if guias:
        out += ("## Guias (como funcionam os programas e o que fazer antes de se inscrever)\n\n"
                + "".join(f"- [{titulo(f) or f}]({base}{f})\n" for f in guias)
                + "- [Como se inscrever no CadÚnico (página oficial do gov.br)](https://www.gov.br/pt-br/servicos/inscrever-se-no-cadastro-unico-para-programas-sociais-do-governo-federal)\n\n")
    return out


def data_br_curta(iso):
    try:
        return datetime.date.fromisoformat((iso or "")[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return "hoje"


# Sinais que chegam partidos de páginas antigas (Windows-1252 lido como Latin-1): no site apareciam como um
# quadradinho no meio do texto (28/12/2026, Senar RS). Trocam-se pelo sinal certo; os outros sinais de controle saem.
_SINAIS_PARTIDOS = {0x95: "•", 0x96: "–", 0x97: "–", 0x91: "‘", 0x92: "’", 0x93: "“", 0x94: "”", 0x85: "…",
                    **{c: None for c in list(range(0, 9)) + [11, 12] + list(range(14, 32)) + [0x7f]
                       + [c for c in range(0x80, 0xa0) if c not in (0x85, 0x91, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97)]}}


def gravar_resumo_busca(cursos, atualizado):
    """Números da entrada da busca (1/12/2026, pedido do responsável): quem abre a busca sem nada escolhido vê os
    passos e estes números, e a lista completa (cursos-web.json, vários MB) só é baixada quando a pessoa escolhe
    alguma coisa. Ficheiro de poucos KB: totais e cursos presenciais por estado."""
    # Mesma contagem da página Números (app.js/numeros, opcoesAbertas e janelaCurso): cada turma aberta é uma
    # oportunidade; curso sem turmas conta 1 (ou as turmas que reúne). On-line é todo curso on-line, também o que só
    # aceita moradores de um estado (9/12/2026, pedido do responsável: números iguais nos dois lugares, nas unidades maiores).
    # Os números valem para o dia em que o site é montado; à meia-noite saem os cursos que fecharam, e a busca e a página
    # Números (que contam no navegador) já não os mostram. Por isso o ficheiro leva também os números dos dois dias seguintes
    # («dias»), e a entrada usa os do dia de hoje (14/12/2026, pedido do responsável: os números têm de bater).
    def resumo_em(h):
        return _resumo_busca(cursos, h)

    hoje = janela.hoje()
    out = {"atualizado": atualizado, **resumo_em(hoje)}
    d0 = datetime.date.fromisoformat(hoje)
    out["dias"] = {}
    for k in (1, 2):  # o site é montado todo dia; dois dias de reserva chegam (o ficheiro fica leve na entrada)
        dia = (d0 + datetime.timedelta(days=k)).isoformat()
        r = resumo_em(dia)
        out["dias"][dia] = r
    out["exemplos"] = exemplos_frase(cursos, hoje)
    with open(caminho("docs", "dados", "resumo-busca.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))


# Exemplo da busca por frase pelo estado da pessoa (16/12/2026, pedido do responsável): «Ex.: «informática perto de
# Porto Alegre»». Frase sempre do mesmo molde, só com palavras desta lista e a capital da tabela (sem texto tirado
# dos cursos, para nunca sair uma frase mal montada), e só se houver hoje um curso presencial aberto na capital com a
# palavra no título (a busca acha-o). Sem nenhum, o estado fica sem exemplo e a página mostra o exemplo geral.
CAPITAIS_FRASE = {"BR-AC": "Rio Branco", "BR-AL": "Maceió", "BR-AP": "Macapá", "BR-AM": "Manaus", "BR-BA": "Salvador",
                  "BR-CE": "Fortaleza", "BR-DF": "Brasília", "BR-ES": "Vitória", "BR-GO": "Goiânia", "BR-MA": "São Luís",
                  "BR-MT": "Cuiabá", "BR-MS": "Campo Grande", "BR-MG": "Belo Horizonte", "BR-PA": "Belém",
                  "BR-PB": "João Pessoa", "BR-PR": "Curitiba", "BR-PE": "Recife", "BR-PI": "Teresina",
                  "BR-RJ": "Rio de Janeiro", "BR-RN": "Natal", "BR-RS": "Porto Alegre", "BR-RO": "Porto Velho",
                  "BR-RR": "Boa Vista", "BR-SC": "Florianópolis", "BR-SP": "São Paulo", "BR-SE": "Aracaju", "BR-TO": "Palmas"}
PALAVRAS_FRASE = ["informática", "costura", "cozinha", "confeitaria", "eletricista", "inglês", "excel", "maquiagem",
                  "panificação", "padeiro", "garçom", "administração", "logística", "barbeiro", "manicure", "soldador"]


def exemplos_frase(cursos, hoje):
    import unicodedata

    def norm(t):
        t = unicodedata.normalize("NFD", str(t or "").lower())
        return " " + re.sub(r"[^a-z0-9]+", " ", "".join(ch for ch in t if unicodedata.category(ch) != "Mn")) + " "

    vis = [c for c in cursos if not janela.so_por_abrir(c, hoje) and c.get("modalidade") != "online"]
    out = {}
    for uf, cap in CAPITAIS_FRASE.items():
        na_capital = [c for c in vis if c.get("local") == uf and (uf == "BR-DF" or norm(cap).strip() in
                      [norm(x).strip() for x in paginas_lugar.cidades_do_curso(c, hoje)])
                      and str(c.get("inscricoes_ate") or "9999") >= hoje]
        titulos = [norm(c.get("titulo")) for c in na_capital]
        for palavra in PALAVRAS_FRASE:
            frase = palavra + (" perto do " if cap == "Rio de Janeiro" else " perto de ") + cap
            if len("Diga do seu jeito. Ex.: «" + frase + "».") > 62:
                continue
            if any(norm(palavra) in t for t in titulos):
                out[uf] = frase
                break
    # para quem não tem estado conhecido: o de São Paulo (o mesmo que está escrito em cursos.html), ou o primeiro que houver
    if out:
        out["geral"] = out.get("BR-SP") or next(iter(out.values()))
    return out


def _resumo_busca(cursos, h):
    """Os números da entrada da busca para o dia `h` (AAAA-MM-DD)."""

    def opcoes(c):
        turmas = c.get("turmas") or []
        if not turmas:
            return c.get("turmas_abertas") or 1
        n = 0
        for t in turmas:
            prazo, inicio = str(t.get("prazo") or ""), str(t.get("inicio") or "")
            if (prazo < h) if prazo else (inicio and inicio <= h):
                continue
            if t.get("por_abrir") and not t.get("abertura"):
                continue
            ini = (str(t.get("abertura") or "") if t.get("por_abrir") else "") or h
            fim = prazo or inicio or "9999-12-31"
            if ini <= h and fim >= h:
                n += 1
        return n

    def na_janela(c):
        if c.get("turmas"):
            return opcoes(c) > 0
        ab = str(c.get("abertura") or "")
        if ab and ab > h:
            # ainda não abriu: não conta como «inscrições abertas» (auditoria dos números, 26/12/2026; igual a app.js)
            return False
        fim = str(c.get("inscricoes_ate") or "") or "9999-12-31"
        return fim >= h

    def ofertas(c):
        # curso por cidade (12/12/2026, decisão do responsável; ofertasAbertas em app.js, ofertas em paginas_lugar.py)
        if c.get("turmas") and not opcoes(c):
            return 0
        if c.get("modalidade") == "online" or c.get("local") == "BR-DF":
            return 1
        return max(1, len(paginas_lugar.cidades_do_curso(c, h)))

    vis = [c for c in cursos if not c.get("so_futuro") and na_janela(c)]
    pres = [c for c in vis if c.get("modalidade") != "online"]
    por_estado, cidades = {}, set()
    for c in pres:
        if (c.get("local") or "").startswith("BR-"):
            por_estado[c["local"]] = por_estado.get(c["local"], 0) + 1
        for t in c.get("turmas") or []:
            if t.get("cidade"):
                cidades.add((c.get("local"), t["cidade"]))
        if c.get("cidade"):
            cidades.add((c.get("local"), c["cidade"]))
    op_total = sum(ofertas(c) for c in vis)
    op_online = sum(ofertas(c) for c in vis if c.get("modalidade") == "online")
    return {"cursos": len(vis), "presenciais": len(pres),
           "online": len(vis) - len(pres), "cidades": len(cidades), "estados": len(por_estado),
           "certificado_gratuito": sum(1 for c in vis if c.get("certificado") == "gratuito"),
           "oportunidades": op_total, "oportunidades_presenciais": op_total - op_online, "oportunidades_online": op_online,
           "oportunidades_certificado": sum(ofertas(c) for c in vis if c.get("certificado") == "gratuito"),
           # o que a opção «On-line (em qualquer lugar)» da busca mostra: on-line para todo o Brasil (9/12/2026)
           "online_brasil": sum(1 for c in vis if c.get("modalidade") == "online" and not str(c.get("local") or "").startswith("BR-")),
           "por_estado": por_estado, "terminam": terminam_em_breve(vis, h=h)}


def juntar_caminhos(docs, caminhos):
    """Acrescenta à versão leve dos cursos o link da página da área de cada curso (28/12/2026). As páginas de área só
    são montadas depois de cursos-web.json, por isso o ficheiro é completado aqui: «caminhos» = {"p": [[página,
    rótulo], …], "c": {id: número da página}}; o app.js/hidratar() põe em cada curso «caminho» = {url, texto}."""
    caminho = os.path.join(docs, "dados", "cursos-web.json")
    with open(caminho, encoding="utf-8") as f:
        d = json.load(f)
    paginas, indice, por_curso = [], {}, {}
    for cid, par in sorted(caminhos.items()):
        if par not in indice:
            indice[par] = len(paginas)
            paginas.append(list(par))
        por_curso[cid] = indice[par]
    d["caminhos"] = {"p": paginas, "c": por_curso}
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Caminho da área no cartão da busca: {len(por_curso)} cursos, {len(paginas)} páginas.")


def gravar_versao_web(cursos, atualizado, estudo_livre=()):
    """Versão leve de cursos.json para o navegador (30/11/2026; a busca demorava a carregar em celulares).
    O cursos.json completo continua para as rotinas. Aqui: sem espaços, sem os campos vazios mais comuns (o app.js
    repõe-nos a partir de «padrao»), e os «destino» repetidos em milhares de turmas guardados uma vez só («destinos»;
    no curso e na turma fica o número). Volta a ser igual ao completo depois de app.js/hidratar()."""
    def padrao_de(registos):
        contagem = {}
        for r in registos:
            for k, v in r.items():
                if any(v == x and type(v) is type(x) for x in VAZIOS):
                    chave = (k, json.dumps(v))
                    contagem[chave] = contagem.get(chave, 0) + 1
        melhor = {}
        for (k, v), n in contagem.items():
            if n > melhor.get(k, (None, 0))[1]:
                melhor[k] = (v, n)
        return {k: json.loads(v) for k, (v, _) in melhor.items()}

    turmas = [t for c in cursos for t in (c.get("turmas") or [])]
    padrao_curso, padrao_turma = padrao_de(cursos), padrao_de(turmas)
    destinos, indice = [], {}

    def numero_destino(d):
        if not isinstance(d, dict):
            return d
        chave = json.dumps(d, sort_keys=True, ensure_ascii=False)
        if chave not in indice:
            indice[chave] = len(destinos)
            destinos.append(d)
        return indice[chave]

    def leve(r, padrao, tirar=()):
        out = {}
        for k, v in r.items():
            if k in tirar or (k in padrao and v == padrao[k] and type(v) is type(padrao[k])):
                continue
            out[k] = v
        if isinstance(out.get("destino"), dict):
            out["destino"] = numero_destino(out["destino"])
        return out

    import requisitos
    web = []
    for c in cursos:
        lc = leve(c, padrao_curso)
        pm = requisitos.resumo(c)  # requisitos curtos para o «Este curso é para mim?» (1/12/2026)
        if pm:
            lc["pm"] = pm
        if lc.get("turmas"):
            lc["turmas"] = [leve(t, padrao_turma, TURMA_SO_ROTINAS) for t in lc["turmas"]]
        web.append(lc)
    gravar_resumo_busca(cursos, atualizado)
    p = caminho("docs", "dados", "cursos-web.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"atualizado": atualizado, "padrao_curso": padrao_curso, "padrao_turma": padrao_turma,
                   "destinos": destinos, "cursos": web, "estudo_livre": list(estudo_livre)}, f, ensure_ascii=False, separators=(",", ":"))


def gravar_dados_cidades():
    """Dados da página «Informações úteis na sua cidade» (30/11/2026): um ficheiro por estado em docs/dados/cidade/,
    com todas as cidades do IBGE e, quando há, as ocupações com mais admissões perto da cidade (estado/caged.json,
    gerado por caged.py a partir do Novo Caged)."""
    import json
    with open(caminho("conteudo", "municipios_ibge.json"), encoding="utf-8") as f:
        muns = json.load(f)["municipios"]
    caged = {}
    if os.path.exists(caminho("estado", "caged.json")):
        with open(caminho("estado", "caged.json"), encoding="utf-8") as f:
            caged = json.load(f)
    with open(caminho("conteudo", "cbo2002_ocupacoes.json"), encoding="utf-8") as f:
        nomes = json.load(f)["ocupacoes"]  # títulos oficiais da CBO 2002 (sem acentos cortados do layout do FTP)
    with open(caminho("conteudo", "ocupacoes_busca.json"), encoding="utf-8") as f:
        busca = json.load(f)["ocupacoes"]
    por_uf = {}
    for cod, (uf, nome, _la, _lo) in muns.items():
        r = (caged.get("municipios") or {}).get(cod)
        item = {}
        if r:
            # cada ocupação: [título, admissões, saldo, salário médio, % até ao médio, palavras para procurar cursos]
            # (estado/caged.json antigo, com [código, admissões], continua a funcionar)
            item = {"t": r["t"], "c": r["c"],
                    "o": [[nomes[x[0]]] + (list(x[1:]) + [None, None, None])[:4] + [busca.get(x[0], [])]
                          for x in r["o"] if x[0] in nomes]}
        por_uf.setdefault(uf, {})[nome] = item
    pasta = caminho("docs", "dados", "cidade")
    os.makedirs(pasta, exist_ok=True)
    for uf, cidades in por_uf.items():
        with open(os.path.join(pasta, f"{uf}.json"), "w", encoding="utf-8") as f:
            json.dump({"meses": caged.get("meses"), "raio_km": caged.get("raio_km", 50), "cidades": cidades},
                      f, ensure_ascii=False, separators=(",", ":"))


def gravar_calendario(cursos):
    """Histórico de quando cada instituição abre cursos (30/11/2026): guarda, uma vez por curso, a instituição, o
    lugar e o mês em que o curso apareceu no site (primeiro_visto). Só acumula; a página mostrará o calendário quando
    houver pelo menos um ano de histórico. Em estado/calendario_aberturas.json (gravado pela rotina diária)."""
    import json
    arq = caminho("estado", "calendario_aberturas.json")
    dados = {"cursos": {}}
    if os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            dados = json.load(f)
    novos = 0
    for c in cursos:
        cid, visto = c.get("id"), (c.get("primeiro_visto") or "")[:7]
        if cid and re.fullmatch(r"\d{4}-\d{2}", visto) and cid not in dados["cursos"]:
            dados["cursos"][cid] = [c.get("entidade") or "", c.get("local") or "", visto]
            novos += 1
    if novos:
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def chave_agenda(texto):
    """O mesmo número que app.js calcula (UID do evento e nome do arquivo): hash 31 sobre as unidades UTF-16 do texto,
    em inteiro de 32 bits com sinal, e depois o valor absoluto. Tem de dar igual nos dois lados."""
    dados = texto.encode("utf-16-le")
    a = 7
    for i in range(0, len(dados), 2):
        a = (a * 31 + int.from_bytes(dados[i:i + 2], "little")) & 0xFFFFFFFF
        if a >= 0x80000000:
            a -= 0x100000000
    return abs(a)


def gravar_agenda(cursos):
    """Arquivos de agenda (.ics) de verdade, um por prazo e por dia de abertura (8/12/2026, pedido do responsável:
    «No iOS adicionar agenda não funciona»). O iPhone não abre na agenda um arquivo criado dentro da página (data:);
    com um endereço do site (servido como text/calendar), abre a tela «Adicionar à agenda». app.js aponta para
    /agenda/<tipo>-<AAAAMMDD>-<chave>.ics só no iPhone e no iPad; nos outros aparelhos continua o arquivo da página.
    O conteúdo é o mesmo que app.js gera (lembrarHtml/lembrarAberturaHtml); DTSTAMP fixo para os arquivos só
    mudarem quando o evento muda. A pasta é refeita a cada publicação (prazos vencidos saem)."""
    pasta = caminho("docs", "agenda")
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(pasta)
    hoje = janela.hoje()

    def txt(t):
        return re.sub(r"\r?\n", r"\\n", re.sub(r"([,;])", r"\\\1", str(t or "").replace("\\", "\\\\")))

    def js(v):  # como o JavaScript junta texto: campo ausente vira «undefined», nulo vira «null»
        return "null" if v is None else str(v)

    feitos = set()

    def gravar(tipo, data, titulo, link, sitio):
        if not data or data[:10] < hoje:
            return
        d = data[:10].replace("-", "")
        n = chave_agenda(js(titulo) + js(link))
        nome = f"{tipo}-{d}-{n}.ics"
        if nome in feitos:
            return
        feitos.add(nome)
        dfim = (datetime.date.fromisoformat(data[:10]) + datetime.timedelta(days=1)).strftime("%Y%m%d")
        link = js(link)
        if tipo == "abre":
            corpo = [f"UID:abre-{d}-{n}@cursos-gratuitos", f"DTSTAMP:{d}T000000Z", f"DTSTART;VALUE=DATE:{d}",
                     f"DTEND;VALUE=DATE:{dfim}", "SUMMARY:" + txt("Abre a inscrição: " + js(titulo)),
                     "DESCRIPTION:" + txt((sitio + ". " if sitio else "") + "A inscrição abre hoje. Confirme na página oficial: " + link),
                     "URL:" + link]
        else:
            corpo = [f"UID:{d}-{n}@cursos-gratuitos", f"DTSTAMP:{d}T000000Z", f"DTSTART;VALUE=DATE:{d}",
                     f"DTEND;VALUE=DATE:{dfim}", "SUMMARY:" + txt("Último dia de inscrição: " + js(titulo)),
                     "DESCRIPTION:" + txt((sitio + ". " if sitio else "") + "Inscreva-se até hoje. Confirme na página oficial: " + link),
                     "URL:" + link, "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT12H",
                     "DESCRIPTION:" + txt("Amanhã é o último dia de inscrição: " + js(titulo)), "END:VALARM"]
        linhas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Estudar de Graça//PT-BR", "CALSCALE:GREGORIAN",
                  "BEGIN:VEVENT"] + corpo + ["END:VEVENT", "END:VCALENDAR"]
        with open(os.path.join(pasta, nome), "w", encoding="utf-8", newline="") as f:
            f.write("\r\n".join(linhas))

    for c in cursos:
        sitio = "On-line" if c.get("modalidade") == "online" else (c.get("cidade") or "")
        gravar("prazo", c.get("inscricoes_ate"), c.get("titulo"), c.get("url"), sitio)
        gravar("abre", c.get("abertura"), c.get("titulo"), c.get("url"), sitio)
        for t in c.get("turmas") or []:
            gravar("prazo", t.get("prazo"), c.get("titulo"), t.get("link"),
                   ", ".join(x for x in (t.get("unidade"), t.get("cidade")) if x))
    print(f"agenda: {len(feitos)} arquivos .ics em docs/agenda/")


def gravar_coords_cidades(cursos):
    """Coordenadas (IBGE) só das cidades que aparecem nos cursos, para a busca mostrar «Também perto» (30/11/2026).
    Chave: «local|nome normalizado» (minúsculas, sem acentos, só letras e números), como em app.js/normCidade."""
    import unicodedata
    import paginas_lugar

    def norm(t):
        t = "".join(ch for ch in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(ch))
        return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())
    out = {}
    for c in cursos:
        local = c.get("local") or ""
        if not local.startswith("BR-"):
            continue
        nomes = [c.get("cidade")] + [t.get("cidade") for t in c.get("turmas") or []] + \
                [u.get("municipio") for u in c.get("onde_inscrever") or [] if isinstance(u, dict)]
        # mesma separação da busca (app.js/separarCidades): também «e», «;» e «/» (9/12/2026; antes só a vírgula,
        # e ficavam sem ponto Cabo Frio, Sorriso e Tangará da Serra)
        for nome in paginas_lugar.separar_cidades([n for n in nomes if n]):
            k = f"{local}|{norm(nome)}"
            if k not in out:
                pos = paginas_lugar.coordenadas(local, nome)
                if pos:
                    out[k] = [round(pos[0], 3), round(pos[1], 3)]
    with open(caminho("docs", "dados", "cidades-coords.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    # todos os municípios do IBGE com nome e coordenadas, para a busca por frase reconhecer qualquer cidade (também as que
    # hoje não têm curso presencial, como «costura perto de Porto Alegre») e achar o centro do «até 50 km» (9/12/2026)
    try:
        with open(caminho("conteudo", "municipios.json"), encoding="utf-8") as f:
            mun = json.load(f)["municipios"]
        todos_mun = {uf: {n: [round(v[0], 3), round(v[1], 3)] for n, v in cid.items()} for uf, cid in mun.items()}
        with open(caminho("docs", "dados", "municipios.json"), "w", encoding="utf-8") as f:
            json.dump(todos_mun, f, ensure_ascii=False, separators=(",", ":"))
    except (OSError, ValueError, KeyError) as e:
        print("aviso: municipios.json não gravado:", e)


def campus_do_curso(r, campi):
    """IDs (um ou nenhum) do campus onde o curso é dado, quando a folha não diz a unidade: curso presencial de uma
    instituição com campi na aba Organizações (papel «campus»), na cidade de um deles. Com dois campi na cidade, ou
    quando o título fala de um campus de nome composto («Florianópolis-Continente»), só liga se o nome do campus
    estiver no título; na dúvida não liga (regra M39, 28/12/2026)."""
    if (r.get("Modalidade") or "").strip() == "online":
        return []
    ent, cidade, titulo = (r.get("Entidade") or "").strip(), (r.get("Cidade") or "").strip(), r.get("Título") or ""
    cands = [c for c in campi if ent.startswith(c[0]) and c[1] == cidade and cidade]
    if not cands:
        return []
    composto = re.search(re.escape(cidade) + r"\s?-\s?[A-ZÀ-Ú]", titulo + " " + ent)
    if len(cands) > 1 or composto:
        cands = [c for c in cands if re.search(re.escape(c[2]) + r"(?![\w-])", titulo + " " + ent)
                 and not (composto and c[2] == cidade)]
    return [cands[0][3]] if len(cands) == 1 else []


def exportar_dados(base, cfg, atualizado=None):
    locais = {l["id"] for l in cfg["cursos"]["locais"]}
    piloto = cfg.get("territorio_piloto", "")
    pais_piloto = "BR" if piloto.startswith("BR") else "PT" if piloto == "PT" else ""
    # Unidades onde as pessoas se inscrevem (só as publicadas; o contacto interno nunca sai da folha)
    unidades = {}
    campi = []  # unidades com o papel «campus»: ligam-se sozinhas aos cursos da mesma instituição e cidade (regra M39)
    if "Organizações" in base.abas():
        for o in base.tabela("Organizações"):
            if (o.get("Estado") or "").strip() == "Publicado" and o.get("ID"):
                if "campus" in (o.get("Papéis") or "").lower() and (o.get("Entidade responsável") or "").strip():
                    campi.append((o["Entidade responsável"].strip(), (o.get("Município") or "").strip(),
                                  (o.get("Nome") or "").split("–")[-1].replace("Câmpus", "").replace("Campus", "").strip(),
                                  o["ID"].strip()))
                # cada dado só sai para o site se estiver comprovado na fonte ou revisto por uma pessoa
                unidades[o["ID"].strip()] = {k: (o.get(c, "") if prova is None or comprovado(o, prova) else "")
                                             for k, c, prova in (
                    ("nome", "Nome", None), ("municipio", "Município", None), ("site", "Site", None),
                    ("bairro", "Bairro", "bairro"), ("morada", "Morada", "morada"),
                    ("telefone", "Telefone", "telefone"), ("whatsapp", "WhatsApp", "whatsapp"),
                    ("horario", "Horário de atendimento", "horário"), ("o_que_levar", "O que levar", "o que levar"))}
    # Guias "Antes de começar" publicados
    guias = []
    if "Antes de começar" in base.abas():
        for g in base.tabela("Antes de começar"):
            if (g.get("Estado") or "").strip() == "Publicado" and g.get("ID"):
                guias.append({"id": g["ID"].strip(), "titulo": g.get("Título", ""), "para_que": g.get("Para que serve", ""),
                              "passos": passos(g.get("Passos")), "onde": g.get("Onde fazer", ""),
                              "custo": g.get("Quanto custa", ""), "tempo": g.get("Quanto tempo leva", ""),
                              "fonte": g.get("Fonte", ""),
                              "verificado_em": (g.get("Revisto por pessoa") or g.get("Última verificação") or "")[:10]})
    gravar_json("docs/dados/guias.json", {"atualizado": datetime.datetime.now(BRASILIA).strftime("%Y-%m-%dT%H:%M"), "guias": guias})
    ids_guias = {g["id"] for g in guias}
    # o município de uma unidade oficial pode aparecer mesmo antes de a unidade estar revista
    municipios = ({o["ID"].strip(): (o.get("Município") or "").strip() for o in base.tabela("Organizações") if o.get("ID")}
                  if "Organizações" in base.abas() else {})
    turmas_por_curso, turmas_recentes = exportar_turmas(base, unidades, municipios)

    cursos = []
    estudo_livre = []
    curtos_sem_horas = []
    # cursos tirados do site por uma regra (Estado «Oculto»): a página antiga não diz «inscrições encerradas»
    # (paginas_cursos.gerar; 15/12/2026, técnicos do SENAI MA com seleção por histórico continuavam com inscrições abertas)
    cfg["_cursos_ocultos"] = set()
    for r in base.tabela("Cursos"):
        r = {k: (v.translate(_SINAIS_PARTIDOS) if isinstance(v, str) else v) for k, v in r.items()}
        if (r.get("Estado") or "").strip() == "Oculto" and r.get("ID"):
            cfg["_cursos_ocultos"].add(r["ID"].strip())
        if (visivel(r.get("Estado"), cfg) and (r.get("Situação das inscrições") or "").strip() != "Encerrado"
                and not formato_curto_valido(r)):
            curtos_sem_horas.append(r)  # regra I11: formato curto sem 4 horas provadas não vai para o site
        # «Para estudar por conta própria» (tarefa 13 de 18/12/2026, regra F11): aulas em vídeo e exercícios sem inscrição
        # nem certificado (Khan Academy e, depois, playlists do YouTube). Ficam num grupo à parte: não entram na lista
        # principal, nas contagens nem nas páginas de cidade e tema; só com a gratuidade provada
        if sim(r.get("Para estudar por conta própria")):
            if curso_no_site(r, cfg) and r.get("Link") and gratuidade_comprovada(r):
                estudo_livre.append({"id": r.get("ID", ""), "titulo": titulo_legivel(r.get("Título", "")),
                                     "entidade": r.get("Entidade", ""), "url": r["Link"],
                                     "descricao": r.get("Descrição", ""), "descricao_origem": origem_descricao(r),
                                     "necessidades": lista(r.get("Necessidades")),
                                     "aviso": (r.get("Aviso no site") or "").strip()})
            continue
        if not curso_no_site(r, cfg) or r.get("Local") not in locais or not r.get("Link"):
            continue
        if r.get("Local") == "online" and pais_piloto and r.get("País") not in (pais_piloto, "Internacional"):
            continue
        # cursos com turmas acompanhadas: a situação vem das páginas das turmas, não da página geral
        acompanhadas = turmas_por_curso.get(r.get("ID", "").strip())
        if acompanhadas is None and turmas_recentes and any(f in r["Link"] for f in FONTES_COM_TURMAS):
            acompanhadas = []  # curso do Senac PSG sem nenhuma turma aberta na lista oficial
        turmas = [t for t in (acompanhadas or []) if t["visivel"]]
        futuras = [t for t in (acompanhadas or []) if t["por_abrir"]]
        if acompanhadas is not None and not turmas and not futuras:
            continue  # todas as turmas conhecidas já encerraram
        # pelas datas, não só pela situação escrita na planilha (janela.py, 8/12/2026): turmas já passadas saem
        dia = janela.hoje()
        turmas = [t for t in turmas if janela.turma_atual(t, dia)]
        futuras = [t for t in futuras if janela.turma_futura(t, dia)]
        if acompanhadas is not None and not turmas and not futuras:
            continue
        so_futuro = bool(futuras) and not turmas  # só aparece quando o calendário escolhe dias do período
        turmas = turmas + futuras
        cursos.append({
            "id": r.get("ID", ""), "titulo": titulo_legivel(r.get("Título", "")), "entidade": r.get("Entidade", ""),
            # o botão leva à página própria do curso quando ela foi encontrada e confirmada (paginas.py)
            "url": (r.get("Página do curso") or "").strip() or r["Link"],
            "pagina_propria": bool((r.get("Página do curso") or "").strip()), "local": r.get("Local", ""), "modalidade": r.get("Modalidade", ""),
            "destino": destino_do_curso(r),
            # 28/12/2026 (pedido do responsável): quando o botão leva a um portal de inscrição, a página do site mostra
            # também o link da fonte (notícia oficial ou edital), para a pessoa ler as regras antes de se inscrever
            "fonte_url": fonte_do_curso(r),
            "pais": r.get("País", ""), "regiao": r.get("Região", ""), "cidade": r.get("Cidade", ""),
            "descricao": r.get("Descrição", ""), "descricao_origem": origem_descricao(r),
            # sem frase da página que diga que não há custo: o site mostra «Gratuidade por confirmar»
            "gratuidade_comprovada": gratuidade_comprovada(r), "necessidades": lista(r.get("Necessidades")),
            "exclusivo_para": r.get("Condição de acesso", ""), "requisitos": separar_indicado(r.get("Requisitos", ""))[0],
            "indicado_para": separar_indicado(r.get("Requisitos", ""))[1],
            # o certificado só aparece com prova (frase da página, ou GPT conferido por código) ou revisto por pessoa
            "certificado": r.get("Certificado", "") if comprovado(r, "certificado") else "",
            "certificado_comprovado": comprovado(r, "certificado"),
            # uma data só aparece se estiver comprovada na página ou confirmada por uma pessoa
            "inscricoes_ate": r.get("Inscrições até", "") if comprovado(r, "data") else "",
            "data_por_confirmar": bool(r.get("Inscrições até")) and not comprovado(r, "data"),
            # último dia de uma oficina, carreta ou evento com período fechado, comprovado (21/12/2026): só fecha o curso
            "fim_evento": valor_comprovado(r, "Último dia do evento", "último dia"),
            "so_futuro": so_futuro,
            "situacao": ("Aberto" if any(t["situacao"] == "Aberta" for t in turmas) else "Por confirmar") if turmas
                        else situacao_do_curso(r),
            # inscrição que abre numa data futura, comprovada no edital (regra de 25/11/2026): «Inscrições abrem em …»
            "abertura": abertura_do_curso(r),
            "turmas": [{k: v for k, v in t.items() if k not in ("visivel", "carga")} for t in turmas],
            "em_revisao": sim(r.get("Mudança a rever")),
            # aviso público do responsável (ex.: data trocada no edital, regra T14). «O que falta confirmar» é nota interna
            # e não vai para o site; o que deve aparecer vai nesta coluna (8/12/2026, depois da auditoria)
            "aviso": (r.get("Aviso no site") or "").strip(),
            # «aulas: O-0071, O-0072» = a inscrição é pela internet e as unidades são só o lugar das aulas e da matrícula:
            # o título do bloco muda para «Onde são as aulas», para bater com o que acontece (regra M39, 28/12/2026)
            "onde_inscrever": [unidades[i] for i in lista(re.sub(r"^\s*(aulas|matricula):", "", r.get("Onde se inscrever") or "")) if i in unidades]
            or [unidades[i] for i in campus_do_curso(r, campi)],
            "onde_titulo": "Onde é a matrícula" if (r.get("Onde se inscrever") or "").strip().lower().startswith("matricula:")
            else "Onde são as aulas" if (r.get("Onde se inscrever") or "").strip().lower().startswith("aulas:")
            or (not (r.get("Onde se inscrever") or "").strip() and campus_do_curso(r, campi)) else "",
            # só datas (AAAA-MM-DD): «Revisto por pessoa» pode ter texto
            "verificado_em": next((v[:10] for v in ((r.get("Revisto por pessoa") or "").strip(),
                                                   (r.get("Última verificação") or "").strip() if r.get("Nota da verificação") else "")
                                   if re.match(r"\d{4}-\d{2}-\d{2}", v)), ""),
            "inicio": r.get("Início", ""), "duracao": duracao_legivel(r.get("Duração", "")) or duracao_das_turmas(turmas),
            # data de matrícula do edital, só com prova (regra de 25/11/2026): «Se for aprovado: matrícula de … a …»
            "matricula": valor_comprovado(r, "Matrícula (como o edital diz)", "matrícula"),
            "primeiro_visto": r.get("Primeiro visto", ""), "como_me_inscrever": passos(r.get("Como me inscrever")),
            "antes": [i for i in lista(r.get("Antes de começar")) if i in ids_guias],
            **{k: valor_comprovado(r, c, p) for k, c, p in BARREIRAS},
        })
        if janela.estado(cursos[-1], dia) == "encerrado":  # prazo comprovado já passou (janela.py)
            cursos.pop()
            continue
        # etiquetas de vagas exclusivas ou reservadas: só com a frase da fonte (verificação ou edital)
        frases = re.findall(r"público: «(.+?)»", r.get("Evidência") or "") if comprovado(r, "público") else []
        frases += [t["reserva"] for t in turmas if t.get("reserva")]
        etiquetas = {}
        for f in frases:
            texto = etiqueta_publico(f)
            if texto and texto not in etiquetas:
                etiquetas[texto] = f
        cursos[-1]["etiquetas"] = [{"texto": k, "frase": v} for k, v in etiquetas.items()]
        # ajuda de custo, transporte ou alimentação (6/12/2026): a etiqueta diz só o tipo; a frase da fonte vai por baixo
        cursos[-1]["ajuda_rotulo"] = ajuda.rotulo(cursos[-1].get("ajuda")) if cursos[-1].get("ajuda") else ""
        # Como se distribuem as vagas (regra do responsável, 24/11/2026): sorteio e ordem de inscrição podem entrar, mas
        # quem procura tem de saber. Só com a frase da fonte (evidência ou informação da turma).
        fonte_vagas = " ".join([r.get("Evidência") or ""] + [str(t.get("info") or "") for t in turmas])
        regras = {t.get("regra_vagas") for t in turmas if t.get("regra_vagas")}
        cursos[-1]["vagas"] = regra_vagas(fonte_vagas) or (regras.pop() if len(regras) == 1 else "")
        # acessibilidade para pessoas com deficiência: só com a frase da fonte que nomeia o recurso
        acess = {}
        for f in (re.findall(r"acessibilidade: «(.+?)»", r.get("Evidência") or "")
                  if comprovado(r, "acessibilidade") else []):
            for texto in etiquetas_acessibilidade(f):
                acess.setdefault(texto, f)
        cursos[-1]["acessibilidade"] = [{"texto": k, "frase": v} for k, v in acess.items()]
        cursos[-1]["turnos"] = lista(cursos[-1]["turnos"])
        # cartão geral (ex.: Senac SP, Senac RJ): quantas turmas abertas ele reúne, para o mapa dos números não mostrar
        # só 1 (pedido do responsável, 28/11/2026). Só conta se a contagem tiver no máximo 7 dias.
        cursos[-1]["turmas_abertas"], cursos[-1]["turmas_contadas_em"] = turmas_do_cartao_geral(r)
        cursos[-1]["turmas_unidade"] = (r.get("O que se contou") or "").strip() or "turmas" if cursos[-1]["turmas_abertas"] else ""
        for campo in ("idade_minima", "idade_maxima"):
            try:
                cursos[-1][campo] = int(float(cursos[-1][campo])) if cursos[-1][campo] else None
            except ValueError:
                cursos[-1][campo] = None
        # curso só para uma faixa de idade (ex.: 15 a 29 anos, 60 anos ou mais): etiqueta com a frase da fonte
        idade = etiqueta_idade(cursos[-1]["idade_minima"], cursos[-1]["idade_maxima"])
        if idade and idade not in [e["texto"] for e in cursos[-1]["etiquetas"]]:
            frase = " ".join(re.findall(r"idade(?: máxima)?: «(.+?)»", r.get("Evidência") or ""))
            cursos[-1]["etiquetas"].append({"texto": idade, "frase": frase or idade})
    # E15 (decisão do responsável, 15/12/2026): o site é de formação e capacitação do jovem aprendiz (14 anos) em
    # diante; curso só para crianças (idade máxima abaixo de 14 anos) não entra, venha de que fonte vier
    infantis = [c for c in cursos if c.get("idade_maxima") is not None and c["idade_maxima"] < 14]
    if infantis:
        print(f"  E15: {len(infantis)} curso(s) só para crianças (idade máxima < 14) fora do site: "
              + ", ".join(c["id"] for c in infantis))
        cursos = [c for c in cursos if c not in infantis]
    # Curso presencial sem nenhuma cidade (nem na coluna Cidade, nem nas turmas, nem nos locais de inscrição) some do
    # filtro «Cidade» assim que a pessoa escolhe uma (caso do Acredita no Primeiro Passo, 28/11/2026): vira pendência.
    for c in cursos:
        if c.get("modalidade") == "online" or (c.get("cidade") or "").strip():
            continue
        if any(t.get("cidade") for t in c.get("turmas") or []) or any(u.get("municipio") for u in c.get("onde_inscrever") or []):
            continue
        try:
            registar_pendencia(base, f"Curso presencial sem cidade: «{c['titulo']}» ({c['id']}) não aparece quando se escolhe uma cidade no filtro",
                               "Preencher a coluna Cidade com as cidades da fonte, uma por item, separadas por vírgulas (ou «Todo o estado» "
                               "se a fonte disser que é em todo o estado).", (c.get("url") or "") + "#sem-cidade", origem="construir_site.py")
        except Exception as e:  # noqa: BLE001 — a pendência não pode impedir o site de sair
            print("aviso: pendência de curso sem cidade não registada:", e)
    for r in curtos_sem_horas:
        try:
            registar_pendencia(base, f"{formato_curto(r.get('Título'))} sem 4 horas provadas: «{r.get('Título', '')}» ({r.get('ID', '')}) "
                               "não aparece no site (regra I11)",
                               "Escrever na coluna Duração a carga horária da fonte, ou as horas de início e de fim («das 8h às 12h»). "
                               "Com menos de 4 horas, fica fora.", (r.get("Link") or "") + "#formato-curto", origem="construir_site.py")
        except Exception as e:  # noqa: BLE001 — a pendência não pode impedir o site de sair
            print("aviso: pendência de formato curto não registada:", e)
    # horário de Brasília (1/12/2026); vem de main() para ser o mesmo da frase «Última atualização» da busca (14/12/2026)
    atualizado = atualizado or datetime.datetime.now(BRASILIA).strftime("%Y-%m-%dT%H:%M")
    estudo_livre.sort(key=lambda c: c["titulo"].lower())
    gravar_json("docs/dados/cursos.json", {"atualizado": atualizado, "cursos": cursos, "estudo_livre": estudo_livre})
    gravar_versao_web(cursos, atualizado, estudo_livre)
    gravar_coords_cidades(cursos)
    gravar_agenda(cursos)
    gravar_dados_cidades()
    gravar_calendario(cursos)

    # as notícias do setor social saíram do site a 29/11/2026 (pedido do responsável: focar nos cursos)
    return len(cursos), 0


def main():
    base = Base()
    cfg = carregar_config(base)
    nome = html.escape(cfg["nome"])
    slogan = html.escape(cfg["slogan"])
    links = cfg.get("links", {})
    docs = caminho("docs")
    os.makedirs(os.path.join(docs, "dados"), exist_ok=True)

    if links.get("formulario_parceiros"):
        bloco_parceiros = ('<div class="aviso"><p><strong>Sua organização oferece cursos ou oficinas gratuitos?</strong> '
                           '<a href="{}" rel="noopener">Envie o curso aqui</a> e ele pode aparecer nesta lista.</p></div>'
                           ).format(html.escape(links["formulario_parceiros"]))
    else:
        bloco_parceiros = ""

    with open(caminho("site", "base.html"), encoding="utf-8") as f:
        modelo_base = f.read()
    # versão dos ficheiros estáticos = resumo do conteúdo: muda sempre que app.js ou estilo.css mudam (o navegador
    # não fica com a versão antiga guardada) e só nesse caso (29/11/2026)
    import hashlib
    versao = hashlib.sha1(b"".join(open(caminho("site", e), "rb").read() for e in ("app.js", "estilo.css"))).hexdigest()[:10]
    # Google Analytics: só o ID G-…; o site pede consentimento antes de carregar (ver app.js)
    ga = (cfg.get("google_analytics") or "").strip()
    if not re.fullmatch(r"G-[A-Z0-9]+", ga):
        ga = ""
    # «Como apoiar o site»: página própria (apoiar.html) e link no menu, só quando a chave Pix estiver em config.json («pix»)
    pix = html.escape((cfg.get("pix") or "").strip())
    bloco_apoiar = ("<p>O site é feito de forma voluntária, mas tem custos: a inteligência artificial que procura e confere os "
                    "cursos todos os dias é paga. Se puder, contribua com qualquer valor pelo Pix. Toda ajuda mantém o site no ar "
                    "e permite chegar a mais estados.</p>\n"
                    + ('<p class="pix">A chave Pix será publicada aqui em breve.</p>\n' if pix.upper() == "EM-BREVE" else
                       f'<p class="pix">Chave Pix: <strong>{pix}</strong> <button type="button" class="botao secundario pequeno" '
                       f'data-copiar="{pix}">Copiar a chave</button></p>\n')) if pix else ""
    form = (cfg.get("formulario_sugestoes") or {}).get("url", "")
    bloco_sugestoes = ('<h2 id="sugestoes">Sugestões e erros</h2>\n'
                       "<p>Achou um erro num curso, um link que não abre ou um curso que não é gratuito? Tem uma ideia para "
                       "melhorar o site ou conhece um curso gratuito que falta? Conte pelo formulário: não precisa se identificar.</p>\n"
                       f'<p><a class="botao secundario" href="{html.escape(form)}" target="_blank" rel="noopener">Mandar uma sugestão ou avisar um erro</a></p>\n') if form else ""
    url_site = (cfg.get("url_site") or "").rstrip("/") + "/"

    def montar(conteudo, titulo, descricao, ficheiro, pagina="lugar", titulo_pronto=False):
        """A página completa no modelo do site (base.html), com o endereço canónico (29/11/2026). «titulo_pronto»: o
        título já vem no tamanho certo (páginas dos cursos, paginas_cursos.titulo_curso, 22/12/2026)."""
        if not titulo_pronto:
            titulo = html.escape(titulo_curto(html.unescape(titulo), nome), quote=False)
        descricao = descricao_curta(descricao)
        pagina_html = (modelo_base.replace("{{CONTEUDO}}", conteudo)
                       .replace("{{TITULO}}", titulo)
                       .replace("{{DESCRICAO}}", html.escape(descricao, quote=True))
                       .replace("{{CANONICO}}", html.escape(url_site + ("" if ficheiro in ("index.html", "cursos.html") else ficheiro)))
                       .replace("{{IMAGEM}}", html.escape(url_site + "compartilhar.png"))
                       .replace("{{NOME}}", nome).replace("{{SLOGAN}}", slogan)
                       .replace("{{PAGINA}}", pagina).replace("{{VERSAO}}", versao)
                       .replace("{{GA}}", ga)
                       .replace("{{LINK_APOIAR}}", ' · <a href="apoiar.html">Como apoiar o site</a>' if bloco_apoiar else "")
                       .replace("{{MENU_APOIAR}}", '\n      <a href="apoiar.html"{{ATUAL_APOIAR}} data-t="Como apoiar">Como apoiar</a>' if bloco_apoiar else "")
                       .replace("{{LINK_SUGESTOES}}", ' · <a href="sobre.html#sugestoes">Sugestões e erros</a>' if form else ""))
        for p in ("cursos", "antes", "ajuda", "encaminhar", "noticias", "numeros", "sobre", "apoiar"):
            pagina_html = pagina_html.replace("{{ATUAL_%s}}" % p.upper(),
                                              ' aria-current="page"' if p == pagina or (p, pagina) == ("encaminhar", "feeds") else "")
        return pagina_html

    # «Última atualização: 13 de dez. de 2026, às 21:47 (horário de Brasília)» na busca (pedido do responsável, 14/12/2026,
    # no lugar de «A lista é atualizada todo dia»): a mesma hora gravada em cursos.json
    atualizado = datetime.datetime.now(BRASILIA).strftime("%Y-%m-%dT%H:%M")
    _MESES = ["jan.", "fev.", "mar.", "abr.", "maio", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
    _d = datetime.datetime.strptime(atualizado, "%Y-%m-%dT%H:%M")
    texto_atualizado = f"{_d.day} de {_MESES[_d.month - 1]}, às {_d:%H:%M} (horário de Brasília)"  # sem o ano (pedido de 14/12/2026)

    for ficheiro, (pagina, titulo) in PAGINAS.items():
        if ficheiro == "apoiar.html" and not bloco_apoiar:
            continue
        # a página inicial é a busca (1/12/2026, decisão do responsável, regra M25): index.html sai de site/cursos.html;
        # cursos.html continua a existir igual (links antigos, WhatsApp, buscas guardadas) e aponta para a raiz como canónica
        with open(caminho("site", "cursos.html" if ficheiro == "index.html" else ficheiro), encoding="utf-8") as f:
            conteudo = f.read()
        conteudo = (conteudo.replace("{{NOME}}", nome).replace("{{ATUALIZADO}}", texto_atualizado)
                    .replace("{{PARCEIROS}}", bloco_parceiros)
                    .replace("{{APOIAR}}", bloco_apoiar)
                    .replace("{{SUGESTOES}}", bloco_sugestoes)
                    .replace("{{TEMAS_LINKS}}", paginas_lugar.ligacoes_temas(cfg["cursos"]["necessidades"])))
        if ficheiro == "index.html":  # dados estruturados do site (regra M22)
            conteudo += "\n" + "".join(seo.bloco(o) for o in seo.site(url_site, cfg["nome"], DESCRICAO_GERAL))
        with open(os.path.join(docs, ficheiro), "w", encoding="utf-8") as f:
            f.write(montar(conteudo, titulo.format(nome=nome), DESCRICAO_GERAL, ficheiro, pagina))

    for estatico in ("estilo.css", "app.js", "wcag2.2AA-blue.svg", "whatsapp.svg", "compartilhar.png", "favicon.ico", "favicon-32.png", "apple-touch-icon.png", "icone-512.png", "icone-192.png"):
        shutil.copyfile(caminho("site", estatico), os.path.join(docs, estatico))
    # fonte do site (Atkinson Hyperlegible) e a sua licença
    os.makedirs(os.path.join(docs, "fontes"), exist_ok=True)
    for f in os.listdir(caminho("site", "fontes")):
        shutil.copyfile(caminho("site", "fontes", f), os.path.join(docs, "fontes", f))
    open(os.path.join(docs, ".nojekyll"), "w").close()

    gravar_json("docs/dados/site.json", {
        "nome": cfg["nome"], "territorio_piloto": cfg.get("territorio_piloto", ""),
        "necessidades": cfg["cursos"]["necessidades"], "locais": cfg["cursos"]["locais"],
        "formulario": cfg.get("formulario_sugestoes") or {},
        "temas": cfg["noticias"]["temas"], "url_site": cfg.get("url_site", ""),
    })
    n_cursos, n_noticias = exportar_dados(base, cfg, atualizado)
    # páginas fixas por estado e cidade, com a lista no HTML, e o sitemap (pedido do responsável, 29/11/2026)
    import json
    with open(os.path.join(docs, "dados", "cursos.json"), encoding="utf-8") as f:
        cursos_site = json.load(f)["cursos"]
    # para os títulos das páginas dos cursos sem repetições (paginas_cursos.desambiguar, 12/12/2026)
    montar.encurtar, montar.cortar, montar.maximo = (lambda t: titulo_curto(t, nome)), cortar_palavra, TITULO_MAX
    # área de cada curso, para os «Cursos parecidos» das páginas de curso (paginas_cursos.ASSUNTOS, 29/12/2026)
    try:
        import paginas_cursos
        paginas_cursos.ASSUNTOS = {r["ID"]: (r.get("Assunto") or "").strip() for r in base.tabela("Cursos")
                                   if r.get("ID") and (r.get("Assunto") or "").strip() not in ("", "—", "Não é formação profissional")}
    except Exception as ex:  # noqa: BLE001
        print(f"AVISO: áreas para os cursos parecidos não lidas ({type(ex).__name__}: {ex})")
    lugares, datas_cursos = paginas_lugar.gerar(cursos_site, cfg, montar, docs)
    # páginas de área profissional (regra M37): no sitemap e indexáveis desde 24/12/2026 (pedido do responsável)
    paginas_area = []
    try:
        import paginas_areas
        areas = {r["ID"]: {"assunto": (r.get("Assunto") or "").strip(), "tambem": (r.get("Assunto também") or "").strip(),
                           "eixo": (r.get("Eixo") or "").strip(), "degrau": (r.get("Degrau") or "").strip(),
                           "como": (r.get("Área: como saiu") or "").strip()}
                 for r in base.tabela("Cursos") if r.get("ID") and (r.get("Assunto") or "").strip()}
        paginas_area = paginas_areas.gerar(cursos_site, areas, cfg, montar, docs)
        print(f"Páginas de área: {len(paginas_area)}.")
        juntar_caminhos(docs, paginas_areas.CAMINHOS)
    except Exception as ex:  # noqa: BLE001  (as páginas de área nunca derrubam o site)
        print(f"AVISO: páginas de área não geradas ({type(ex).__name__}: {ex})")
    # guias em páginas próprias, também os da planilha que antes só o app.js mostrava (30/11/2026)
    with open(os.path.join(docs, "dados", "guias.json"), encoding="utf-8") as f:
        guias_planilha = json.load(f)["guias"]
    guias = paginas_guias.gerar(montar, docs, guias_planilha, paginas_lugar.TEMAS, cfg["nome"], url_site)
    antes = os.path.join(docs, "antes.html")
    with open(antes, encoding="utf-8") as f:
        pagina_antes = f.read()
    with open(antes, "w", encoding="utf-8") as f:
        f.write(pagina_antes.replace("<!--GUIAS_ESTATICOS-->", paginas_guias.lista_estatica_antes(guias_planilha))
                .replace("<!--GUIAS_DESTAQUE-->", paginas_guias.destaque_antes()))
    # feeds RSS por lugar e tema (feeds.py, 19/12/2026) e a página que os apresenta
    import feeds
    feitos = feeds.gerar(cursos_site, cfg, docs)
    pagina_feeds = os.path.join(docs, "feeds.html")
    with open(pagina_feeds, encoding="utf-8") as f:
        texto_feeds = f.read()
    with open(pagina_feeds, "w", encoding="utf-8") as f:
        f.write(texto_feeds.replace("<!--FEEDS-->", feeds.bloco_pagina(feitos, cfg)))
    for pag in ("feeds.html", "encaminhar.html"):  # ícone de feed (19/12/2026, pedido do responsável)
        caminho_pag = os.path.join(docs, pag)
        with open(caminho_pag, encoding="utf-8") as f:
            texto_pag = f.read()
        with open(caminho_pag, "w", encoding="utf-8") as f:
            f.write(texto_pag.replace("<!--ICONE_RSS-->", feeds.ICONE_RSS))
    print(f"Feeds RSS: {len(feitos)}.")
    paginas_lugar.gravar_sitemap(docs, url_site, [f for f in PAGINAS if f != "cursos.html"] + [f for f in lugares if f not in getattr(sys.modules.get("paginas_areas"), "REDIRECIONADAS", [])] + guias + paginas_area, datas_cursos, nome=cfg["nome"])
    gravar_robots_llms(docs, url_site, nome)
    print(f"Páginas por lugar e por tema: {len(lugares)}; páginas de cursos: {len(datas_cursos)}; guias: {len(guias)}.")
    for antigo in ("noticias.html", os.path.join("dados", "noticias.json")):  # notícias retiradas a 29/11/2026
        if os.path.exists(os.path.join(docs, antigo)):
            os.remove(os.path.join(docs, antigo))
    print(f"Site gerado em docs/: {n_cursos} cursos visíveis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
