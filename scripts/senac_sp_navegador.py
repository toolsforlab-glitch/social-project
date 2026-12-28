"""Turmas com bolsa integral do Senac São Paulo (Programa Senac de Gratuidade), lidas no Chrome do responsável.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê: a 1/12/2026 o responsável viu que Guarulhos, a segunda maior cidade de SP, não tinha nenhum curso. O Senac SP
estava no site só como um resultado geral (C-bddefc48, «Capital e interior»), que não aparece na busca por cidade.
Agora cada turma com bolsa aberta entra com a sua cidade e unidade, e o resultado geral fica oculto.

Porquê o Chrome: www.sp.senac.br recusa o GitHub (403). O extrator scripts/navegador/senac_sp.js corre no Chrome, numa
página do site, e usa a API pública do próprio site (a mesma da página). O texto vai para estado/navegador/senac_sp.txt
(commit) e este script corre no GitHub (passo «senac_sp_navegador.py» do verificar.yml).

Formato do ficheiro (uma linha por registo, campos separados por «|», linhas separadas por «¶» ou mudança de linha):
- «#LIDO|AAAA-MM-DD»; «#GRATIS|<texto da página Bolsas de estudo>»; «#ORDEM|<texto à volta de «ordem de inscrição»>»;
- «C|articleId|título|carga horária|tipo de curso|caminho da página do curso|«Posso fazer esse curso?»|o que vai aprender|
  resposta a «Terei certificado?»» (este último campo desde 28/12/2026; lido do HTML da página do curso);
- «T|articleId|código da turma|unidade|cidade|bairro|endereço|início|fim|horários|vagas de bolsa|abertura das bolsas|
  hora da abertura|data-limite da matrícula|local externo».
O extrator só manda turmas que ainda não começaram e cujas bolsas abrem até 60 dias depois da leitura.

Regras: uma turma por linha na aba Turmas; Aberta quando as bolsas já abriram (data de abertura ≤ hoje) e a turma não
começou; a leitura tem de ter no máximo MAX_DIAS dias; turmas que saem de uma leitura nova ficam «Encerrada». Cursos de
aprendizagem (Jovem Aprendiz, E13), graduação e pós-graduação ficam fora; um curso cujo texto pede vínculo de trabalho ou
experiência comprovada fica em Novo (uma pessoa decide), nunca é publicado sozinho.
"""
import datetime
import os
import re
import sys

from base import (VERIFICACAO_INICIAL, Base, carregar_config, certificado_da_frase, citacao_valida,
                  registar_pendencia, sim)
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "senac_sp.txt")
MAX_DIAS = 3
SITE = "https://www.sp.senac.br"
ENTIDADE = "Senac São Paulo (Programa Senac de Gratuidade)"
PAGINA_GRATIS = "https://www.sp.senac.br/bolsas-de-estudo"
FRASE_GRATIS = "Sem taxas de matrícula e gratuitos para quem tem renda familiar mensal de até 2 salários mínimos federais"
FRASE_ORDEM = "por ordem de inscrição, sem provas e taxas"
CARTAO_GERAL = "C-bddefc48"
MIN_TURMAS_PARA_OCULTAR_GERAL = 50
_TIPOS_FORA = re.compile(r"aprendiz|gradua", re.I)
# requisito de trabalho (não o público a quem o curso se dirige: «para quem atua ou quer atuar na área» não conta)
_VINCULO = re.compile(r"experi[êe]ncia (comprovada|profissional|m[íi]nima)|registro (na|em) CTPS|carteira de trabalho assinada|"
                      r"v[íi]nculo empregat|deve (estar|ser) (atuando|empregad|trabalhando)|comprovar (atua|experi)", re.I)


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def cidade_bonita(s):
    pequenas = {"de", "da", "do", "das", "dos", "e"}
    s = re.sub(r"\s+", " ", (s or "").strip())
    if s and s != s.lower() and s != s.upper():
        return s
    return " ".join(p if i and p in pequenas else p.capitalize() for i, p in enumerate(s.lower().split(" ")))


