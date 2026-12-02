"""Cursos do Qualifica PG (Prefeitura de Praia Grande, Secretaria de Assuntos Institucionais – Seai), sem Claude.

Porquê (2/12/2026): Praia Grande (SP, ~350 mil habitantes) não tinha nenhum curso na base. O programa Qualifica PG abre
um ou dois cursos gratuitos por mês, com o Senai, o Senac, o Sebrae ou o Trampolim (Governo de SP).

Duas páginas oficiais, as duas abrem pelo GitHub:
- https://www2.praiagrande.sp.gov.br/qualifica-pg: a página do programa, com os cursos de inscrição aberta («CURSOS
  PRESENCIAIS» / «CURSOS ONLINE»), cada um com o botão «Acessar» para o formulário da Prefeitura. Estar ali é a prova
  de que a inscrição está aberta (I3);
- as notícias da Seai (assunto 52 do portal de notícias): cada curso sai numa notícia «Qualifica PG abre inscrições…»
  com o prazo, as datas das aulas, o local, a carga horária e a idade. É dela que vêm os dados e a gratuidade.

Regras:
- um curso da página só entra com uma notícia do Qualifica PG dos últimos 120 dias que o nomeie; sem notícia abre uma
  pendência e não entra;
- gratuito: a frase da notícia com «gratuito», conferida por código (I2); sem ela, não entra;
- prazo: o da notícia («até o dia 10 de dezembro», «de 30 de novembro a 10 de dezembro»); sem prazo, a véspera do início;
  sem prazo nem início fica «Rever»;
- regra I11: oficinas, workshops e minicursos só com 4 horas ou mais provadas;
- curso que sai da página ou cujo prazo passou fica «Encerrado».
"""
import datetime
import hashlib
import html
import re
import sys
import unicodedata

from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, formato_curto_valido, registar_pendencia
from comum import baixar
from turmas import hoje_ceara, necessidades

SITE = "https://www2.praiagrande.sp.gov.br"
PAGINA = SITE + "/qualifica-pg"
LISTA = "https://www.praiagrande.sp.gov.br/pgnoticias/noticias/assunto_noticia.asp?idAssunto=52"
FONTE = "qualifica_pg"
ENTIDADE = "Prefeitura de Praia Grande – Qualifica PG (Secretaria de Assuntos Institucionais)"
DIAS_NOTICIA = 120
MESES = {"janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7,
         "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
DATA = r"(\d{1,2})º?\s+de\s+(janeiro|fevereiro|março|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)"
PARCEIROS = [("Senai", "Senai"), ("Senac", "Senac"), ("Sebrae", "Sebrae"), ("Trampolim", "programa Trampolim (Governo de SP)")]


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def texto(pagina):
    b = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", pagina)
    b = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr|td|a)>", "\n", b)
    t = html.unescape(re.sub(r"<[^>]+>", " ", b))
    return [re.sub(r"\s+", " ", l).strip() for l in t.split("\n") if l.strip()]


def abrir(url):
    return baixar(url, timeout=40).decode("utf-8", "replace")


def titulo_legivel(nome):
    nome = re.sub(r"\s+", " ", nome or "").strip()
    if not nome.isupper():
        return nome
    pequenas = {"de", "da", "do", "das", "dos", "e", "em", "para", "com", "a", "o"}
    return " ".join(p.lower() if i and p.lower() in pequenas else p[:1] + p[1:].lower()
                    for i, p in enumerate(nome.split(" ")))


def cursos_da_pagina(pagina):
    """[(secção, título, link do formulário)] da página do programa: os cabeçalhos do acordeão e os cartões debaixo deles."""
    cabecalhos = [(m.start(), html.unescape(m.group(1)).strip())
                  for m in re.finditer(r'aria-controls="collapse\d+"[^>]*>\s*([^<]+?)\s*<i\b', pagina)]
    cursos = []
    for m in re.finditer(r'titulo-documento">\s*([^<]+?)\s*</div>(.{0,600}?)href="([^"]+)"', pagina, re.S):
        secao = next((c for p, c in reversed(cabecalhos) if p < m.start()), "")
        cursos.append((secao, html.unescape(m.group(1)).strip(), html.unescape(m.group(3)).strip()))
    return cursos


