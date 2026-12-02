"""Cursos mensais dos Centros Profissionalizantes da Prefeitura de Uberlândia, lidos no Chrome do responsável.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê (2/12/2026): o responsável pediu um leitor para Uberlândia (700 mil habitantes, 1 curso presencial na base). A
Secretaria Municipal de Desenvolvimento Social publica todo mês uma notícia com os cursos gratuitos dos Centros
Profissionalizantes («Prefeitura oferece 26 Cursos Profissionalizantes gratuitos em novembro…»), centro a centro,
com «Período» e horário de cada turma. O site recusa o GitHub (403): o extrator scripts/navegador/uberlandia.js corre
no Chrome numa página de www.uberlandia.mg.gov.br, o texto vai para estado/navegador/uberlandia.txt (commit) e este
script corre no GitHub (passo «uberlandia_navegador.py» do verificar.yml).

Regras:
- gratuito: a frase da notícia («oferecerão, gratuitamente») conferida por código; sem ela, nada é publicado;
- uma linha por curso, centro e período; só turmas que ainda não começaram; o que já começou fica «Encerrado»;
- a notícia diz que «as inscrições estão abertas permanentemente e devem ser feitas no local de realização do curso»:
  prazo = véspera do início (regra da casa para inscrições sem data);
- regra I11: horas = dias de aula (pelo período e pelos dias da semana escritos) × duração do horário; com menos de 4
  horas ficam fora; os horários alternativos («13h às 15h / 15h às 17h») são turmas à escolha: conta o primeiro;
- requisitos copiados da notícia (idade mínima, renda familiar, escolaridade compatível, documentos).
"""
import datetime
import hashlib
import os
import re
import sys

from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia
from turmas import hoje_ceara, necessidades

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "uberlandia.txt")
MAX_DIAS = 3
FONTE = "uberlandia"
FRASE_GRATIS = "oferecerão, gratuitamente"
DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def dia_semana(nome):
    n = nome.lower().replace("terca", "terça").replace("sabado", "sábado")
    return next((i for i, d in enumerate(DIAS_SEMANA) if n.startswith(d[:3])), None)


def periodo(texto, ano_post, mes_post):
    """«05/11 (quinta-feira)», «09 a 13/11 (segunda a sexta-feira)», «23/11 a 11/12 (…)» → (início, fim, dias de aula)."""
    texto = re.sub(r"(\d)[ºª°]", r"\1", texto)
    m = re.search(r"(\d{1,2})(?:/(\d{1,2}))?\s*(?:a|até)\s*(\d{1,2})/(\d{1,2})", texto) or \
        re.search(r"(\d{1,2})/(\d{1,2})()()", texto)
    if not m:
        return "", "", 0
    d1, m1, d2, m2 = m.groups()
    if not d2:  # um só dia
        d2, m2 = d1, m1
    m1 = m1 or m2

    def data(d, mes):
        ano = ano_post + (1 if int(mes) < mes_post - 6 else 0)
        return datetime.date(ano, int(mes), int(d))
    try:
        ini, fim = data(d1, m1), data(d2, m2)
    except ValueError:
        return "", "", 0
    par = re.search(r"\(([^)]*)\)", texto)
    permitidos = set(range(7))
    if par:
        p = par.group(1).lower()
        intervalo = re.search(r"(\w+)(?:-feira)?\s+a\s+(\w+)", p)
        nomes = [dia_semana(x) for x in re.findall(r"segunda|terça|terca|quarta|quinta|sexta|sábado|sabado|domingo", p)]
        nomes = [x for x in nomes if x is not None]
        if intervalo and len(nomes) >= 2 and " a " in p and len(nomes) == 2:
            a, b = nomes
            permitidos = set(range(a, b + 1)) if a <= b else set(range(a, 7)) | set(range(0, b + 1))
        elif nomes:
            permitidos = set(nomes)
    n = sum(1 for k in range((fim - ini).days + 1) if (ini + datetime.timedelta(days=k)).weekday() in permitidos)
    return ini.isoformat(), fim.isoformat(), n


def duracao_horario(texto):
    """«13h30 às 17h30» (ou o primeiro de «13h às 15h / 15h às 17h») → horas por dia."""
    m = re.search(r"(\d{1,2})h(\d{0,2})\s*(?:às|as|a)\s*(\d{1,2})h(\d{0,2})", texto)
    if not m:
        return None, ""
    a, am, b, bm = m.groups()
    mins = (int(b) * 60 + int(bm or 0)) - (int(a) * 60 + int(am or 0))
    return (mins / 60 if mins > 0 else None), m.group(0)