def ler():
    if not os.path.exists(FICHEIRO):
        return None
    lido, gratis, ordem, cursos, turmas = "", "", "", {}, []
    for linha in open(FICHEIRO, encoding="utf-8").read().replace("¶", "\n").splitlines():
        p = [x.strip() for x in linha.split("|")]
        if p[0] == "#LIDO" and len(p) > 1:
            lido = p[1]
        elif p[0] == "#GRATIS":
            gratis = "|".join(p[1:])
        elif p[0] == "#ORDEM":
            ordem = "|".join(p[1:])
        elif p[0] == "C" and len(p) >= 8:
            cursos[p[1]] = {"titulo": p[2], "carga": p[3], "tipo": p[4], "caminho": p[5], "posso": p[6], "aprender": p[7],
                            "cert": p[8] if len(p) > 8 else ""}
        elif p[0] == "T" and len(p) >= 15:
            turmas.append(dict(zip(["curso", "codigo", "unidade", "cidade", "bairro", "endereco", "ini", "fim", "horarios",
                                    "vagas", "abertura", "hora_abertura", "limite", "externo"], p[1:15])))
    return lido, gratis, ordem, cursos, turmas


def tem_cert(c):
    """«Terei certificado? Sim. Após a aprovação no curso, você receberá seu certificado…»: a página confirma o
    certificado, sem dizer se tem custo. Vale «sim» («Dá certificado» no site; decisão do responsável de 28/12/2026)."""
    return certificado_da_frase("sim", c.get("cert") or "") == "sim"


