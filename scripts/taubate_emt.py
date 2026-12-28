"""Escolas do Trabalho da Prefeitura de Taubaté (SP): próximas turmas, lidas por código, sem Claude (22/12/2026).

A página pública https://emt.sigadep.com.br/proximas-turmas lista as turmas gratuitas («Cursos gratuitos com datas,
horários e vagas»). Cada turma é um <article class="pt-cartao"> com data-aberta e data-vagas; o texto traz o código e a
unidade, as datas, o turno e o horário, os dias, a carga horária, a idade mínima, os requisitos e as vagas que restam.
A matrícula é na unidade, sem data-limite: a turma conta como aberta enquanto a página disser «Matrículas abertas».

Os 57 cursos foram criados à mão a 18/12/2026, um por curso (todas as unidades), com as turmas na descrição. Este
leitor mantém esses cursos: refaz a descrição, o início, a duração, o turno e a idade a partir das turmas abertas;
sem nenhuma turma aberta, o curso passa a Expirado; um curso novo na lista é criado com os mesmos dados fixos (unidades,
documentos, condição de acesso) dos que já existem. Página que não abre, ou sem turmas: nada muda (regra T34).
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import html as _html
import os
import re
import sys
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, registo_historico, texto_de_html
from comum import baixar
from turmas import hoje_ceara, id_curso, necessidades

LISTA = "https://emt.sigadep.com.br/proximas-turmas"
ENTIDADE = "Escolas do Trabalho da Prefeitura de Taubaté"
ORIGEM = "taubate_emt"
FRASE_PAGINA = "Cursos gratuitos com datas, horários e vagas."
TURNOS = ("Manhã", "Tarde", "Noite")
# passos da inscrição quando o curso aponta para as unidades em «Onde se inscrever» (28/12/2026): o site mostra ali o
# endereço e o telefone só das unidades com turma, em vez da lista das oito no texto
PASSOS = ("1. Veja na descrição em que unidade há turma e confira na página oficial se ainda há vaga.\n"
          "2. Vá a essa unidade para fazer a matrícula. O endereço e o telefone de cada unidade com turma estão em "
          "«Onde se inscrever», aqui nesta página. O DDD dos telefones é 12.\n"
          "3. Leve os documentos originais e, se o curso pedir, o certificado do curso anterior.")


def limpo(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def chave(s):
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def iso(d):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", d or "")
    return f"{m[3]}-{m[2]}-{m[1]}" if m else ""


def br(d, ano=True):
    return f"{d[8:10]}/{d[5:7]}" + (f"/{d[:4]}" if ano else "") if d else ""


def hora(h):
    hh, mm = h.split(":")
    return f"{int(hh)}h" + (mm if mm != "00" else "")


def turmas_da_pagina(pag):
    turmas = []
    for m in re.finditer(r'<article class="pt-cartao[^"]*"([^>]*)>(.*?)</article>', pag, re.S):
        attrs, corpo = m.group(1), m.group(2)
        dados = dict(re.findall(r'data-([a-z-]+)="([^"]*)"', attrs))
        nome = limpo((re.search(r'<h4 class="pt-curso">(.*?)</h4>', corpo, re.S) or [None, ""])[1])
        sigla = limpo((re.search(r'<p class="pt-sigla">(.*?)</p>', corpo, re.S) or [None, ""])[1])
        codigo, _, unidade = (x.strip() for x in sigla.partition("·"))
        li = {ic: limpo(tx) for ic, tx in re.findall(r'<li>\s*<i class="bi (bi-[a-z-]+)"[^>]*>\s*</i>\s*<span>(.*?)</span>', corpo, re.S)}
        datas = re.findall(r"\d{2}/\d{2}/\d{4}", li.get("bi-calendar-event", ""))
        turno_h = re.match(r"(Manhã|Tarde|Noite)\s*,\s*(\d{1,2}:\d{2})\s*às\s*(\d{1,2}:\d{2})", li.get("bi-clock", ""))
        idade = re.search(r"(\d{1,2})\s*anos", li.get("bi-person-check", ""))
        horas = re.search(r"(\d+)\s*horas?", li.get("bi-hourglass-split", ""))
        req = re.search(r'<details class="pt-requisitos">.*?</summary>\s*<div>(.*?)</div>', corpo, re.S)
        vagas = re.search(r"<strong>(\d+)</strong>\s*vagas?\s+de\s+(\d+)", corpo)
        if not nome:
            continue
        turmas.append({
            "nome": nome, "codigo": codigo, "unidade": unidade,
            "ini": iso(datas[0]) if datas else "", "fim": iso(datas[1]) if len(datas) > 1 else "",
            "turno": turno_h[1] if turno_h else "", "horario": f"{hora(turno_h[2])} às {hora(turno_h[3])}" if turno_h else "",
            "dias": li.get("bi-calendar-week", ""), "horas": int(horas[1]) if horas else 0,
            "idade": idade[1] if idade else "", "requisitos": [limpo(x) for x in re.split(r"<br\s*/?>", req[1]) if limpo(x)] if req else [],
            "vagas": int(vagas[1]) if vagas else 0,
            "aberta": dados.get("aberta") == "1" and "Matrículas abertas" in limpo(corpo) and bool(vagas and int(vagas[1]) > 0),
            "frase": " ".join(li[k] for k in ("bi-calendar-event", "bi-clock", "bi-calendar-week", "bi-hourglass-split",
                                               "bi-person-check") if li.get(k)),
        })
    return turmas


def campos_do_curso(ts, hoje, texto):
    """Campos que dependem das turmas abertas de um curso."""
    ts = sorted(ts, key=lambda t: (t["ini"], t["unidade"]))
    horas = sorted({t["horas"] for t in ts if t["horas"]})
    dur = (f"{horas[0]} horas" if len(horas) == 1 else f"de {horas[0]} a {horas[-1]} horas, conforme a turma") if horas else ""
    vagas = sum(t["vagas"] for t in ts)
    n = len(ts)
    partes = [f"{t['unidade']}: {t['dias'].lower()}, {t['horario']}, {br(t['ini'], False)} a {br(t['fim'], False)}"
              + (f", {t['horas']} horas" if t["horas"] else "") for t in ts]
    descricao = (f"Curso presencial e gratuito nas Escolas do Trabalho da Prefeitura de Taubaté"
                 + (f", com duração de {dur}" if dur else "") + ". "
                 + f"{n} turma{'s' if n > 1 else ''} com matrícula aberta e {vagas} vaga{'s' if vagas != 1 else ''} em {br(hoje)}. "
                 + "; ".join(partes) + ".")
    campos = {"Descrição": descricao[:900], "Origem da descrição": "Resumo", "Início": ts[0]["ini"], "Duração": dur,
              "Turno": ", ".join(x for x in TURNOS if any(t["turno"] == x for t in ts))}
    idades = {t["idade"] for t in ts}
    reqs = {tuple(t["requisitos"]) for t in ts}
    if len(idades) == 1 and len(reqs) == 1:
        idade = idades.pop()
        campos["Idade mínima"] = idade
        campos["Requisitos"] = "\n".join(([f"A partir de {idade} anos"] if idade else []) + list(reqs.pop()))
    prova = next((t for t in ts if t["frase"] and citacao_valida(t["frase"], texto)), None)
    return campos, prova


def evidencia_nova(antiga, prova):
    partes = [p for p in (antiga or "").split(" | ")
              if p.strip() and not p.startswith(("situação:", "início, duração, idade, turno:"))]
    partes.append(f"situação: «Matrículas abertas» ({LISTA})")
    if prova:
        partes.append(f"início, duração, idade, turno: «{prova['frase']}» ({LISTA}, turma {prova['codigo']})")
    return " | ".join(partes)[:1500]


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    try:
        pag = baixar(LISTA, timeout=90).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"Escolas do Trabalho (Taubaté): a página não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if not ensaio:
            registar_pendencia(base, f"Escolas do Trabalho (Taubaté): a lista de próximas turmas não abriu ({type(e).__name__}).",
                               "Se a página abre no seu navegador.", LISTA, origem="taubate_emt.py")
        return 0
    texto = texto_de_html(pag.encode("utf-8"))
    turmas = turmas_da_pagina(pag)
    if len(turmas) < 10 or not citacao_valida(FRASE_PAGINA, texto):
        print(f"Escolas do Trabalho (Taubaté): {len(turmas)} turmas lidas e frase de gratuidade "
              f"{'presente' if citacao_valida(FRASE_PAGINA, texto) else 'ausente'}. Nada alterado (regra T34).")
        if not ensaio:
            registar_pendencia(base, "Escolas do Trabalho (Taubaté): a lista veio sem turmas ou sem a frase de cursos gratuitos; nada mudou.",
                               "Se a página mostra as turmas no seu navegador.", LISTA, origem="taubate_emt.py")
        return 0
    abertas = {}
    for t in turmas:
        if t["aberta"]:
            abertas.setdefault(chave(t["nome"]), []).append(t)
    print(f"Escolas do Trabalho (Taubaté): {len(turmas)} turmas, {sum(len(v) for v in abertas.values())} com matrícula aberta, "
          f"{len(abertas)} cursos.")

    linhas = [r for r in base.tabela("Cursos") if (r.get("Entidade") or "").strip() == ENTIDADE and r.get("ID")]
    por_chave = {}
    for r in linhas:
        por_chave.setdefault(chave(r.get("Título")), r)
    modelo = next((r for r in linhas if r.get("Como me inscrever") and r.get("Documentos pedidos")), None)
    # unidades com endereço na aba Organizações («Escola do Trabalho – Estiva»): o curso aponta para as unidades das suas
    # turmas abertas em «Onde se inscrever», e o site mostra o endereço e o telefone de cada uma (28/12/2026)
    orgs = {}
    if "Organizações" in base.abas():
        for o in base.tabela("Organizações"):
            if (o.get("Entidade responsável") or "").strip() == ENTIDADE and o.get("ID"):
                orgs[chave((o.get("Nome") or "").split("–")[-1])] = o["ID"].strip()

    def onde(ts):
        ids = list(dict.fromkeys(orgs.get(chave(t["unidade"]), "") for t in sorted(ts, key=lambda t: (t["ini"], t["unidade"]))))
        return ", ".join(ids) if ids and all(ids) else ""
    alteracoes, historico, novos = [], [], []
    for k, r in por_chave.items():
        ts = abertas.get(k)
        if ts:
            campos, prova = campos_do_curso(ts, hoje, texto)
            if orgs:
                campos["Onde se inscrever"] = onde(ts)
                if campos["Onde se inscrever"]:
                    campos["Como me inscrever"] = PASSOS
            campos.update({"Situação das inscrições": "Aberto", "Última verificação": hoje, "Verificar automaticamente": "FALSE",
                           "Nota da verificação": f"{hoje}: lido por taubate_emt.py: {len(ts)} turma(s) com matrícula aberta.",
                           "Evidência": evidencia_nova(r.get("Evidência"), prova), "Origem": r.get("Origem") or ORIGEM})
            comp = [c.strip() for c in (r.get("Campos comprovados") or "").split(",") if c.strip()]
            for c in ("situação", "início", "duração", "idade", "turno"):
                if c not in comp and (c == "situação" or prova):
                    comp.append(c)
            campos["Campos comprovados"] = ", ".join(comp)
            if r.get("Estado") == "Expirado":
                campos["Estado"] = "Publicado"
            mud = {c: v for c, v in campos.items() if str(r.get(c) or "") != str(v)}
            if mud:
                alteracoes.append((r["_linha"], mud))
                if "Estado" in mud:
                    historico.append(registo_historico(r, "Taubaté (código)", "Publicado", mud, "Voltou a ter turma aberta."))
        elif r.get("Estado") in ("Publicado", "Novo") or r.get("Situação das inscrições") != "Encerrado":
            depois = {"Situação das inscrições": "Encerrado", "Última verificação": hoje, "Verificar automaticamente": "FALSE",
                      "Nota da verificação": f"{hoje}: lido por taubate_emt.py: nenhuma turma com «Matrículas abertas» na lista."}
            if r.get("Estado") in ("Publicado", "Novo"):
                depois["Estado"] = "Expirado"
            alteracoes.append((r["_linha"], depois))
            historico.append(registo_historico(r, "Taubaté (código)", "Expirado", depois, depois["Nota da verificação"]))
    for k, ts in abertas.items():
        if k in por_chave or not modelo:
            continue
        nome = ts[0]["nome"]
        campos, prova = campos_do_curso(ts, hoje, texto)
        novo = {**VERIFICACAO_INICIAL, **{c: modelo.get(c, "") for c in (
            "Entidade", "Link", "Local", "Modalidade", "País", "Região", "Cidade", "Perfis", "Condição de acesso",
            "Como me inscrever", "Precisa de internet", "Documentos pedidos", "Página do curso",
            "O que falta confirmar")}}
        gratis = next((p for p in (modelo.get("Evidência") or "").split(" | ") if p.startswith("gratuito:")), "")
        docs = [p for p in (modelo.get("Evidência") or "").split(" | ") if p.startswith("público, documentos:")]
        novo.update(campos)
        novo["Onde se inscrever"] = onde(ts)
        if novo["Onde se inscrever"]:
            novo["Como me inscrever"] = PASSOS
        novo.update({"ID": id_curso(LISTA, nome), "Estado": "Publicado", "Título": nome, "Necessidades": ", ".join(necessidades("", nome)),
                     "Certificado": "desconhecido", "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje,
                     "Origem": ORIGEM, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                     "Destino do link": f"lista | procurar: «{nome}»",
                     "Notas": f"{hoje}: criado por taubate_emt.py a partir da lista de próximas turmas.",
                     "Nota da verificação": f"{hoje}: lido por taubate_emt.py: {len(ts)} turma(s) com matrícula aberta.",
                     "Evidência": evidencia_nova(" | ".join([gratis] + docs), prova),
                     "Campos comprovados": "gratuito, situação, público, documentos" + (", início, duração, idade, turno" if prova else "")})
        if not campos.get("Requisitos"):
            novo["Requisitos"] = ""
        novos.append(novo)
        historico.append(registo_historico(novo, "Taubaté (código)", "Publicado", novo, "Curso novo na lista de próximas turmas."))
    fechados = sum(1 for _, c in alteracoes if c.get("Estado") == "Expirado")
    print(f"Escolas do Trabalho (Taubaté): {len(alteracoes)} cursos atualizados ({fechados} sem turma aberta, a Expirado); "
          f"{len(novos)} cursos novos.")
    for _, c in alteracoes[:5]:
        print("   ·", {k: str(v)[:80] for k, v in c.items() if k in ("Estado", "Início", "Duração", "Turno", "Descrição")})
    for n in novos:
        print("   +", n["Título"], "|", n["Descrição"][:120])
    if ensaio:
        print("ENSAIO: nada gravado.")
        return 0
    base.atualizar("Cursos", alteracoes)
    base.acrescentar("Cursos", novos)
    if HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