def turno(texto):
    m = re.search(r"(\d{1,2})h", texto)
    if not m:
        return ""
    h = int(m.group(1))
    return "manhã" if h < 12 else ("tarde" if h < 18 else "noite")


def ler():
    if not os.path.exists(FICHEIRO):
        return None
    lido, posts = "", []
    for linha in open(FICHEIRO, encoding="utf-8").read().splitlines():
        p = linha.split("|")
        if p[0] == "#LIDO" and len(p) > 1:
            lido = p[1].strip()
        elif p[0] == "#POST" and len(p) >= 5:
            posts.append({"id": p[1], "data": p[2], "link": p[3], "titulo": "|".join(p[4:]), "linhas": []})
        elif p[0] == "L" and posts:
            posts[-1]["linhas"].append("|".join(p[1:]).strip())
    return lido, posts


def cursos_do_post(post):
    """Percorre as linhas: «Centro Profissionalizante X», endereço, depois blocos título / Período / horário."""
    ano, mes = int(post["data"][:4]), int(post["data"][5:7])
    texto = "\n".join(post["linhas"])
    cursos, centro, endereco = [], "", ""
    linhas = post["linhas"]
    i = 0
    while i < len(linhas):
        l = linhas[i]
        if re.match(r"Centro Profissionalizante\b", l) and len(l) < 80:
            centro, endereco = l.strip(), (linhas[i + 1] if i + 1 < len(linhas) else "")
            i += 2
            continue
        if centro and i + 2 < len(linhas) and re.match(r"Per[íi]odo\s*:", linhas[i + 1], re.I):
            titulo, per, hor = l, linhas[i + 1], linhas[i + 2]
            ini, fim, n = periodo(per, ano, mes)
            h_dia, frase_h = duracao_horario(hor)
            cursos.append({"titulo": titulo, "centro": centro, "endereco": endereco, "periodo": per, "horario": hor,
                           "ini": ini, "fim": fim, "dias": n, "h_dia": h_dia, "frase_h": frase_h})
            i += 3
            continue
        i += 1
    return cursos, texto


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    r = ler()
    if not r:
        print("Uberlândia: não há leitura do Chrome (estado/navegador/uberlandia.txt). Nada alterado.")
        return 0
    lido, posts = r
    if not lido or (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(lido)).days > MAX_DIAS:
        print(f"Uberlândia: a leitura do Chrome é de {lido or '?'} (mais de {MAX_DIAS} dias). Nada alterado.")
        return 0
    existentes = {row["ID"]: row for row in base.tabela("Cursos") if (row.get("Origem") or "") == FONTE and row.get("ID")}
    vistos, novos, fora = set(), [], []
    total = 0
    for post in posts:
        cursos, texto = cursos_do_post(post)
        total += len(cursos)
        gratis = citacao_valida(FRASE_GRATIS, texto)
        m_req = re.search(r"Os interessados devem ter[^.]+\.", texto)
        m_docs = re.search(r"apresentar ([^.]+)\.", texto)
        m_idade = re.search(r"idade m[íi]nima de (\d{1,2}) anos", texto)
        m_renda = re.search(r"renda familiar de, no m[áa]ximo, ([^.,]+sal[áa]rios m[íi]nimos)", texto)
        m_insc = re.search(r"As inscrições estão abertas permanentemente[^.]*\.", texto)
        print(f"Uberlândia: notícia de {br(post['data'])} ({post['titulo'][:70]}): {len(cursos)} turmas; gratuidade "
              f"{'conferida' if gratis else 'NÃO conferida'}.")
        if not gratis:
            registar_pendencia(base, "Uberlândia: a frase da gratuidade não foi achada na notícia dos cursos do mês.",
                               "Se a notícia diz que os cursos são gratuitos (e como).", post["link"], origem="uberlandia_navegador.py")
            continue
        for c in cursos:
            titulo = re.sub(r"\s+", " ", c["titulo"]).strip(" ·•-–")
            ident = "C-" + hashlib.sha1(f"{post['link']}|{c['centro']}|{titulo.lower()}|{c['ini']}".encode()).hexdigest()[:8]
            vistos.add(ident)
            if ident in existentes or not c["ini"]:
                continue
            if c["ini"] <= hoje:
                continue
            h = (c["h_dia"] or 0) * c["dias"] if c["h_dia"] and c["dias"] else None
            if h is not None and h < 4:
                fora.append(f"{titulo[:40]} ({h:g} h, I11)")
                continue
            prazo = (datetime.date.fromisoformat(c["ini"]) - datetime.timedelta(days=1)).isoformat()
            centro_curto = c["centro"].replace("Centro Profissionalizante", "").strip()
            h_txt = (f"{h:g} horas" if h else "") + f" ({c['periodo'].replace('Período:', '').strip()}, {c['horario']})"
            evid = [f"gratuito: «{FRASE_GRATIS}» ({post['link']})",
                    f"data: «{c['periodo']}» ({post['link']})",
                    f"duração: «{c['horario']}» ({post['link']})" if h else "",
                    f"idade: «{m_idade.group(0)}» ({post['link']})" if m_idade else "",
                    f"renda: «{m_renda.group(0)}» ({post['link']})" if m_renda else "",
                    f"documentos: «{m_docs.group(0)[:200]}» ({post['link']})" if m_docs else "",
                    f"inscrição: «{m_insc.group(0)}» ({post['link']})" if m_insc else ""]
            comp = [x for x, ok in [("gratuito", True), ("data", True), ("duração", bool(h)), ("idade", bool(m_idade)),
                                    ("renda", bool(m_renda)), ("documentos", bool(m_docs))] if ok]
            novos.append({
                "ID": ident, "Estado": "Publicado" if h else "Rever",
                "Título": f"{titulo} – Centro Profissionalizante {centro_curto}"[:200],
                "Entidade": "Prefeitura de Uberlândia (Secretaria Municipal de Desenvolvimento Social, Centros Profissionalizantes)",
                "Link": post["link"], "Local": "BR-MG", "Modalidade": "presencial", "País": "BR", "Região": "Minas Gerais",
                "Cidade": "Uberlândia",
                "Descrição": (f"Curso gratuito de {titulo} no Centro Profissionalizante {centro_curto} ({c['endereco']}), "
                              f"de {br(c['ini'])} a {br(c['fim'])}, {c['horario']}. Inscrição no próprio centro, com documentos."),
                "Origem da descrição": "Resumo", "Necessidades": necessidades("", titulo), "Perfis": "todos",
                "Condição de acesso": (m_renda.group(0) if m_renda else "")[:200],
                "Requisitos": (m_req.group(0) if m_req else "")[:600], "Idade mínima": m_idade.group(1) if m_idade else "",
                "Renda máxima": m_renda.group(1) if m_renda else "",
                "Documentos pedidos": (m_docs.group(1) if m_docs else "")[:400], "Turno": turno(c["horario"]),
                "Certificado": "desconhecido", "Inscrições até": prazo, "Início": c["ini"], "Duração": h_txt[:200],
                "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": FONTE,
                "Notas": (f"{hoje}: Centros Profissionalizantes de Uberlândia, notícia de {br(post['data'])} lida no Chrome "
                          f"(uberlandia_navegador.py; pedido do responsável de 2/12/2026). Prazo = véspera do início: a notícia "
                          f"diz que as inscrições estão abertas permanentemente, no local do curso."),
                "Como me inscrever": (f"1. Vá ao Centro Profissionalizante {centro_curto} ({c['endereco']}).\n"
                                      "2. Leve documento de identidade com foto e CPF originais e comprovantes de endereço e de renda familiar.\n"
                                      f"3. Faça a inscrição antes do início do curso ({br(c['ini'])})."),
                **VERIFICACAO_INICIAL,
                "Nota da verificação": (f"{hoje}: publicado automaticamente: curso da lista mensal da Prefeitura, gratuidade escrita "
                                        "na notícia (conferida por código) e carga horária pelo período e pelo horário (I11)."),
                "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                "Evidência": " | ".join(x for x in evid if x)[:1500], "Campos comprovados": ", ".join(comp),
                "Página do curso": post["link"], "Destino do link": f"lista | procurar: «{titulo[:60]}»",
                "O que falta confirmar": "Certificado: a notícia não diz. A notícia não diz quantas vagas tem cada turma nem como se preenchem.",
                "Mudança a rever": "FALSE",
            })
            print(f"  + {titulo[:50]} | {centro_curto} | {br(c['ini'])} | {h_txt[:40]}")
    alteracoes = []
    for ident, row in existentes.items():
        if row.get("Estado") == "Oculto" or (row.get("Revisto por pessoa") or "").strip():
            continue
        ini = row.get("Início") or ""
        situacao = "Aberto" if ident in vistos and ini > hoje else "Encerrado"
        if situacao != row.get("Situação das inscrições"):
            alteracoes.append((row["_linha"], {"Situação das inscrições": situacao, "Última verificação": hoje}))
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"Uberlândia: {total} turmas lidas; {len(novos)} cursos novos, {len(alteracoes)} atualizados; fora: {len(fora)} "
          f"({'; '.join(fora[:6])}).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Uberlândia: erro ({type(e).__name__}: {e}).")
        raise