def prova_cert(c, pagina, dia):
    return f"certificado: «{c['cert']}» ({pagina}; «Terei certificado?», lido no Chrome a {dia})"


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    lido = ler()
    if lido is None:
        print("Senac SP: ainda não há leitura do Chrome (estado/navegador/senac_sp.txt).")
        return 0
    dia, texto_gratis, texto_ordem, cursos, turmas = lido
    try:
        idade = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(dia)).days
    except ValueError:
        idade = 999
    if idade > MAX_DIAS:
        print(f"Senac SP: a última leitura no Chrome é de {dia or '?'} ({idade} dias). Nada alterado.")
        registar_pendencia(base, f"Senac SP: a leitura no Chrome está atrasada (última: {dia or '?'}).",
                           "Se a tarefa do Chrome correu (computador ligado, Chrome aberto).", PAGINA_GRATIS,
                           origem="senac_sp_navegador.py")
        base.guardar()
        return 0
    gratuito = citacao_valida(FRASE_GRATIS, texto_gratis)
    ordem = citacao_valida(FRASE_ORDEM, texto_ordem)
    print(f"Senac SP: leitura do Chrome de {dia}: {len(cursos)} cursos, {len(turmas)} turmas; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'}; ordem de inscrição {'conferida' if ordem else 'NÃO conferida'}.")
    if len(turmas) < 20:
        print("Senac SP: poucas turmas na leitura; nada alterado.")
        return 0

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and r.get("Entidade") == ENTIDADE
                     and r.get("Origem") == "turmas"]
    cursos_id, ocultos = {}, set()
    for r in linhas_cursos:
        k = (r.get("Página do curso") or r.get("Link") or "").strip()
        if r.get("Estado") == "Oculto":
            ocultos.add(k)
        else:
            cursos_id.setdefault(k, r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(SITE + "/")}
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    novas, alteracoes, cursos_novos, vistos, fora, rever = [], [], [], set(), [], []
    for t in turmas:
        c = cursos.get(t["curso"])
        if not c or not c["caminho"]:
            continue
        if _TIPOS_FORA.search(c["tipo"]):
            fora.append(f"{c['titulo'][:50]} ({c['tipo']})")
            continue
        pagina = SITE + c["caminho"]
        if pagina in ocultos:
            continue
        link = f"{pagina}#turma-{t['codigo']}"
        if link in vistos:
            continue
        vistos.add(link)
        if not t["ini"] or t["ini"] <= hoje:
            situacao = "Encerrada"
        elif t["abertura"] and t["abertura"] <= hoje:
            situacao = "Aberta"
        else:
            situacao = "Por abrir"
        cidade = cidade_bonita(t["cidade"])
        prazo = t["limite"] if t["limite"] and t["limite"] < t["ini"] else (
            (datetime.date.fromisoformat(t["ini"]) - datetime.timedelta(days=1)).isoformat() if t["ini"] else "")
        onde = ", ".join(x for x in [t["endereco"], t["bairro"], cidade] if x)
        externo = f" {t['externo']}" if t["externo"] else ""
        # «Inscrições de dd/mm/aaaa a dd/mm/aaaa» é lido por construir_site.abertura_da_turma (calendário do site)
        abre = (f"Inscrições de {br(t['abertura'])} a {br(prazo)}"
                + (f" (as bolsas abrem às {t['hora_abertura']} do primeiro dia)" if t["hora_abertura"] else "")
                + ", por ordem de inscrição, enquanto houver vagas.")
        campos = {
            "Título na fonte": c["titulo"][:200], "Unidade na fonte": f"Senac {t['unidade']}"[:200], "Unidade": "",
            "Cidade": cidade, "Link de matrícula": pagina, "Início": t["ini"], "Fim": t["fim"],
            "Horário": t["horarios"][:120], "Dias": "", "Carga horária": f"{c['carga']} horas" if c["carga"] else "",
            "Vagas": t["vagas"], "Prazo de inscrição": prazo, "Idade mínima": "", "Escolaridade": "", "Documentos": "",
            "Mais informações": (abre + f" Aulas de {br(t['ini'])} a {br(t['fim'])}, {t['horarios']}. Senac {t['unidade']}"
                                 + (f" ({onde})" if onde else "") + "." + externo)[:900],
            "Local na fonte": f"Senac {t['unidade']}, {cidade}", "Modo de inscrição": "online", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Lido no Chrome a {dia} (API do site www.sp.senac.br, a mesma da página do curso): «{c['titulo']} — "
                          f"Senac {t['unidade']} ({cidade}) — {br(t['ini'])} a {br(t['fim'])} — {t['horarios']} — "
                          f"{t['vagas']} vagas de bolsa — bolsas a partir de {br(t['abertura'])}»; encontrado no navegador "
                          "(Chrome), conferido por código.")[:1500],
            "Auditoria": f"{hoje}: ok (unidade, cidade, datas e vagas de bolsa da página oficial, lida no Chrome a {dia}).",
        }
        ex = existentes.get(link)
        if ex:
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, ex.get("Estado") == "Publicado")
            continue
        if situacao not in ("Aberta", "Por abrir"):
            continue
        curso = cursos_id.get(pagina)
        if not curso:
            vinculo = _VINCULO.search(c["posso"])
            m_idade = re.search(r"maior de (\d{2}) anos", c["posso"])
            requisitos = "\n".join(x for x in [c["posso"], "Renda familiar mensal de até 2 salários mínimos federais."] if x)
            novo = {
                "ID": id_curso(pagina, c["titulo"]), "Estado": "Novo", "Título": c["titulo"][:200], "Entidade": ENTIDADE,
                "Link": pagina, "Local": "BR-SP", "Modalidade": "presencial", "País": "BR", "Região": "São Paulo",
                "Cidade": "", "Descrição": c["aprender"][:900],
                "Origem da descrição": "página oficial (lida no Chrome)" if c["aprender"] else "",
                "Necessidades": necessidades("", c["titulo"]), "Perfis": "todos", "Condição de acesso": "",
                "Requisitos": requisitos[:1200], "Idade mínima": m_idade.group(1) if m_idade else "", "Renda máxima": "Renda familiar mensal de até 2 salários mínimos federais",
                "Certificado": "sim" if tem_cert(c) else "desconhecido", "Inscrições até": "", "Início": "",
                "Duração": f"{c['carga']} horas" if c["carga"] else "", "Link verificado": "SIM", "Primeiro visto": hoje,
                "Última verificação": hoje, "Origem": "turmas",
                "Notas": ("Senac SP, bolsas integrais do Programa Senac de Gratuidade, lidas no Chrome (o site recusa o GitHub). "
                          "Turma a turma desde 1/12/2026 (pedido do responsável: cobrir Guarulhos e o resto do estado)."
                          + (f" Texto do curso pede «{vinculo.group(0)}»: decide uma pessoa." if vinculo else "")),
                "Como me inscrever": ("1. Abra a página do curso e escolha a unidade e a turma.\n"
                                      "2. Clique em «Inscrever para bolsa de estudo» e faça a inscrição no site do Senac.\n"
                                      "3. As bolsas são por ordem de inscrição: inscreva-se cedo."),
                "Nota da verificação": f"{hoje}: curso criado a partir das turmas do Senac SP, lidas no Chrome a {dia}.",
                **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Por confirmar",
                "Verificar automaticamente": "FALSE",
                "Evidência": " | ".join(x for x in [
                    f"gratuito: «{FRASE_GRATIS}» ({PAGINA_GRATIS}; encontrada no navegador (Chrome) a {dia}, conferida por código)"
                    if gratuito else "",
                    f"seleção: «{FRASE_ORDEM}» ({PAGINA_GRATIS}; conferida por código)" if ordem else "",
                    f"renda: «{FRASE_GRATIS}» ({PAGINA_GRATIS})" if gratuito else "",
                    f"idade: «{m_idade.group(0)}» ({pagina}; «Posso fazer esse curso?», lido no Chrome)" if m_idade else "",
                    prova_cert(c, pagina, dia) if tem_cert(c) else ""] if x)[:1500],
                "Campos comprovados": ",".join(x for x in ["gratuito" if gratuito else "", "renda" if gratuito else "",
                                                           "idade" if m_idade else "",
                                                           "certificado" if tem_cert(c) else ""] if x),
                "Página do curso": pagina, "Destino do link": "curso",
                "O que falta confirmar": "A página não diz se o certificado tem custo.",
                "Mudança a rever": "TRUE" if vinculo else "FALSE",
            }
            if vinculo:
                rever.append(c["titulo"][:60])
            cursos_novos.append(novo)
            curso = cursos_id[pagina] = novo["ID"]
        novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Publicado", "Link da turma": link,
                      "Primeiro visto": hoje, **campos})
        estado_final[link] = (curso, situacao, True)
    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": f"Saiu da leitura do Chrome de {dia}."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                # com turma aberta ou por abrir: o site mostra a turma por abrir no calendário e abre-a sozinho no dia
                # da abertura das bolsas (abertura_da_turma / app.js), mesmo antes da leitura seguinte
                and {"Aberta", "Por abrir"} & set(por_curso.get(str(r.get("ID", "")).strip(), [])) and gratuito and ordem
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma com bolsa aberta ou com data de abertura na página oficial (lida no Chrome a {dia}), "
            "gratuidade e ordem de inscrição escritas na página Bolsas de estudo.")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    # cursos já na base: quando a leitura traz a resposta a «Terei certificado?», o curso passa a «sim», com a frase
    # na Evidência (28/12/2026). Nunca mexe num certificado já comprovado («gratuito», «sem certificado») nem num
    # curso revisto por pessoa.
    por_pagina = {SITE + c["caminho"]: c for c in cursos.values() if c.get("caminho")}
    n_cert = 0
    for r in linhas_cursos:
        c = por_pagina.get((r.get("Página do curso") or r.get("Link") or "").strip())
        comprovados = [x.strip() for x in (r.get("Campos comprovados") or "").split(",") if x.strip()]
        if (not c or not tem_cert(c) or "certificado" in comprovados or (r.get("Revisto por pessoa") or "").strip()
                or (r.get("Certificado") or "").strip().lower() in ("gratuito", "sem certificado", "pago")):
            continue
        pagina_c = SITE + c["caminho"]
        alteracoes_cursos.append((r["_linha"], {
            "Certificado": "sim",
            "Evidência": " | ".join(x for x in [(r.get("Evidência") or "").strip(), prova_cert(c, pagina_c, dia)] if x)[:3000],
            "Campos comprovados": ",".join(comprovados + ["certificado"])}))
        n_cert += 1
    if n_cert:
        print(f"Senac SP: {n_cert} cursos passam a «Dá certificado» (resposta a «Terei certificado?» na página do curso).")
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        n_abertas = por_curso.get(r["ID"].strip(), []).count("Aberta")
        campos = {}
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        n_por_abrir = por_curso.get(r["ID"].strip(), []).count("Por abrir")
        nova = "Aberto" if n_abertas else ("Por confirmar" if n_por_abrir else "Encerrado")
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        if n_abertas:
            campos["Última verificação"] = hoje
        if campos:
            alteracoes_cursos.append((r["_linha"], campos))
    abertas = sum(1 for _, s, v in estado_final.values() if v and s == "Aberta")
    if abertas >= MIN_TURMAS_PARA_OCULTAR_GERAL:
        for r in base.tabela("Cursos"):
            if (r.get("ID") or "").strip() == CARTAO_GERAL and r.get("Estado") != "Oculto":
                alteracoes_cursos.append((r["_linha"], {
                    "Estado": "Oculto",
                    "Notas": ((r.get("Notas") or "") + f"\n{hoje}: oculto: as turmas do Senac SP passaram a entrar uma a uma, "
                              "com cidade e unidade (senac_sp_navegador.py; pedido do responsável de 1/12/2026).").strip()}))
                print(f"Senac SP: resultado geral {CARTAO_GERAL} oculto ({abertas} turmas abertas publicadas uma a uma).")
    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    base.guardar()
    cidades = sorted({t["Cidade"] for t in novas} | {c.get("Cidade", "") for _, c in alteracoes if c.get("Situação") == "Aberta"})
    print(f"Senac SP: {len(novas)} turmas novas, {len(alteracoes)} atualizadas, {abertas} abertas; {len(cursos_novos)} cursos "
          f"novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); {len(cidades)} cidades; fora: "
          f"{len(fora)} ({'; '.join(sorted(set(fora))[:6])}); para uma pessoa decidir: {len(rever)} "
          f"({'; '.join(rever[:6])}).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Senac SP: erro ({type(e).__name__}: {e}).")
        raise
