"""Cursos e oficinas gratuitos do Guia Curitiba (Prefeitura de Curitiba), lidos no Chrome do responsável.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê (2/12/2026): o responsável pediu um leitor diário do Guia Curitiba. A Prefeitura publica lá, como eventos, os
cursos gratuitos das Fazendas Urbanas, Liceus de Ofícios, Escolas de Gastronomia Social e núcleos culturais (em geral
15 horas numa semana, inscrição no próprio Guia). O site recusa o GitHub (403, sonda de 2/12/2026): o extrator
scripts/navegador/guia_curitiba.js corre no Chrome numa página de guia.curitiba.pr.gov.br, o texto vai para
estado/navegador/guia_curitiba.txt (commit) e este script corre no GitHub (passo «guia_curitiba_navegador.py» do
verificar.yml).

Regras:
- só eventos com «Evento Gratuito» escrito na página;
- ficam fora palestras, aulões, visitas, passeios, espetáculos e atividades só para crianças;
- regra I11: entram com 4 horas ou mais, provadas pela carga horária escrita na descrição ou pela soma das sessões
  (horas de início e de fim escritas no Guia); com menos de 4 horas ficam fora; sem prova ficam em «Rever»;
- cursos já começados ficam fora (não se entra a meio); o que passa do prazo ou sai do Guia fica «Encerrado»;
- prazo: o período de inscrições escrito na observação («inscrições … a 06/12»); sem ele, a véspera do início;
- requisitos copiados da página (idade), sem reescrever (regra do responsável de 25/11).
"""
import datetime
import hashlib
import os
import re
import sys

from base import VERIFICACAO_INICIAL, Base, carregar_config, frase_certificado_gratuito, registar_pendencia
from turmas import hoje_ceara, necessidades

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "guia_curitiba.txt")
MAX_DIAS = 3
SITE = "https://guia.curitiba.pr.gov.br"
FONTE = "guia_curitiba"
FORA = re.compile(r"palestra|aul[ãa]o|visita|passeio|espet[áa]culo|apresenta[çc]|show|infantil|crian[çc]as|kids|"
                  r"contação|sarau|feira|exposi[çc]", re.I)
MESES = {m: i + 1 for i, m in enumerate(["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"])}


