"""Cursos presenciais gratuitos do SENAR Paraná, lidos do catálogo oficial com as próximas turmas, sem Claude (29/11/2026).
Entram pela regra I10 (cursos para quem trabalha no campo).

Fonte (abre a partir do GitHub):
- https://www.sistemafaep.org.br/cursos-busca/ — lista dos cerca de 260 cursos (ligações cursos-detalhes/?ETNumero=N) e a
  frase «São mais de 250 cursos, na modalidade presencial, todos de forma gratuita e certificada.» (conferida por código);
- cursos-detalhes/?ETNumero=N — «O que você irá aprender», «Público-alvo», «Carga Horária», «Vagas», «Pré-requisitos»,
  «Materiais necessários» e o bloco «Próximos locais e turmas»: município, datas («30/11/2026 a 01/12/2026») e os
  telefones e o e-mail do sindicato rural onde se faz a inscrição.

Regras:
- uma turma por linha do bloco «Próximos locais e turmas»; aberta até à véspera do início (inscrição no sindicato; a
  página não diz até quando nem se ainda há vagas: vai para «O que falta confirmar»);
- público copiado para «Condição de acesso» (produtores e trabalhadores rurais e as suas famílias, I10);
- fora: cursos da ATeG (grupos fechados de produtores assistidos, E4) e do Agrinho (escolas);
- «Materiais necessários» (o aluno leva ou compra): o curso entra, com aviso (I4);
- certificado «desconhecido» (a frase diz «certificada», mas não diz se o certificado tem custo).
"""
import datetime
import html as _html
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://www.sistemafaep.org.br"
BUSCA = SITE + "/cursos-busca/"
DETALHE = SITE + "/cursos-busca/cursos-detalhes/?ETNumero={}"
FRASE_GRATIS = "São mais de 250 cursos, na modalidade presencial, todos de forma gratuita e certificada."
ENTIDADE = "SENAR Paraná (Sistema FAEP, com os sindicatos rurais)"
DIAS_ANTES = 60
_FORA = re.compile(r"\bATeG\b|Agrinho|exclusivo para", re.I)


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


def lista_cursos(pagina):
    cursos = {}
    for et, corpo in re.findall(r'href="[^"]*cursos-detalhes/\?ETNumero=(\d+)"[^>]*>(.*?)</a>', pagina, re.S):
        nome = limpo(corpo)
        if nome and et not in cursos:
            cursos[et] = re.sub(r"\s*-\s*\d+\s*h\b.*$", "", nome).strip()
    return cursos


