"""Turmas com vagas do Programa Senac de Gratuidade (PSG) do Senac Paraná, lidas no Chrome do responsável.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê (2/12/2026): o responsável pediu para cobrir o Sul. O Senac PR tem cerca de 300 turmas com vagas PSG em 38
unidades do estado, mas o site recusa o GitHub (403). O extrator scripts/navegador/senac_pr.js corre no Chrome, numa
página de www.pr.senac.br (busca com a caixa «Cursos Gratuitos - PSG» e página de cada turma); o texto vai para
estado/navegador/senac_pr.txt (commit) e este script corre no GitHub (passo «senac_pr_navegador.py» do verificar.yml).

Regras:
- só turmas com a secção «Programa Senac de Gratuidade» e vagas (ou «Curso PSG»), e a frase da gratuidade das páginas
  das turmas («poderá se candidatar à uma vaga gratuita») conferida por código;
- situação pelo «período para candidatar-se» da turma: antes do início, «Por abrir» (com «Inscrições de … a …» em
  Mais informações, para o calendário); dentro do período, «Aberta»; depois, «Encerrada»; turmas que saem de uma
  leitura nova ficam «Encerrada»; a leitura tem de ter no máximo MAX_DIAS dias;
- requisitos copiados da turma (idade, escolaridade), sem reescrever (regra do responsável de 25/11);
- cursos de aprendizagem ficam fora (E13); a página não diz como os inscritos são escolhidos («Acompanhe a página do
  edital de resultados»): fica escrito em «O que falta confirmar».
"""
import datetime
import os
import re
import sys

from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "senac_pr.txt")
MAX_DIAS = 3
SITE = "https://www.pr.senac.br"
ENTIDADE = "Senac Paraná (Programa Senac de Gratuidade)"
FRASE_GRATIS = "poderá se candidatar à uma vaga gratuita"
# cursos técnicos (12/12/2026): Edital de Processo Seletivo nº 003/2026 do PSG, lido no navegador nesse dia
EDITAL_TEC = "https://www.pr.senac.br/cursos/contratos/2027_01/Edital_misto_2027-1.pdf"
EDITAL_TEC_ORDEM = ("As matrículas dos candidatos selecionados para as vagas de gratuidade serão realizadas conforme a "
                    "ordem de inscrição")
EDITAL_TEC_FALTA = ("Curso técnico do PSG (Edital 003/2026 do Senac PR): as vagas gratuitas vão por ordem de inscrição, de "
                    "13/10/2026 a 26/02/2027; de 27/02 a 12/03/2027 a inscrição serve só para a lista de espera. Renda familiar "
                    "de até 2 salários mínimos por pessoa. A página não diz se o diploma tem custo.")
PAGINA_PSG = SITE + "/psg/"
_TITULOS_FORA = re.compile(r"aprendiz", re.I)


def iso(d):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", d or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def titulo_bonito(t):
    pequenas = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "para", "com", "à", "ao"}
    t = re.sub(r"\s+", " ", (t or "").strip())
    if t != t.upper():
        return t
    return " ".join(p if i and p in pequenas else (p.upper() if p in {"ti", "psg"} else p.capitalize())
                    for i, p in enumerate(t.lower().split(" ")))


DIAG = {"busca": None, "falhas": 0}  # diagnóstico da leitura (2/12/2026): turmas na busca e páginas que não abriram