def data_guia(s):
    """«07 de Dez de 2026, às 08:00» → 2026-12-07."""
    m = re.search(r"(\d{1,2}) de (\w{3})\w* de (\d{4})", s or "", re.I)
    if not m or m.group(2).lower()[:3] not in MESES:
        return ""
    return f"{m.group(3)}-{MESES[m.group(2).lower()[:3]]:02d}-{int(m.group(1)):02d}"


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def minutos(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def horas_da_descricao(desc):
    """Carga horária escrita («carga horária de 15 horas», «(15h)», «20 horas»); devolve (horas, frase)."""
    m = re.search(r"carga hor[áa]ria(?: total)?(?: de)?:?\s*(\d+(?:[.,]\d+)?)\s*(?:h\b|horas?)", desc, re.I) or \
        re.search(r"\((\d+(?:[.,]\d+)?)\s*h(?:oras)?\)", desc, re.I)
    if m:
        return float(m.group(1).replace(",", ".")), m.group(0)
    return None, ""


def horas_do_horario(desc, n_dias):
    """«Horário: das 8h às 12h e das 13h às 17h» × número de dias; devolve (horas, frase)."""
    m = re.search(r"Hor[áa]rio:?\s*((?:das?\s*)?\d{1,2}h\d{0,2}\s*(?:às|a)\s*\d{1,2}h\d{0,2}"
                  r"(?:\s*e\s*(?:das?\s*)?\d{1,2}h\d{0,2}\s*(?:às|a)\s*\d{1,2}h\d{0,2})?)", desc, re.I)
    if not m or not n_dias:
        return None, ""
    total = 0
    for a, am, b, bm in re.findall(r"(\d{1,2})h(\d{0,2})\s*(?:às|a)\s*(\d{1,2})h(\d{0,2})", m.group(1)):
        total += (int(b) * 60 + int(bm or 0)) - (int(a) * 60 + int(am or 0))
    return (total * n_dias / 60 if total > 0 else None), m.group(0)


SUB = re.compile(r"^\s*(?P<tit>[^/\n]{3,80}?)\s*/\s*(?P<per>\d{1,2}(?:/\d{1,2})?\s*(?:a|até)\s*\d{1,2}/\d{1,2})\s*/\s*"
                 r"(?P<hor>\d{1,2}h\d{0,2}\s*(?:às|a)\s*\d{1,2}h\d{0,2})", re.M | re.I)


def sub_cursos(e):
    """Eventos-guarda-chuva («DEZEMBRO - ESCOLA DE GASTRONOMIA SOCIAL …») trazem vários cursos na descrição, um por
    linha: «Bolachas Natalinas / 07 a 11/12 / 13h30 às 16h30». Devolve um evento por curso (ou o próprio evento)."""
    achados = list(SUB.finditer(e["desc"]))
    if not achados:
        return [e]
    ano = data_guia(e["ini"])[:4] or str(datetime.date.today().year)
    saida = []
    for m in achados:
        a = re.match(r"(\d{1,2})(?:/(\d{1,2}))?\s*(?:a|até)\s*(\d{1,2})/(\d{1,2})", m.group("per"))
        d1, m1, d2, m2 = a.groups()
        try:
            ini = datetime.date(int(ano), int(m1 or m2), int(d1))
            fim = datetime.date(int(ano), int(m2), int(d2))
        except ValueError:
            continue
        dias = [ini + datetime.timedelta(days=k) for k in range((fim - ini).days + 1)]
        dias = [d for d in dias if d.weekday() < 5] or dias
        h1, m1_, h2, m2_ = re.match(r"(\d{1,2})h(\d{0,2})\s*(?:às|a)\s*(\d{1,2})h(\d{0,2})", m.group("hor")).groups()
        ses = ";".join(f"{d.strftime('%d/%m/%Y')} {int(h1):02d}:{int(m1_ or 0):02d}-{int(h2):02d}:{int(m2_ or 0):02d}" for d in dias)
        n = dict(e)
        n.update({"sub": m.group("tit").strip(" -–•·"), "sub_linha": m.group(0).strip(), "ini_iso": ini.isoformat(),
                  "fim_iso": fim.isoformat(), "sessoes": ses})
        saida.append(n)
    return saida


def ler():
    if not os.path.exists(FICHEIRO):
        return None
    lido, eventos = "", []
    campos = ["id", "slug", "titulo", "cat", "ini", "fim", "local", "end", "gratuito", "por", "sessoes", "insc", "desc", "obs"]
    for linha in open(FICHEIRO, encoding="utf-8").read().replace("\u2028", " ").replace("\u2029", " ").split("\n"):
        p = linha.split("|")
        if p[0] == "#LIDO" and len(p) > 1:
            lido = p[1].strip()
        elif p[0] == "E" and len(p) >= 15:
            e = dict(zip(campos, [x.strip() for x in p[1:15]]))
            e["desc"] = e["desc"].replace("¶", "\n")
            e["obs"] = e["obs"].replace("¶", "\n")
            eventos.append(e)
    return lido, eventos


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    r = ler()
    if not r:
        print("Guia Curitiba: não há leitura do Chrome (estado/navegador/guia_curitiba.txt). Nada alterado.")
        return 0
    lido, eventos = r
    if not lido or (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(lido)).days > MAX_DIAS:
        print(f"Guia Curitiba: a leitura do Chrome é de {lido or '?'} (mais de {MAX_DIAS} dias). Nada alterado.")
        return 0
    print(f"Guia Curitiba: leitura do Chrome de {lido}: {len(eventos)} eventos gratuitos de cursos e oficinas.")
    por_id, links = {}, set()
    for row in base.tabela("Cursos"):
        if row.get("ID") and (row.get("Link") or "").startswith(SITE + "/evento/"):
            por_id[row["ID"]] = row
            links.add(row["Link"].strip().rstrip("/"))
    lidos = {}
    novos, fora, rever = [], [], 0
    for e in [s for ev in eventos for s in sub_cursos(ev)]:
        link = f"{SITE}/evento/{e['slug']}"
        titulo = re.sub(r"\s+", " ", e["titulo"]).strip()
        ini, fim = data_guia(e["ini"]), data_guia(e["fim"]) or data_guia(e["ini"])
        if e.get("sub"):
            local_curto = re.sub(r"\s*[-_–]\s*Endere[çc]o.*$", "", e["local"]).strip()
            if re.search(r"gastronomia social", e["titulo"], re.I) and not re.search(r"gastronomia", local_curto, re.I):
                local_curto = f"Escola de Gastronomia Social {local_curto}".strip()
            titulo = f"{e['sub']} – {local_curto}" if local_curto else e["sub"]
            ini, fim = e["ini_iso"], e["fim_iso"]
            link_id = f"{link}#{re.sub(r'[^a-z0-9]+', '-', e['sub'].lower()).strip('-')}"
        else:
            link_id = link
        if e["gratuito"] != "1" or not titulo or not ini:
            continue
        if FORA.search(titulo):
            fora.append(f"{titulo[:45]} (não é curso)")
            continue
        m_insc = re.search(r"inscri[çc][õo]es[^\n]{0,40}?(\d{2}/\d{2})(?:/(\d{4}))?\s*(?:a|até)\s*(\d{2}/\d{2})(?:/(\d{4}))?",
                           e["obs"] + "\n" + e["desc"], re.I)
        if m_insc:
            ano = m_insc.group(4) or ini[:4]
            d, mth = m_insc.group(3).split("/")
            prazo = f"{ano}-{mth}-{d}"
        else:
            prazo = (datetime.date.fromisoformat(ini) - datetime.timedelta(days=1)).isoformat()
        ident = "C-" + hashlib.sha1(f"{link_id}|{titulo.lower()}".encode()).hexdigest()[:8]
        lidos[ident] = {"prazo": prazo, "ini": ini}
        for row in por_id.values():  # linhas criadas à mão com outro título: a mesma página conta como a mesma
            if not e.get("sub") and row["Link"].strip().rstrip("/") == link:
                lidos[row["ID"]] = lidos[ident]
        if ident in por_id or (not e.get("sub") and link in links):
            continue
        if ini <= hoje:
            fora.append(f"{titulo[:45]} (começa ou começou a {br(ini)})")
            continue
        sessoes = [s for s in e["sessoes"].split(";") if s]
        dias = sorted({s.split(" ")[0] for s in sessoes})
        m_datas = re.search(r"Datas?:([^\n]+)", e["desc"])
        n_dias = max(len(dias), len(re.findall(r"\b\d{1,2}/\d{1,2}\b", m_datas.group(1))) if m_datas else 0)
        h, frase_h = horas_da_descricao(e["desc"])
        if h is None:
            h, frase_h = horas_do_horario(e["desc"], n_dias or 1)
        curso_cat = bool(re.search(r"cursos e workshops", e["cat"], re.I)) or bool(e.get("sub"))
        if h is None and sessoes and curso_cat:  # soma das sessões só para cursos (oficinas soltas de museu não somam)
            h = sum(minutos(s.split(" ")[1].split("-")[1]) - minutos(s.split(" ")[1].split("-")[0]) for s in sessoes) / 60
            frase_h = "; ".join(sessoes[:6])
        # I11 revista (22/12/2026): com menos de 4 horas, só com certificado gratuito escrito na página do evento
        frase_cert = frase_certificado_gratuito(e["desc"] + "\n" + e["obs"]) if (h is not None and h < 4) else ""
        if h is not None and h < 4 and not frase_cert:
            fora.append(f"{titulo[:45]} ({h:g} h, I11)")
            continue
        if h is None and not curso_cat:
            fora.append(f"{titulo[:45]} (sem carga horária e fora de «Cursos e workshops»)")
            continue
        m_idade = re.search(r"(?:idade )?a partir de (\d{1,2}) anos|(\d{1,2}) anos ou mais|maiores de (\d{1,2}) anos",
                            e["obs"] + "\n" + e["desc"], re.I)
        idade = next((g for g in m_idade.groups() if g), "") if m_idade else ""
        m_hor = re.search(r"Hor[áa]rio:?[^\n]{3,80}", e["desc"])
        h_txt = (f"{h:g} horas" if h else "") + (f" ({m_hor.group(0).strip()})" if m_hor else "")
        estado = "Publicado" if h else "Rever"
        if estado == "Rever":
            rever += 1
        entidade = "Prefeitura de Curitiba" + (f" ({e['por']})" if e["por"] else "")
        desc_curta = re.sub(r"\s+", " ", e["desc"]).strip()
        evid = [f"gratuito: «Evento Gratuito» ({link})",
                f"data: «Início: {e['ini']}» ({link})",
                f"inscrição: «{m_insc.group(0).strip()}» ({link})" if m_insc else "",
                f"curso: «{e['sub_linha']}» ({link})" if e.get("sub") else "",
                f"duração: «{frase_h}» ({link})" if frase_h else "",
                f"idade: «{m_idade.group(0)}» ({link})" if m_idade else "",
                f"certificado: «{frase_cert}» ({link})" if frase_cert else ""]
        comp = [x for x, ok in [("gratuito", True), ("data", True), ("duração", bool(h)), ("idade", bool(m_idade)), ("certificado", bool(frase_cert))] if ok]
        linha = {
            "ID": ident,
            "Estado": estado, "Título": titulo[:200], "Entidade": entidade[:200], "Link": link, "Local": "BR-PR",
            "Modalidade": "presencial", "País": "BR", "Região": "Paraná", "Cidade": "Curitiba",
            "Descrição": desc_curta[:600], "Origem da descrição": "Texto da página" if desc_curta else "",
            "Necessidades": necessidades(e["cat"], titulo), "Perfis": "todos",
            "Requisitos": (f"Ter {idade} anos ou mais" if idade else ""), "Idade mínima": idade,
            "Certificado": "gratuito" if frase_cert else "desconhecido", "Inscrições até": prazo, "Início": ini, "Duração": h_txt[:200],
            "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": FONTE,
            "Notas": (f"{hoje}: Guia Curitiba, lido no Chrome (guia_curitiba_navegador.py; pedido do responsável de 2/12/2026). "
                      f"Local: {e['local'] or '?'} ({e['end'] or '?'}); sessões: {e['sessoes'] or '?'}; fim {br(fim)}.")[:900],
            "Como me inscrever": ("1. Abra a página do curso no Guia Curitiba.\n"
                                  + (f"2. Use o link de inscrição da página ({e['insc']}).\n" if e["insc"] else "2. Siga as instruções de inscrição da página.\n")
                                  + f"3. Inscreva-se até {br(prazo)}.\n4. Vá ao local no primeiro dia: {e['local'] or 'ver a página'}."),
            **VERIFICACAO_INICIAL,
            "Nota da verificação": (f"{hoje}: publicado automaticamente: evento gratuito do Guia Curitiba com carga horária provada (I11)."
                                    if estado == "Publicado" else f"{hoje}: em Rever: a página não prova as 4 horas (I11)."),
            "Situação das inscrições": "Aberto" if hoje <= prazo else "Encerrado", "Verificar automaticamente": "FALSE",
            "Evidência": " | ".join(x for x in evid if x)[:1500], "Campos comprovados": ", ".join(comp),
            "Página do curso": link, "Destino do link": (f"lista | procurar: «{e['sub'][:60]}»" if e.get("sub") else "curso"),
            "O que falta confirmar": (("" if frase_cert else "Certificado: a página não diz.") + ("" if h else " Carga horária: a página não diz (I11).")
                                      + (" A página não diz até quando há inscrição (prazo = véspera do início)." if not m_insc else "")),
            "Mudança a rever": "FALSE",
        }
        novos.append(linha)
        print(f"  + {titulo[:60]} | {h_txt[:40]} | {e['local'][:30]} | {br(ini)} | {estado}")
    alteracoes = []
    for ident, row in por_id.items():
        if row.get("Estado") == "Oculto" or (row.get("Revisto por pessoa") or "").strip():
            continue
        info = lidos.get(ident)
        situacao = "Aberto" if info and hoje <= info["prazo"] else "Encerrado"
        campos = {}
        if situacao != row.get("Situação das inscrições"):
            campos["Situação das inscrições"] = situacao
        if info:
            campos["Última verificação"] = hoje
        if campos:
            alteracoes.append((row["_linha"], campos))
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    if not eventos:
        registar_pendencia(base, "Guia Curitiba: a leitura do Chrome não trouxe nenhum curso ou oficina gratuitos.",
                           "Se o Guia mudou (lista de eventos, botão «Ver mais») e o extrator precisa de ajuste.", SITE,
                           origem="guia_curitiba_navegador.py")
    base.guardar()
    print(f"Guia Curitiba: {len(novos)} cursos novos ({len(novos) - rever} publicados, {rever} em Rever), "
          f"{len(alteracoes)} atualizados; fora: {len(fora)} ({'; '.join(fora[:6])}).")
    curtos = [f for f in fora if "I11)" in f]
    print(f"Guia Curitiba: {len(curtos)} com menos de 4 horas e sem certificado gratuito escrito (I11)"
          + (f": {'; '.join(curtos[:10])}." if curtos else "."))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Guia Curitiba: erro ({type(e).__name__}: {e}).")
        raise