def secao(t, inicio, fins):
    m = re.search(re.escape(inicio) + r"\s*(.*?)\s*(?:" + "|".join(re.escape(f) for f in fins) + r")", t, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def ler_curso(et, nome):
    h = baixar(DETALHE.format(et), timeout=90).decode("utf-8", "replace")
    t = texto_de_html(h.encode())
    titulos = ["Público-alvo", "Conteúdo Programático", "Nível:", "Carga Horária:", "Vagas:", "Pré-requisitos",
               "Observações", "Materiais necessários", "Próximos locais e turmas"]
    info = {
        "et": et, "nome": nome, "url": DETALHE.format(et),
        "aprende": secao(t, "O que você irá aprender", titulos)[:600],
        # cada item da lista vem numa linha; no texto corrido, uma maiúscula depois de minúscula começa um item novo
        "publico": re.sub(r"(?<=[a-zà-ÿ)])\s+(?=[A-ZÀ-Ý])", ", ", secao(t, "Público-alvo", titulos[1:])),
        "horas": (re.search(r"Carga Horária:\s*(\d+)", t) or [None, ""])[1],
        "vagas": secao(t, "Vagas:", titulos[5:] + ["\n"]).rstrip("."),
        "requisitos": re.sub(r"(?<=[a-zà-ÿ)])\s+(?=[A-ZÀ-Ý])", "; ",
                             secao(t, "Pré-requisitos", ["Observações", "Materiais necessários", "Próximos locais e turmas"])),
        "materiais": secao(t, "Materiais necessários", ["Próximos locais e turmas"]),
        "turmas": [],
    }
    i = h.find("Próximos locais e turmas")
    if i >= 0:
        for bloco in re.split(r'<div class="row">', h[i:])[1:]:
            cidade = re.search(r'icone-pin[^>]*></i>\s*([^<]+)</b>', bloco)
            datas = re.search(r"(\d{2}/\d{2}/\d{4})\s*a\s*(\d{2}/\d{2}/\d{4})", bloco)
            if not (cidade and datas):
                continue
            tels = [limpo(x) for x in re.findall(r'href="tel:[^"]*">([^<]+)</a>', bloco)]
            mail = re.search(r'href="mailto:([^"]+)"', bloco)
            info["turmas"].append({"cidade": limpo(cidade.group(1)), "ini": iso(datas.group(1)), "fim": iso(datas.group(2)),
                                   "telefones": tels, "email": mail.group(1).strip() if mail else ""})
    return info


def seguro(et, nome):
    try:
        return ler_curso(et, nome)
    except Exception as e:  # noqa: BLE001
        print(f"  ! {et}: {type(e).__name__}: {e}")
        return None


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        pag = baixar(BUSCA, timeout=120).decode("utf-8", "replace")
        gratuito = citacao_valida(FRASE_GRATIS, texto_de_html(pag.encode()))
        nomes = lista_cursos(pag)
        if len(nomes) < 50:
            raise ValueError(f"só {len(nomes)} cursos na lista")
    except Exception as e:  # noqa: BLE001
        print(f"SENAR PR: a lista de cursos não foi lida ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"SENAR PR: a lista de cursos não foi lida ({type(e).__name__}).",
                           "Se a página de cursos do Sistema FAEP abre.", BUSCA, origem="senar_pr.py")
        return 0
    with ThreadPoolExecutor(6) as ex:
        lidos = [c for c in ex.map(lambda kv: seguro(*kv), nomes.items()) if c]
    print(f"SENAR PR: {len(nomes)} cursos na lista, {len(lidos)} páginas lidas, "
          f"{sum(len(c['turmas']) for c in lidos)} turmas; gratuidade {'conferida' if gratuito else 'NÃO conferida'}.")
    if not gratuito:
        registar_pendencia(base, "SENAR PR: a frase de gratuidade saiu da página de cursos; as turmas novas não são publicadas.",
                           "Se os cursos do SENAR PR continuam gratuitos.", BUSCA, origem="senar_pr.py")
    if len(lidos) < len(nomes) * 2 / 3:
        print("SENAR PR: muitas páginas falharam; nada muda hoje.")
        return 0
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(DETALHE.split("?")[0])]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(r.get("Link", "").strip())
        else:
            cursos.setdefault(r.get("Link", "").strip(), r["ID"].strip())
    pref = DETALHE.split("?")[0]
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(pref)}
    novas, alteracoes, historico, cursos_novos, vistos, fora = [], [], [], [], set(), []
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    limite = (datetime.date.fromisoformat(hoje) + datetime.timedelta(days=DIAS_ANTES)).isoformat()
    for c in lidos:
        if c["url"] in ocultos or not c["turmas"]:
            continue
        motivo = _FORA.search(c["nome"] + " " + c["publico"] + " " + c["requisitos"])
        if motivo:
            fora.append(f"{c['nome'][:50]} ({motivo.group(0)})")
            continue
        for t in c["turmas"]:
            link = f"{c['url']}#turma-{normal(t['cidade']).replace(' ', '-')}-{t['ini']}"
            if link in vistos:
                continue
            vistos.add(link)
            problemas = []
            if t["fim"] and t["ini"] and t["fim"] < t["ini"]:
                problemas.append("o fim é antes do início")
            if not t["ini"] or t["ini"] <= hoje:
                situacao = "Encerrada"
            elif t["ini"] > limite:
                situacao = "Por abrir"
            else:
                situacao = "Aberta"
            contato = " / ".join(t["telefones"]) + (f" · {t['email']}" if t["email"] else "")
            campos = {
                "Título na fonte": c["nome"], "Unidade na fonte": "sindicato rural", "Unidade": "", "Cidade": t["cidade"],
                "Link de matrícula": c["url"], "Início": t["ini"], "Fim": t["fim"], "Horário": "", "Dias": "",
                "Carga horária": f"{c['horas']} horas" if c["horas"] else "", "Vagas": c["vagas"][:40], "Prazo de inscrição": "",
                "Idade mínima": (re.search(r"(?:Maior de|mínima de|a partir de)\s*(\d{2})", c["requisitos"]) or [None, ""])[1],
                "Escolaridade": (re.search(r"Escolaridade:\s*([^;]+)", c["requisitos"]) or [None, ""])[1].strip()[:200],
                "Documentos": "",
                "Mais informações": (f"De {br(t['ini'])} a {br(t['fim'])}, em {t['cidade']}. Inscrição no sindicato rural"
                                     + (f": {contato}" if contato else "") + "."),
                "Local na fonte": t["cidade"], "Modo de inscrição": "presencial", "Situação": situacao,
                "Última verificação": hoje, "Falhas seguidas": 0,
                "Evidência": (f"página do curso no Sistema FAEP ({c['url']}): «Próximos locais e turmas {t['cidade']} "
                              f"{br(t['ini'])} a {br(t['fim'])} {contato}»")[:1500],
                "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
                f"{hoje}: ok (município, datas e contacto do sindicato na página oficial do SENAR PR).",
            }
            ex = existentes.get(link)
            if ex:
                if problemas and ex.get("Estado") == "Publicado":
                    campos["Estado"] = "Rever"
                    historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
                alteracoes.append((ex["_linha"], campos))
                estado_final[link] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
            elif situacao == "Aberta":
                curso = cursos.get(c["url"])
                if not curso:
                    ev = [f"gratuito: «{FRASE_GRATIS}» ({BUSCA}; conferida por código)" if gratuito else "",
                          f"público: «Público-alvo {c['publico'][:200]}» ({c['url']})" if c["publico"] else "",
                          f"requisitos: «Pré-requisitos {c['requisitos'][:250]}» ({c['url']})" if c["requisitos"] else "",
                          f"material: «Materiais necessários {c['materiais'][:200]}» ({c['url']})" if c["materiais"] else ""]
                    falta = ["A página não diz até quando há inscrições nem se ainda há vagas; confirme no sindicato rural da turma."]
                    if c["materiais"]:
                        falta.append(f"O aluno leva material: «{c['materiais'][:200]}».")
                    novo = {
                        "ID": id_curso(c["url"], c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                        "Link": c["url"], "Local": "BR-PR", "Modalidade": "presencial", "País": "BR", "Região": "Paraná",
                        "Cidade": "", "Descrição": c["aprende"], "Origem da descrição": "Texto da página" if c["aprende"] else "",
                        "Necessidades": necessidades("", c["nome"]), "Perfis": "todos",
                        "Condição de acesso": c["publico"][:300],
                        "Requisitos": c["requisitos"][:400], "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                        "Duração": f"{c['horas']} horas" if c["horas"] else "", "Link verificado": "SIM",
                        "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                        "Notas": "Catálogo do SENAR PR com as próximas turmas (Sistema FAEP). Regra I10 (cursos para quem trabalha "
                                 "no campo, decisão do responsável de 28/11/2026).",
                        "Como me inscrever": ("1. Veja na lista de turmas a cidade e as datas que lhe servem.\n"
                                              "2. Ligue ou escreva ao sindicato rural indicado na turma e faça a inscrição.\n"
                                              "3. Pergunte se ainda há vagas e o que levar."),
                        "Nota da verificação": f"{hoje}: curso criado a partir do catálogo oficial do SENAR PR.",
                        **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                        "Evidência": " | ".join(x for x in ev if x)[:1500],
                        "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "público" if c["publico"] else "",
                                                                    "requisitos" if c["requisitos"] else ""] if x),
                        "Página do curso": c["url"], "Destino do link": "curso",
                        "O que falta confirmar": " ".join(falta),
                    }
                    cursos_novos.append(novo)
                    curso = cursos[c["url"]] = novo["ID"]
                novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                              "Link da turma": link, "Primeiro visto": hoje, **campos})
                estado_final[link] = (curso, situacao, not problemas)
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu das próximas turmas do SENAR PR."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma aberta no catálogo oficial do SENAR PR e gratuidade escrita na página de cursos."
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
    print(f"SENAR PR: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); fora: {len(fora)} "
          f"({'; '.join(sorted(set(fora))[:8])}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