def ler():
    if not os.path.exists(FICHEIRO):
        return None
    lido, gratis, turmas = "", "", []
    fechadas, extras = set(), {}
    campos = ["uep", "tc", "titulo", "unidade", "cidade", "ini", "fim", "horario", "dias", "carga", "vagas", "de", "ate",
              "curso_psg", "presencial", "indisp", "req"]
    for linha in open(FICHEIRO, encoding="utf-8").read().replace("¶", "\n").splitlines():
        p = [x.strip() for x in linha.split("|")]
        if p[0] == "#LIDO" and len(p) > 1:
            lido = p[1]
            m = re.search(r"busca=(\d+)", linha)
            DIAG["busca"] = int(m.group(1)) if m else None
        elif p[0] == "#FALHA":
            DIAG["falhas"] += 1
        elif p[0] == "#GRATIS":
            gratis = "|".join(p[1:])
        elif p[0] == "X" and len(p) >= 5:
            extras[(p[1], p[2])] = {"tecnico": p[3] == "1", "espera": p[4] == "1"}
        elif p[0] == "P" and len(p) >= 4 and p[3] == "1":  # só as que pedem a palavra-chave de ativação
            fechadas.add((p[1], p[2]))
        elif p[0] == "T" and len(p) >= 18:
            t = dict(zip(campos, p[1:18]))
            # requisitos: só idade e escolaridade (a lista da página continua com a grade do curso e o local)
            t["req"] = " ; ".join(x.strip() for x in t["req"].split(";")
                                  if re.search(r"^\s*\d{2}\s*anos\s*$|ano do Ensino|Ensino (Fundamental|Médio|Superior)|alfabetizad", x, re.I))
            turmas.append(t)
    for t in turmas:
        t["fechada"] = (t["uep"], t["tc"]) in fechadas
        t.update(extras.get((t["uep"], t["tc"]), {"tecnico": False, "espera": False}))
    return lido, gratis, turmas


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    lido = ler()
    if lido is None:
        print("Senac PR: ainda não há leitura do Chrome (estado/navegador/senac_pr.txt).")
        return 0
    dia, texto_gratis, turmas = lido
    try:
        idade = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(dia)).days
    except ValueError:
        idade = 999
    if idade > MAX_DIAS:
        print(f"Senac PR: a última leitura no Chrome é de {dia or '?'} ({idade} dias). Nada alterado.")
        registar_pendencia(base, f"Senac PR: a leitura no Chrome está atrasada (última: {dia or '?'}).",
                           "Se a tarefa do Chrome correu (computador ligado, Chrome aberto).", SITE + "/busca/?p=psg",
                           origem="senac_pr_navegador.py")
        base.guardar()
        return 0
    gratuito = citacao_valida(FRASE_GRATIS, texto_gratis)
    sem_datas = sum(1 for t in turmas if not t.get("ini"))
    print(f"Senac PR: leitura do Chrome de {dia}: {len(turmas)} turmas"
          + (f" de {DIAG['busca']} na busca ({DIAG['falhas']} páginas não abriram)" if DIAG["busca"] else "")
          + f"; {sem_datas} sem datas de aula; gratuidade {'conferida' if gratuito else 'NÃO conferida'}.")
    if len(turmas) < 20:
        print("Senac PR: poucas turmas na leitura; nada alterado.")
        return 0

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and r.get("Entidade") == ENTIDADE and r.get("Origem") == "turmas"]
    cursos_id, ocultos = {}, set()
    for r in linhas_cursos:
        k = chave(r.get("Título", ""))
        if r.get("Estado") == "Oculto":
            ocultos.add(k)
        else:
            cursos_id.setdefault(k, r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(SITE + "/cursos/?uep=")}
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    novas, alteracoes, cursos_novos, vistos, fora = [], [], [], set(), []
    for t in turmas:
        vagas = int(t["vagas"]) if t["vagas"].isdigit() else 0
        if not (vagas or t["curso_psg"] == "1" or t.get("espera")):
            continue
        if t.get("fechada"):
            # «Turma Parceria» com palavra-chave: só para o público do parceiro (12/12/2026); se estava no site, sai
            # (fica «Encerrada» mais abaixo, como as turmas que deixam de aparecer na leitura)
            DIAG["parceria"] = DIAG.get("parceria", 0) + 1
            continue
        titulo = titulo_bonito(t["titulo"])
        if _TITULOS_FORA.search(titulo):
            fora.append(titulo[:50])
            continue
        k = chave(titulo)
        if k in ocultos:
            continue
        link = f"{SITE}/cursos/?uep={t['uep']}&tc={t['tc']}"
        if link in vistos:
            continue
        vistos.add(link)
        ini, fim, de, ate = iso(t["ini"]), iso(t["fim"]), iso(t["de"]), iso(t["ate"])
        prazo = ate or ((datetime.date.fromisoformat(ini) - datetime.timedelta(days=1)).isoformat() if ini else "")
        if prazo and hoje > prazo:
            situacao = "Encerrada"
        elif de and hoje < de:
            situacao = "Por abrir"
        else:
            situacao = "Aberta"
        cidade = re.sub(r"\s*-\s*.*$", "", t["cidade"] or t["unidade"]).strip()
        cidade = re.sub(r"\s+Unidade M[óo]vel.*$", "", cidade).strip()  # «Pato Branco Unidade Móvel de Inovação…»
        unidade = f"Senac {t['unidade'] or cidade}"
        m_idade = re.search(r"(\d{2})\s*anos", t["req"])
        escolaridade = next((x.strip() for x in t["req"].split(";") if re.search(r"ano|ensino|fundamental|médio|superior", x, re.I)
                             and not re.fullmatch(r"\s*\d{2}\s*anos\s*", x)), "")
        quando = ", ".join(x for x in [t["dias"], t["horario"]] if x)
        mais = (f"Inscrições de {br(de)} a {br(ate)}. " if de and ate else "") + \
               f"Aulas de {br(ini)} a {br(fim)}" + (f", {quando}" if quando else "") + f". {unidade}." + \
               (f" Vagas gratuitas (PSG): {vagas}." if vagas else "") + \
               (" As vagas gratuitas desta turma já foram preenchidas: quem se candidata agora entra na lista de espera e "
                "pode ser chamado se houver desistências." if t.get("espera") else "") + \
               (" Inscrição somente presencial no Senac." if t["presencial"] == "1" else "") + \
               (f" Requisitos: {t['req']}." if t["req"] else "")
        campos = {
            "Título na fonte": t["titulo"][:200], "Unidade na fonte": unidade[:200], "Unidade": "",
            "Cidade": cidade, "Link de matrícula": link, "Início": ini, "Fim": fim, "Horário": quando[:120], "Dias": "",
            "Carga horária": f"{t['carga']} horas" if t["carga"] else "", "Vagas": str(vagas or ""),
            "Prazo de inscrição": prazo, "Idade mínima": m_idade.group(1) if m_idade else "", "Escolaridade": escolaridade[:120],
            "Documentos": "", "Mais informações": mais[:900], "Local na fonte": f"{unidade}, {cidade}",
            "Modo de inscrição": "presencial" if t["presencial"] == "1" else "online",
            "Situação": situacao, "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Lido no Chrome a {dia} (página da turma em www.pr.senac.br): «{t['titulo']} — {t['cidade']} — "
                          f"{t['ini']} a {t['fim']} — {quando} — Programa Senac de Gratuidade — Disponibilidade {vagas} vagas — "
                          f"período para candidatar-se {t['de']} a {t['ate']}»; conferido por código.")[:1500],
            "Auditoria": f"{hoje}: ok (unidade, cidade, datas, vagas PSG e período de inscrição da página oficial, lida no Chrome a {dia}).",
        }
        ex = existentes.get(link)
        if ex:
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, ex.get("Estado") == "Publicado")
            continue
        if situacao == "Encerrada":
            continue
        curso = cursos_id.get(k)
        if not curso:
            req_linhas = "\n".join(x.strip() for x in t["req"].split(";") if x.strip())
            novo = {
                "ID": id_curso(link, titulo), "Estado": "Novo", "Título": titulo[:200], "Entidade": ENTIDADE,
                "Link": link, "Local": "BR-PR", "Modalidade": "presencial", "País": "BR", "Região": "Paraná",
                "Cidade": "", "Descrição": "", "Origem da descrição": "", "Necessidades": necessidades("", titulo),
                "Perfis": "todos", "Condição de acesso": "", "Requisitos": req_linhas[:1200],
                "Idade mínima": m_idade.group(1) if m_idade else "", "Escolaridade mínima": escolaridade[:120],
                "Renda máxima": "", "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                "Duração": f"{t['carga']} horas" if t["carga"] else "", "Link verificado": "SIM", "Primeiro visto": hoje,
                "Última verificação": hoje, "Origem": "turmas",
                "Notas": ("Senac PR, vagas do Programa Senac de Gratuidade, lidas no Chrome (o site recusa o GitHub). Turma a "
                          "turma desde 2/12/2026 (pedido do responsável: cobrir o Sul)."),
                "Como me inscrever": ("1. Abra a página da turma no site do Senac PR.\n"
                                      "2. Na caixa «Programa Senac de Gratuidade», veja o período para candidatar-se.\n"
                                      "3. Dentro do período, candidate-se pelo site (entre ou cadastre-se) ou, quando a página diz "
                                      "«Inscrição somente presencial no Senac», vá à unidade.\n"
                                      "4. Acompanhe o resultado na página do edital de resultados do Senac PR."),
                "Nota da verificação": f"{hoje}: curso criado a partir das turmas PSG do Senac PR, lidas no Chrome a {dia}.",
                **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                "Evidência": " | ".join(x for x in [
                    f"gratuito: «{FRASE_GRATIS}» e «Programa Senac de Gratuidade — Disponibilidade "
                    f"{'entre na lista de espera' if t.get('espera') else str(vagas) + ' vagas'}» ({link}; lido no "
                    f"Chrome a {dia}, conferido por código)" if gratuito else "",
                    f"vagas: «{EDITAL_TEC_ORDEM}» ({EDITAL_TEC})" if t.get("tecnico") else "",
                    f"idade: «{m_idade.group(0)}» ({link}; requisitos da turma)" if m_idade else "",
                    f"escolaridade: «{escolaridade}» ({link}; requisitos da turma)" if escolaridade else ""] if x)[:1500],
                "Campos comprovados": ",".join(x for x in ["gratuito" if gratuito else "", "idade" if m_idade else "",
                                                           "escolaridade" if escolaridade else ""] if x),
                "Página do curso": link, "Destino do link": "curso",
                "O que falta confirmar": (EDITAL_TEC_FALTA if t.get("tecnico") else
                                          "A página não diz como os inscritos são escolhidos («Acompanhe a página do edital de "
                                          "resultados») nem as regras de renda do PSG; não diz se o certificado tem custo."),
                "Mudança a rever": "FALSE",
            }
            cursos_novos.append(novo)
            curso = cursos_id[k] = novo["ID"]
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
                and any(s in ("Aberta", "Por abrir") for s in por_curso.get(str(r.get("ID", "")).strip(), []))
                and gratuito and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma com vagas do Programa Senac de Gratuidade na página oficial (lida no "
            f"Chrome a {dia}) e frase da gratuidade conferida por código.")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        sits = por_curso.get(r["ID"].strip(), [])
        campos = {}
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        nova = "Aberto" if "Aberta" in sits else ("Por confirmar" if "Por abrir" in sits else "Encerrado")
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        if sits:
            campos["Última verificação"] = hoje
        if campos:
            alteracoes_cursos.append((r["_linha"], campos))
    for n in cursos_novos:
        sits = por_curso.get(n["ID"], [])
        if "Aberta" not in sits:
            n["Situação das inscrições"] = "Por confirmar" if "Por abrir" in sits else "Encerrado"
    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    base.guardar()
    abertas = sum(1 for _, s, v in estado_final.values() if v and s == "Aberta")
    por_abrir = sum(1 for _, s, v in estado_final.values() if v and s == "Por abrir")
    cidades = sorted({t["Cidade"] for t in novas})
    print(f"Senac PR: {len(novas)} turmas novas, {len(alteracoes)} atualizadas, {abertas} abertas e {por_abrir} por abrir; "
          f"{len(cursos_novos)} cursos novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); "
          f"{len(cidades)} cidades ({', '.join(cidades[:15])}); fora: {len(fora)}; "
          f"turmas fechadas de parceiros (palavra-chave): {DIAG.get('parceria', 0)}.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Senac PR: erro ({type(e).__name__}: {e}).")
        raise
