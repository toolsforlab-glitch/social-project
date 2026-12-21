"""Cursos presenciais gratuitos do Senar Santa Catarina (Formação Profissional Rural e Promoção Social), lidos da agenda
oficial de treinamentos, sem Claude (29/11/2026). Entram pela regra I10 (cursos para quem trabalha no campo).

Fonte: https://sistemafaesc.com.br/senar/agenda-de-treinamentos/ (abre a partir do GitHub). A página mostra um mapa; cada
região é um POST a /senar/agenda-de-treinamentos/dados-regiao com o campo «regiao» (extremoOeste, oeste, norte, meioOeste,
planaltoSerrano, valeDoItajai, sul). A resposta é uma tabela com Nº, Evento, Início, Fim, Município, Comunidade e
Sindicato, e campos escondidos com o endereço e os telefones de cada sindicato rural (onde se faz a inscrição).

O catálogo (https://sistemafaesc.com.br/senar/treinamentos-e-eventos/) dá, por treinamento, a carga horária, «O que você
vai aprender» e as restrições escritas no próprio treinamento:
- «Exclusivo para grupo(s) de produtores assistidos/atendidos pela ATeG» → fora (turma fechada, E4);
- «Exclusivo para escolas públicas do meio rural» → fora (turmas de escolas, não abertas ao público);
- «Exclusivo para Mulheres» → entra (I4), com «Mulheres» em «Condição de acesso».

Gratuidade: o site do Senar SC não tem frase própria; vale a da CNA, a entidade nacional do Senar, na página da formação
profissional: «Todas as ofertas são gratuitas» (decisão do responsável, 29/11/2026: «é a palavra da instituição»),
conferida por código a cada leitura.

Inscrição: no sindicato rural da turma; a agenda não diz até quando nem se ainda há vagas, por isso a turma fica aberta
até à véspera do início (como nas listas «enquanto houver vagas», I3) e isso vai para «O que falta confirmar».
"""
import html as _html
import re
import sys
import unicodedata
import uuid
import urllib.request

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html, fechar_pendencia
from comum import baixar
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://sistemafaesc.com.br"
AGENDA = SITE + "/senar/agenda-de-treinamentos/"
DADOS = AGENDA + "dados-regiao"
CATALOGO = SITE + "/senar/treinamentos-e-eventos/"
CNA = "https://cnabrasil.org.br/senar/atuacao/formacao-profissional"
FRASE_GRATIS = "Todas as ofertas são gratuitas"
REGIOES = ["extremoOeste", "oeste", "norte", "meioOeste", "planaltoSerrano", "valeDoItajai", "sul"]
ENTIDADE = "Senar Santa Catarina (Sistema Faesc/Senar, com os sindicatos rurais)"
_EXCLUSIVO_TITULO = re.compile(r"Plantando para o Futuro|Sorrindo no Campo|\bATeG\b", re.I)
DIAS_ANTES = 60  # turmas que começam mais de 60 dias depois de hoje ainda não entram (como o «Por abrir», I3)


def limpo(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def normal(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in n if not unicodedata.combining(c))).strip()


def iso(dmy):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", dmy or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def regiao(slug):
    b = uuid.uuid4().hex
    corpo = f"--{b}\r\nContent-Disposition: form-data; name=\"regiao\"\r\n\r\n{slug}\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(DADOS, data=corpo, headers={"User-Agent": "Mozilla/5.0",
                                                             "Content-Type": f"multipart/form-data; boundary={b}"})
    return urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "replace")


def ler_regiao(h, slug):
    sindicatos = {}
    for m in re.finditer(r'<input[^>]+id="(sindicato-\d+)"([^>]*)>', h, re.S):
        attrs = dict((k, _html.unescape(v).strip()) for k, v in re.findall(r'data-([\w-]+)\s*=\s*"([^"]*)"', m.group(2)))
        tels = [attrs[k] for k in sorted(attrs) if k.startswith("telefone") and attrs[k].strip("( )")]
        sindicatos[m.group(1)] = {"nome": attrs.get("sindicato", ""), "endereco": attrs.get("endereco", ""),
                                  "cep": attrs.get("cep", ""), "telefones": tels}
    eventos = []
    for bloco in re.split(r'<div class="row bg-(?:white|green-100)\s+text-black', h)[1:]:
        cols = [limpo(p) for p in re.findall(r"<p>(.*?)</p>", bloco, re.S)][:7]
        if len(cols) < 7 or not re.fullmatch(r"\d{5,}", cols[0]):
            continue
        sid = re.search(r'data-sindicato="(sindicato-\d+)"', bloco)
        eventos.append({"numero": cols[0], "evento": cols[1], "ini": iso(cols[2]), "fim": iso(cols[3]),
                        "municipio": cols[4], "comunidade": cols[5], "sindicato": cols[6], "regiao": slug,
                        "contato": sindicatos.get(sid.group(1)) if sid else None})
    return eventos