def noticias_recentes(hoje):
    """Notícias da Seai com «Qualifica PG» no título, dos últimos DIAS_NOTICIA dias: [(data, título, link)]."""
    pagina = abrir(LISTA)
    linhas = texto(pagina)
    datas = {}
    for i, l in enumerate(linhas):
        m = re.match(r"Data da publica[çc][ãa]o:\s*(\d{2})/(\d{2})/(\d{4})", l)
        if m and i:
            datas[linhas[i - 1]] = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    limite = (datetime.date.fromisoformat(hoje) - datetime.timedelta(days=DIAS_NOTICIA)).isoformat()
    vistas, saida = set(), []
    for href, tit in re.findall(r'<a[^>]+href="(/noticia/[^"]+)"[^>]*>(.*?)</a>', pagina, re.S):
        tit = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", tit))).strip()
        tit = re.sub(r"\s*Data da publica.*$", "", tit)
        if href in vistas or "qualifica pg" not in sem_acento(tit):
            continue
        vistas.add(href)
        data = datas.get(tit, "")
        if data and data >= limite:
            saida.append((data, tit, SITE + href))
    return saida


def data_iso(dia, mes, ano_ref, mes_ref):
    m = MESES[mes.lower()]
    ano = ano_ref + (1 if m < mes_ref - 4 else 0)
    try:
        return datetime.date(ano, m, int(dia)).isoformat()
    except ValueError:
        return ""


def dados_da_noticia(linhas, data_noticia):
    """Prazo, datas das aulas, local, carga horária, idade, modalidade, parceiro e a frase da gratuidade."""
    corpo = "\n".join(linhas)
    ano, mes = int(data_noticia[:4]), int(data_noticia[5:7])
    d = {"frase_gratis": "", "prazo": "", "frase_prazo": "", "ini": "", "fim": "", "frase_aulas": "", "local": "",
         "carga": "", "frase_carga": "", "idade_min": "", "frase_idade": "", "online": False, "parceiros": [],
         "documentos": "", "frase_docs": ""}
    m = re.search(r"[^.\n]*\bgratuit[oa]s?\b[^.\n]*", corpo, re.I)
    if m:
        d["frase_gratis"] = m.group(0).strip()[:300]
    m = (re.search(r"inscrever\s+de\s+" + DATA + r"\s+a\s+" + DATA, corpo, re.I)
         or re.search(r"inscri[çc][õo]es[^.\n]{0,80}?at[ée]\s+(?:o\s+)?(?:dia\s+)?()()" + DATA, corpo, re.I)
         or re.search(r"at[ée]\s+o\s+dia\s+()()" + DATA + r"[^.\n]{0,60}?inscri", corpo, re.I)
         or re.search(r"t[êe]m\s+at[ée]\s+o\s+dia\s+()()" + DATA, corpo, re.I))
    if m:
        d["prazo"] = data_iso(m.group(3), m.group(4), ano, mes)
        d["frase_prazo"] = m.group(0).strip()
    m = re.search(r"aulas[^.\n]{0,40}?\s+de\s+" + DATA + r"\s+(?:a|at[ée])\s+" + DATA, corpo, re.I)
    if m:
        d["ini"], d["fim"] = data_iso(m.group(1), m.group(2), ano, mes), data_iso(m.group(3), m.group(4), ano, mes)
        d["frase_aulas"] = m.group(0).strip()
        resto = corpo[m.end():m.end() + 200]
        lm = re.match(r",?\s*((?:na|no|em)\s+[^.\n]+)", resto)
        if lm:
            d["local"] = lm.group(1).strip()[:160]
    m = re.search(r"carga hor[áa]ria[^.\n]{0,60}?(\d{1,4})\s*horas", corpo, re.I) or \
        re.search(r"(\d{1,4})\s*horas\s+de\s+(?:dura[çc][ãa]o|aula)", corpo, re.I)
    if m:
        d["carga"], d["frase_carga"] = m.group(1), m.group(0).strip()
    m = re.search(r"entre\s+(\d{2})\s+e\s+(\d{2})\s+anos", corpo) or \
        re.search(r"no\s+m[íi]nimo,?\s+(\d{2})\s+anos", corpo) or re.search(r"a partir de\s+(\d{2})\s+anos", corpo)
    if m:
        d["idade_min"], d["frase_idade"] = m.group(1), m.group(0)
    d["online"] = bool(re.search(r"formato on-?line|aulas on-?line|\bEAD\b|a dist[âa]ncia", corpo, re.I))
    d["parceiros"] = [nome for chave_p, nome in PARCEIROS if re.search(r"\b" + chave_p + r"\b", corpo)]
    m = re.search(r"apresentar\s+(RG[^.\n]{0,120}?)(?:\s+no primeiro dia|\.)", corpo)
    if m:
        d["documentos"], d["frase_docs"] = m.group(1).strip(), m.group(0).strip()
    return d