def ler_catalogo():
    h = baixar(CATALOGO, timeout=90).decode("utf-8", "replace")
    cat = {}
    for bloco in re.split(r'<div class="question question--workload', h)[1:]:
        tit = re.search(r'<p class="ellipsis">(.*?)</p>', bloco, re.S)
        if not tit:
            continue
        t = limpo(bloco)
        horas = re.search(r"Carga hor[áa]ria\s*(\d+)\s*horas", t)
        aprende = re.search(r"O que voc[êe] vai aprender:\s*(.{10,500})", t)
        excl = re.search(r"Exclusivo para (.{3,120})", t)
        # 21/12/2026: às vezes o «O que você vai aprender» traz só o aviso de público ou de lugar («Exclusivo para Mulheres»,
        # «*** Centro de Treinamento…», «Crianças, adolescentes e jovens acolhidos.»): isso não é o conteúdo, fica de fora
        txt = re.sub(r"^\**\s*Exclusivo para .{3,120}?(\*{3}|$)\s*", "", aprende.group(1).strip()).strip() if aprende else ""
        if re.match(r"(\*|Exclusivo para|Centro de Treinamento|Crian[çc]as, adolescentes)", txt) or len(txt) < 20:
            txt = ""
        cat[normal(limpo(tit.group(1)))] = {"titulo": limpo(tit.group(1)), "horas": horas.group(1) if horas else "",
                                            "aprende": txt,
                                            "exclusivo": excl.group(1).split("***")[0].strip() if excl else ""}
    return cat