def nomeia(linhas, titulo):
    """A notícia fala deste curso? Procura o título (sem acentos) no título e no texto da notícia."""
    t = sem_acento(titulo)
    return t and any(t in sem_acento(l) for l in linhas[:12])


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    try:
        pagina = abrir(PAGINA)
        cursos = cursos_da_pagina(pagina)
        noticias = noticias_recentes(hoje)
    except Exception as e:  # noqa: BLE001
        print(f"Qualifica PG: a página ou a lista de notícias não abriu ({type(e).__name__}: {e}). Nada alterado.")
        return 0
    print(f"Qualifica PG: {len(cursos)} cursos na página do programa; {len(noticias)} notícias recentes do Qualifica PG.")
    lidas = []
    for data, tit, link in noticias:
        try:
            linhas = texto(abrir(link))
        except Exception as e:  # noqa: BLE001
            print(f"  notícia {link} não abriu ({type(e).__name__}).")
            continue
        ini = next((i for i, l in enumerate(linhas) if l.startswith(tit[:30])), 0)
        fim = next((i for i, l in enumerate(linhas) if i > ini and l in ("Voltar", "Compartilhar")), len(linhas))
        lidas.append((data, tit, link, linhas[ini:fim]))

    existentes = {r["ID"]: r for r in base.tabela("Cursos") if (r.get("Origem") or "") == FONTE and r.get("ID")}
    abertos, novos, fora = set(), [], []
    for secao, nome, formulario in cursos:
        titulo = titulo_legivel(nome)
        noticia = next(((d, t, l, ls) for d, t, l, ls in lidas if nomeia(ls, nome)), None)
        if not noticia:
            fora.append(f"{titulo} (sem notícia)")
            registar_pendencia(base, f"Qualifica PG: o curso «{titulo}» está na página do programa, mas não achei a notícia "
                                     "com os dados (prazo, datas, gratuidade).",
                               "Se há notícia ou edital do curso, com as datas e a frase da gratuidade.", PAGINA, origem="qualifica_pg.py")
            continue
        data_n, tit_n, link_n, linhas_n = noticia
        d = dados_da_noticia(linhas_n, data_n)
        online = d["online"] or "online" in sem_acento(secao) or "on-line" in sem_acento(secao)
        ident = "C-" + hashlib.sha1(f"{FONTE}|{sem_acento(titulo)}|{link_n}".encode()).hexdigest()[:8]
        prazo = d["prazo"] or ((datetime.date.fromisoformat(d["ini"]) - datetime.timedelta(days=1)).isoformat() if d["ini"] else "")
        if prazo and prazo < hoje:
            fora.append(f"{titulo} (inscrições até {br(prazo)})")
            continue
        abertos.add(ident)
        if ident in existentes:
            continue
        if not d["frase_gratis"] or not citacao_valida(d["frase_gratis"], "\n".join(linhas_n)):
            fora.append(f"{titulo} (gratuidade não escrita)")
            registar_pendencia(base, f"Qualifica PG: a notícia do curso «{titulo}» não traz a frase da gratuidade.",
                               "Se o curso é gratuito (e onde está escrito).", link_n, PAGINA, origem="qualifica_pg.py")
            continue
        parceiro = ", ".join(d["parceiros"])
        dur = (f"{d['carga']} horas" if d["carga"] else "") + \
              (f" (aulas de {br(d['ini'])} a {br(d['fim'])})" if d["ini"] and d["carga"] else
               (f"Aulas de {br(d['ini'])} a {br(d['fim'])}" if d["ini"] else ""))
        linha = {"Título": titulo, "Duração": dur}
        problemas = []
        if not prazo:
            problemas.append("sem prazo de inscrição nem data de início")
        if not formato_curto_valido(linha):
            problemas.append("formato curto sem 4 horas provadas (I11)")
        if d["ini"] and d["fim"] and d["fim"] < d["ini"]:
            problemas.append("a data final é anterior ao início")
        evid = [f"gratuito: «{d['frase_gratis']}» ({link_n})",
                f"inscrição aberta: curso «{nome}» em «{secao}» na página do programa ({PAGINA})",
                f"prazo: «{d['frase_prazo']}» ({link_n})" if d["frase_prazo"] else "",
                f"data: «{d['frase_aulas']}» ({link_n})" if d["frase_aulas"] else "",
                f"duração: «{d['frase_carga']}» ({link_n})" if d["frase_carga"] else "",
                f"idade: «{d['frase_idade']}» ({link_n})" if d["frase_idade"] else "",
                f"documentos: «{d['frase_docs']}» ({link_n})" if d["frase_docs"] else ""]
        comp = [x for x, ok in [("gratuito", True), ("data", bool(d["ini"])), ("duração", bool(d["carga"])),
                                ("idade", bool(d["idade_min"])), ("documentos", bool(d["documentos"]))] if ok]
        local = d["local"] or ("aulas on-line" if online else "")
        falta = ["Certificado: a notícia não diz."]
        if not d["carga"]:
            falta.append("A notícia não diz a carga horária.")
        if not d["ini"]:
            falta.append("A notícia não diz as datas das aulas.")
        if not d["local"] and not online:
            falta.append("A notícia não diz o local das aulas.")
        descricao = (f"Curso gratuito de {titulo} do programa Qualifica PG, da Prefeitura de Praia Grande"
                     + (f", com o {parceiro}" if parceiro else "") + "."
                     + (f" Aulas de {br(d['ini'])} a {br(d['fim'])}" if d["ini"] else "")
                     + (f", {local}" if local and d["ini"] else (f" Local: {re.sub(r'^(?:na|no|em) ', '', local)}" if local else ""))
                     + ("." if d["ini"] or local else "")
                     + f" Inscrição pelo formulário da Prefeitura, na página do Qualifica PG"
                     + (f", até {br(prazo)}." if prazo else "."))
        novos.append({
            "ID": ident, "Estado": "Rever" if problemas else "Publicado", "Título": titulo[:200], "Entidade": ENTIDADE,
            "Link": PAGINA, "Local": "BR-SP", "Modalidade": "online" if online else "presencial", "País": "BR",
            "Região": "São Paulo", "Cidade": "Praia Grande", "Descrição": descricao[:600], "Origem da descrição": "Resumo",
            "Necessidades": necessidades("", titulo), "Perfis": "todos", "Condição de acesso": "",
            "Requisitos": (f"Ter {d['frase_idade']}" if d["frase_idade"] else ""), "Idade mínima": d["idade_min"],
            "Documentos pedidos": d["documentos"][:300], "Certificado": "desconhecido", "Inscrições até": prazo,
            "Início": d["ini"], "Duração": dur[:200], "Link verificado": "SIM", "Primeiro visto": hoje,
            "Última verificação": hoje, "Origem": FONTE,
            "Notas": (f"{hoje}: Qualifica PG (qualifica_pg.py, 2/12/2026): curso na página do programa, dados da notícia de "
                      f"{br(data_n)} «{tit_n[:120]}». " + ("Prazo = véspera do início (a notícia não traz prazo). " if not d["prazo"] and prazo else "")
                      + (f"Problemas: {'; '.join(problemas)}." if problemas else "")),
            "Como me inscrever": ("1. Abra a página do Qualifica PG no site da Prefeitura de Praia Grande.\n"
                                  f"2. Em «{secao.title() if secao.isupper() else secao}», procure «{nome}» e clique em «Acessar».\n"
                                  "3. Preencha o formulário de inscrição"
                                  + (f" até {br(prazo)}." if prazo else ".")
                                  + "\nDúvidas: Seai, (13) 3496-5391, de segunda a sexta, das 8h30 às 16h30."),
            **VERIFICACAO_INICIAL,
            "Nota da verificação": (f"{hoje}: " + ("publicado automaticamente: curso na página do Qualifica PG (inscrição aberta) e "
                                    "gratuidade escrita na notícia da Prefeitura, conferida por código."
                                    if not problemas else "para rever: " + "; ".join(problemas) + ".")),
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
            "Evidência": " | ".join(x for x in evid if x)[:1500], "Campos comprovados": ", ".join(comp),
            "Página do curso": link_n, "Destino do link": f"lista | procurar: «{nome[:60]}»",
            "Precisa de internet": "Sim" if online else "Não",
            "O que falta confirmar": " ".join(falta), "Mudança a rever": "FALSE", "Antes de começar": "cpf",
        })
        print(f"  + {titulo[:50]} | {secao} | inscrições até {br(prazo) or '?'} | aulas {br(d['ini']) or '?'}"
              f" a {br(d['fim']) or '?'} | {dur or 'carga ?'}" + (f" | REVER: {'; '.join(problemas)}" if problemas else ""))

    alteracoes = []
    for ident, row in existentes.items():
        if row.get("Estado") == "Oculto" or (row.get("Revisto por pessoa") or "").strip():
            continue
        prazo = row.get("Inscrições até") or ""
        situacao = "Aberto" if ident in abertos and (not prazo or prazo >= hoje) else "Encerrado"
        campos = {}
        if situacao != row.get("Situação das inscrições"):
            campos["Situação das inscrições"] = situacao
        if situacao == "Aberto":
            campos["Última verificação"] = hoje
        if campos:
            alteracoes.append((row["_linha"], campos))
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"Qualifica PG: {len(novos)} cursos novos ({sum(1 for n in novos if n['Estado'] == 'Publicado')} publicados), "
          f"{len(alteracoes)} atualizados; fora: {len(fora)}" + (f" ({'; '.join(fora[:6])})" if fora else "") + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main())