def restricao(excl):
    """(fora?, condição de acesso) a partir de «Exclusivo para …» do catálogo."""
    if not excl:
        return False, ""
    if re.search(r"ATeG|escolas?", excl, re.I):
        return True, ""
    if re.search(r"mulheres", excl, re.I):
        return False, "Mulheres"
    return True, ""  # outra restrição a um grupo fechado: fora até uma pessoa decidir


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        cna = texto_de_html(baixar(CNA, timeout=60))
        gratuito = citacao_valida(FRASE_GRATIS, cna)
        catalogo = ler_catalogo()
        eventos = []
        for slug in REGIOES:
            eventos += ler_regiao(regiao(slug), slug)
        # os dados de cada sindicato só vêm uma vez por região: completa os outros eventos do mesmo sindicato
        contatos = {normal(e["sindicato"]): e["contato"] for e in eventos if e["contato"]}
        for e in eventos:
            e["contato"] = e["contato"] or contatos.get(normal(e["sindicato"]))
        if not eventos:
            raise ValueError("a agenda veio vazia")
    except Exception as e:  # noqa: BLE001
        print(f"Senar SC: a agenda não foi lida ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Senar SC: a agenda de treinamentos não foi lida ({type(e).__name__}).",
                           "Se a página abre e se o mapa das regiões ainda funciona.", AGENDA, origem="senar_sc.py")
        return 0
    # 15/12/2026: a agenda veio vazia uma manhã e voltou à tarde; a pendência de falha fecha-se sozinha quando lê
    fechar_pendencia(base, AGENDA, f"a agenda voltou a ser lida ({len(eventos)} eventos).")
    print(f"Senar SC: {len(eventos)} eventos na agenda ({len(REGIOES)} regiões); {len(catalogo)} treinamentos no catálogo; "
          f"gratuidade (CNA) {'conferida' if gratuito else 'NÃO conferida'}.")
    if not gratuito:
        registar_pendencia(base, "Senar SC: a frase «Todas as ofertas são gratuitas» saiu da página da CNA; as turmas novas não são publicadas.",
                           "Se os cursos do Senar continuam gratuitos.", CNA, origem="senar_sc.py")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(AGENDA)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(AGENDA)}
    novas, alteracoes, historico, cursos_novos, vistos, fora = [], [], [], [], set(), []
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    limite = (__import__("datetime").date.fromisoformat(hoje) + __import__("datetime").timedelta(days=DIAS_ANTES)).isoformat()
    for e in eventos:
        k = chave(e["evento"])
        if not e["evento"] or k in ocultos:
            continue
        info = catalogo.get(normal(e["evento"]), {})
        sai, acesso = restricao(info.get("exclusivo", ""))
        if not info and _EXCLUSIVO_TITULO.search(e["evento"]):
            # o título não bate certo com o catálogo, mas é de um programa exclusivo (escolas, grupos da ATeG)
            sai, info = True, {"exclusivo": "programa exclusivo (" + _EXCLUSIVO_TITULO.search(e["evento"]).group(0) + ")"}
        if sai:
            fora.append(f"{e['evento'][:50]} (exclusivo para {info['exclusivo'][:60]})")
            continue
        link = f"{AGENDA}#evento-{e['numero']}"
        if link in vistos:
            continue
        vistos.add(link)
        problemas = []
        if not e["ini"]:
            problemas.append("sem data de início")
        if e["ini"] and e["fim"] and e["fim"] < e["ini"]:
            problemas.append("o fim é antes do início")
        if not e["municipio"]:
            problemas.append("sem município")
        if not e["ini"] or e["ini"] <= hoje:
            situacao = "Encerrada"  # já começou
        elif e["ini"] > limite:
            situacao = "Por abrir"
        else:
            situacao = "Aberta"
        ct = e["contato"] or {}
        contato = ", ".join(x for x in [ct.get("endereco", "").title(), (f"CEP {ct['cep']}" if ct.get("cep") else ""),
                                         " / ".join(ct.get("telefones", []))] if x)
        campos = {
            "Título na fonte": e["evento"], "Unidade na fonte": e["sindicato"][:200], "Unidade": "", "Cidade": e["municipio"],
            "Link de matrícula": AGENDA, "Início": e["ini"], "Fim": e["fim"], "Horário": "", "Dias": "",
            "Carga horária": f"{info['horas']} horas" if info.get("horas") else "", "Vagas": "", "Prazo de inscrição": "",
            "Idade mínima": "", "Escolaridade": "", "Documentos": "",
            "Mais informações": (f"De {br(e['ini'])} a {br(e['fim'])}, em {e['municipio']} ({e['comunidade']}). Inscrição no "
                                 f"{e['sindicato']}" + (f": {contato}" if contato else "") + "."),
            "Local na fonte": f"{e['comunidade']}, {e['municipio']}"[:200], "Modo de inscrição": "presencial", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"agenda de treinamentos do Senar SC ({AGENDA}, região {e['regiao']}): «{e['numero']} {e['evento']} "
                          f"{br(e['ini'])} {br(e['fim'])} {e['municipio']} {e['comunidade']} {e['sindicato']}»")[:1500],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (evento, datas, município e sindicato da agenda oficial do Senar SC).",
        }
        ex = existentes.get(link)
        if ex:
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
        elif situacao == "Aberta":
            curso = cursos.get(k)
            if not curso:
                ev = [f"gratuito: «{FRASE_GRATIS}» ({CNA}; página da formação profissional do Senar na CNA, entidade nacional; "
                      f"conferida por código)" if gratuito else "",
                      f"público: «Exclusivo para {info['exclusivo']}» ({CATALOGO})" if acesso else ""]
                novo = {
                    "ID": id_curso(AGENDA, e["evento"]), "Estado": "Novo", "Título": e["evento"][:200], "Entidade": ENTIDADE,
                    "Link": AGENDA, "Local": "BR-SC", "Modalidade": "presencial", "País": "BR", "Região": "Santa Catarina",
                    "Cidade": "", "Descrição": (f"O que se aprende: {info['aprende']}" if info.get("aprende") else ""),
                    "Origem da descrição": "Texto da página" if info.get("aprende") else "",
                    "Necessidades": necessidades("", e["evento"]), "Perfis": "todos", "Condição de acesso": acesso,
                    "Requisitos": "", "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": f"{info['horas']} horas" if info.get("horas") else "", "Link verificado": "SIM",
                    "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                    "Notas": "Agenda de treinamentos do Senar SC (Formação Profissional Rural e Promoção Social, com os sindicatos "
                             "rurais). Regra I10 (cursos para quem trabalha no campo, decisão do responsável de 28/11/2026).",
                    "Como me inscrever": ("1. Veja na lista de turmas a cidade e as datas que lhe servem.\n"
                                          "2. Procure o sindicato rural indicado na turma (endereço e telefone na turma) e faça a inscrição lá.\n"
                                          "3. Pergunte se ainda há vagas e que documentos levar: a agenda não diz."),
                    "Nota da verificação": f"{hoje}: curso criado a partir da agenda oficial de treinamentos do Senar SC.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in ev if x)[:1500],
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "público" if acesso else ""] if x),
                    "Página do curso": AGENDA, "Destino do link": f"lista | procurar: «{e['evento'][:80]}»",
                    "O que falta confirmar": ("A agenda não diz até quando há inscrições nem se ainda há vagas; confirme no "
                                              "sindicato rural da turma. Não diz a idade mínima, a escolaridade nem se o "
                                              "certificado tem custo."),
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu da agenda de treinamentos do Senar SC."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma aberta na agenda oficial do Senar SC e gratuidade escrita pela CNA "
            f"(«{FRASE_GRATIS}»).")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        n_abertas = por_curso.get(r["ID"].strip(), []).count("Aberta")
        campos = {}
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        nova = "Aberto" if n_abertas else "Encerrado"
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        if n_abertas:
            campos["Última verificação"] = hoje
        if campos:
            alteracoes_cursos.append((r["_linha"], campos))
    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    if historico and HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    print(f"Senar SC: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); fora por serem exclusivos: {len(fora)} "
          f"({'; '.join(sorted(set(fora))[:8])}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
