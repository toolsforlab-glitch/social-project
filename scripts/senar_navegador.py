"""Turmas presenciais do SENAR RS e do SENAR SP, lidas no Chrome do responsável uma vez por semana (decisão de 29/11/2026).
Entram pela regra I10 (cursos para quem trabalha no campo). Sem Claude: este script só passa para a base o que a leitura no
Chrome gravou.

Porquê o Chrome: os dois sites recusam o GitHub (o do Senar RS não responde; o do Senar SP dá 403 do Cloudflare).

Como chega aqui: a tarefa semanal «Projeto Social – Senar RS e SP no Chrome» corre no Chrome os extratores
scripts/navegador/senar_rs.js e senar_sp.js, copia o texto que eles produzem para estado/navegador/senar_rs.txt e
senar_sp.txt, faz commit e dispara este script (passo «senar_navegador.py»). Uso: python3 senar_navegador.py [rs|sp]
(sem argumento, os dois).

Formato dos ficheiros (texto, uma linha por registo, campos separados por «|»):
- «#LIDO|AAAA-MM-DD» — dia da leitura no Chrome;
- «#GRATIS|<texto da página oficial à volta da frase de gratuidade>» — a frase confere-se aqui por código
  («encontrada no navegador (Chrome), conferida por código»);
- RS: «T|slug|título|carga|município|início dd/mm/aaaa|fim|mín.|máx.|sindicato|telefone|e-mail|requisitos» e
  «C|título|conteúdo programático»;
- SP: «T|id do curso|id da turma|início dd/mm/aaaa|fim|período|município|sindicato» e
  «C|id do curso|título|carga|requisitos|objetivo».
Para o texto ficar curto, os extratores só mandam as turmas que ainda não começaram e só mandam a linha «C» dos cursos
que não estão em estado/navegador/senar_<rs|sp>_cursos.txt (lista que este script reescreve no fim: os cursos que já
estão na base). Dos cursos já conhecidos, o título vem da base.

Regras: uma turma por linha; aberta até à véspera do início; a leitura tem de ter no máximo 9 dias (senão as turmas não
são tocadas e fica uma pendência); turmas que deixam de aparecer numa leitura nova ficam «Encerrada».
"""
import datetime
import os
import re
import sys
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

AQUI = os.path.dirname(os.path.abspath(__file__))
MAX_DIAS = 9
FONTES = {
    "rs": {
        "nome": "SENAR RS", "ficheiro": "senar_rs.txt", "entidade": "SENAR Rio Grande do Sul (com os sindicatos rurais)",
        "local": "BR-RS", "regiao": "Rio Grande do Sul", "uf": "RS",
        "base": "https://www.senar-rs.com.br/agendas/", "pagina_gratis": "https://www.senar-rs.com.br/o-senar",
        "frase": ("As oportunidades de conhecimento e qualificação gratuitas que o Senar-RS oferece estão, em cada município "
                  "gaúcho, disponíveis por meio dos sindicatos rurais e sindicatos de trabalhadores rurais parceiros"),
        "fonte": "agenda do Senar-RS (senar-rs.com.br/agenda)",
    },
    "sp": {
        "nome": "SENAR SP", "ficheiro": "senar_sp.txt", "entidade": "SENAR São Paulo (Sistema FAESP, com os sindicatos rurais)",
        "local": "BR-SP", "regiao": "São Paulo", "uf": "SP",
        "base": "https://faespsenar.com.br/single-curso/?id=", "pagina_gratis": "https://faespsenar.com.br/cursos/",
        # 7/12/2026: o site trocou «…cursos oferecidos gratuitamente pelo Sistema FAESP/SENAR-AR-SP…» por esta frase
        "frase": ("O interessado deverá procurar o parceiro do SENAR-AR/SP (Sindicatos Rurais) de seu município ou próximo a "
                  "sua região e fazer sua inscrição. Valores dos cursos: GRATUITOS"),
        "fonte": "página «Próximas Turmas» de cada curso do FAESP/SENAR-SP (faespsenar.com.br/cursos/)",
    },
}
_FORA = re.compile(r"\bATeG\b|Agrinho|instrutor|mobilizador|Aprendizagem|Jovem Aprendiz|exclusiv|Escola|Campanha|Palestra",
                   re.I)
DIAS_ANTES = 60


def normal(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in n if not unicodedata.combining(c))).strip()


def iso(d):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", (d or "").strip())
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def titulo(s):
    """«SAO JOSÉ DO OURO» → «Sao José do Ouro» (a fonte nem sempre traz acentos: ficam como estão)."""
    pequenas = {"de", "da", "do", "das", "dos", "e"}
    s = re.sub(r"\s+", " ", (s or "").strip())
    return " ".join(p if i and p in pequenas else p.capitalize() for i, p in enumerate(s.lower().split(" ")))


def frase_titulo(s):
    """Títulos em maiúsculas do Senar SP: «ADMINISTRAÇÃO RURAL - LEGISLAÇÃO AMBIENTAL» → «Administração rural - Legislação
    ambiental»."""
    s = re.sub(r"\s+", " ", (s or "").strip())
    s = re.sub(r"\s*-\s*SEBRAE\s*\d*$", "", s)  # «… - SEBRAE 1477»: parceria, não faz parte do nome do curso
    if s != s.upper():
        return s
    partes = [p.strip().lower() for p in s.split(" - ")]
    return " - ".join(p[:1].upper() + p[1:] for p in partes if p)


def ler_ficheiro(cfg):
    caminho = os.path.join(AQUI, "..", "estado", "navegador", cfg["ficheiro"])
    if not os.path.exists(caminho):
        return None
    lido, gratis, turmas, cursos = "", "", [], {}
    for linha in open(caminho, encoding="utf-8").read().replace("¶", "\n").splitlines():
        p = [x.strip() for x in linha.split("|")]
        if p[0] == "#LIDO" and len(p) > 1:
            lido = p[1]
        elif p[0] == "#GRATIS" and len(p) > 1:
            gratis = "|".join(p[1:])
        elif p[0] == "T":
            turmas.append(p[1:])
        elif p[0] == "C":
            cursos[p[1]] = p[2:]
    return lido, gratis, turmas, cursos


def turmas_rs(cfg, linhas, cursos):
    out = []
    for p in linhas:
        if len(p) < 12:
            continue
        slug, nome, carga, mun, ini, fim, mn, mx, sind, tel, email, req = p[:12]
        idade = (re.search(r"(\d+)\s*anos", req) or [None, ""])[1]
        out.append({
            "chave_curso": normal(nome), "chave_extrator": nome, "nome": nome, "fonte_nome": nome, "link": cfg["base"] + slug, "id_turma": slug,
            "curso_link": f"https://www.senar-rs.com.br/agenda#{normal(nome).replace(' ', '-')}",
            "mun": titulo(mun), "ini": iso(ini), "fim": iso(fim), "periodo": "", "carga": carga.replace("h", " horas"),
            "vagas": mx, "sind": sind, "tel": tel, "email": email, "idade": idade,
            "requisitos": re.sub(r"\bIdade:\s*[;|]\s*", "", req).replace(" | ", "; ").replace(" ; ", "; "),
            "descricao": (cursos.get(nome) or [""])[0][:900],
            "procurar": nome,
        })
    return out


def turmas_sp(cfg, linhas, cursos):
    out = []
    for p in linhas:
        if len(p) < 7:
            continue
        cid, gid, ini, fim, periodo, mun, sind = p[:7]
        c = cursos.get(cid) or ["", "", "", ""]
        nome = frase_titulo(c[0]) or f"Curso {cid}"  # curso já conhecido: o título vem da base (em tratar)
        req = c[2] if len(c) > 2 else ""
        idade = (re.search(r"IDADE M[IÍ]NIMA DE (\d+)", req, re.I) or [None, ""])[1]
        out.append({
            "chave_curso": cid, "chave_extrator": cid, "nome": nome, "fonte_nome": c[0], "link": f"{cfg['base']}{cid}#turma-{gid}",
            "id_turma": gid, "curso_link": f"{cfg['base']}{cid}",
            "mun": titulo(re.sub(r"\s*Endere[çc]o:.*$", "", mun)), "ini": iso(ini), "fim": iso(fim), "periodo": periodo,
            "carga": c[1] if len(c) > 1 else "", "vagas": "", "sind": sind, "tel": "", "email": "", "idade": idade,
            "requisitos": req[:500].capitalize() if req.isupper() else req[:500],
            "descricao": (c[3] if len(c) > 3 else "")[:900].capitalize(), "procurar": "",
        })
    return out


def tratar(base, chave_fonte, hoje):
    cfg = FONTES[chave_fonte]
    lido = ler_ficheiro(cfg)
    if lido is None:
        print(f"{cfg['nome']}: ainda não há leitura do Chrome (estado/navegador/{cfg['ficheiro']}).")
        return
    dia, texto_gratis, linhas, cursos = lido
    try:
        idade = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(dia)).days
    except ValueError:
        idade = 999
    if idade > MAX_DIAS:
        print(f"{cfg['nome']}: a última leitura no Chrome é de {dia or '?'} ({idade} dias). Nada alterado.")
        registar_pendencia(base, f"{cfg['nome']}: a leitura semanal no Chrome está atrasada (última: {dia or '?'}).",
                           "Se a tarefa semanal do Chrome correu (computador ligado, Chrome aberto).",
                           cfg["pagina_gratis"], origem="senar_navegador.py")
        return
    gratuito = citacao_valida(cfg["frase"], texto_gratis)
    turmas = turmas_rs(cfg, linhas, cursos) if chave_fonte == "rs" else turmas_sp(cfg, linhas, cursos)
    print(f"{cfg['nome']}: leitura do Chrome de {dia}: {len(turmas)} turmas; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'}.")
    if len(turmas) < 10:
        print(f"{cfg['nome']}: poucas turmas na leitura; nada alterado.")
        return
    prefixo = cfg["base"].split("?")[0]
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Origem") == "turmas")
                     and (r.get("Entidade") == cfg["entidade"])]
    cursos_id, ocultos = {}, set()
    for r in linhas_cursos:
        k = (r.get("Página do curso") or r.get("Link") or "").strip()
        if r.get("Estado") == "Oculto":
            ocultos.add(k)
        else:
            cursos_id.setdefault(k, r["ID"].strip())
    titulos = {(r.get("Página do curso") or r.get("Link") or "").strip(): r.get("Título", "") for r in linhas_cursos}
    for t in turmas:
        if not t["fonte_nome"] or t["nome"].startswith("Curso "):
            t["nome"] = t["fonte_nome"] = titulos.get(t["curso_link"]) or t["nome"]
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(prefixo)}
    novas, alteracoes, historico, cursos_novos, vistos, fora = [], [], [], [], set(), []
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    limite = (datetime.date.fromisoformat(hoje) + datetime.timedelta(days=DIAS_ANTES)).isoformat()
    for t in turmas:
        k_curso = t["curso_link"]
        if k_curso in ocultos:
            continue
        m = _FORA.search(t["nome"] + " " + t["fonte_nome"])
        if m:
            fora.append(f"{t['nome'][:50]} ({m.group(0)})")
            continue
        link = t["link"]
        if link in vistos:
            continue
        vistos.add(link)
        if not t["ini"] or t["ini"] <= hoje:
            situacao = "Encerrada"
        elif t["ini"] > limite:
            situacao = "Por abrir"
        else:
            situacao = "Aberta"
        contato = " / ".join(x for x in [t["tel"], t["email"]] if x)
        local_inscricao = titulo(t["sind"]).replace("S.r.", "Sindicato Rural de").replace("Trab ", "Trabalhadores ")
        campos = {
            "Título na fonte": t["fonte_nome"][:200], "Unidade na fonte": t["sind"][:200], "Unidade": "",
            "Cidade": t["mun"], "Link de matrícula": t["curso_link"], "Início": t["ini"], "Fim": t["fim"],
            "Horário": t["periodo"][:120], "Dias": "", "Carga horária": t["carga"], "Vagas": t["vagas"],
            "Prazo de inscrição": "", "Idade mínima": t["idade"], "Escolaridade": "", "Documentos": "",
            "Mais informações": (f"De {br(t['ini'])} a {br(t['fim'])}, em {t['mun']}. Inscrição com {local_inscricao}"
                                 + (f": {contato}" if contato else "") + "."),
            "Local na fonte": t["mun"], "Modo de inscrição": "presencial", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Lido no Chrome a {dia} ({cfg['fonte']}): «{t['fonte_nome']} — {t['mun']} — {br(t['ini'])} a "
                          f"{br(t['fim'])} — {t['sind']}»; encontrado no navegador (Chrome), conferido por código.")[:1500],
            "Auditoria": f"{hoje}: ok (município, datas e sindicato na página oficial, lida no Chrome a {dia}).",
        }
        ex = existentes.get(link)
        if ex:
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, ex.get("Estado") == "Publicado")
        elif situacao == "Aberta":
            curso = cursos_id.get(k_curso)
            if not curso:
                novo = {
                    "ID": id_curso(k_curso, t["nome"]), "Estado": "Novo", "Título": t["nome"][:200],
                    "Entidade": cfg["entidade"], "Link": t["curso_link"], "Local": cfg["local"], "Modalidade": "presencial",
                    "País": "BR", "Região": cfg["regiao"], "Cidade": "", "Descrição": t["descricao"],
                    "Origem da descrição": "página oficial (lida no Chrome)" if t["descricao"] else "",
                    "Necessidades": necessidades("", t["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": t["requisitos"], "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                    "Duração": t["carga"], "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje,
                    "Origem": "turmas",
                    "Notas": (f"{cfg['fonte']}, lida no Chrome uma vez por semana (decisão do responsável de 29/11/2026). "
                              "Regra I10 (cursos para quem trabalha no campo, decisão de 28/11/2026)."),
                    "Como me inscrever": ("1. Veja na lista de turmas a cidade e as datas que lhe servem.\n"
                                          "2. Ligue ou vá ao sindicato rural indicado na turma e faça a inscrição.\n"
                                          "3. Pergunte se ainda há vagas e o que levar."),
                    "Nota da verificação": f"{hoje}: curso criado a partir da {cfg['fonte']}, lida no Chrome a {dia}.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                    "Evidência": (f"gratuito: «{cfg['frase']}» ({cfg['pagina_gratis']}; encontrada no navegador (Chrome) a "
                                  f"{dia}, conferida por código)" if gratuito else "")[:1500],
                    "Campos comprovados": "gratuito" if gratuito else "",
                    "Página do curso": t["curso_link"],
                    "Destino do link": "lista | procurar: «%s»" % t["procurar"][:80] if t["procurar"] else "curso",
                    "O que falta confirmar": ("A página não diz até quando há inscrições nem se ainda há vagas; confirme com "
                                              "o sindicato da turma. Não diz se o certificado tem custo."),
                }
                cursos_novos.append(novo)
                curso = cursos_id[k_curso] = novo["ID"]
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
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma aberta na página oficial (lida no Chrome a {dia}) e gratuidade "
            "escrita na página oficial.")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        n_abertas = por_curso.get(r["ID"].strip(), []).count("Aberta")
        campos = {}
        # 7/12/2026: um curso criado numa leitura em que a frase de gratuidade não se conferiu recebe a prova quando ela
        # volta a conferir-se (antes ficava «Novo» para sempre)
        if (gratuito and r.get("Estado") == "Novo" and r.get("Origem") == "turmas"
                and "gratuito" not in (r.get("Campos comprovados") or "")):
            prova = (f"gratuito: «{cfg['frase']}» ({cfg['pagina_gratis']}; encontrada no navegador (Chrome) a {dia}, "
                     "conferida por código)")
            ev = (r.get("Evidência") or "").strip()
            cc = (r.get("Campos comprovados") or "").strip()
            campos.update({"Evidência": ((ev + " | " if ev else "") + prova)[:1500],
                           "Campos comprovados": (cc + ", " if cc else "") + "gratuito"})
            r = {**r, **campos}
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
    conhecidos_caminho = os.path.join(AQUI, "..", "estado", "navegador", cfg["ficheiro"].replace(".txt", "_cursos.txt"))
    conhecidos = set()
    if os.path.exists(conhecidos_caminho):
        conhecidos = {l.strip() for l in open(conhecidos_caminho, encoding="utf-8") if l.strip()}
    conhecidos |= {t["chave_extrator"] for t in turmas if t["curso_link"] in cursos_id}
    with open(conhecidos_caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(conhecidos)) + "\n")
    print(f"{cfg['nome']}: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); fora: {len(fora)} "
          f"({'; '.join(sorted(set(fora))[:8])}).")


def main():
    escolha = sys.argv[1:] or ["rs", "sp"]
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    for k in escolha:
        try:
            tratar(base, k, hoje)
        except Exception as e:  # noqa: BLE001
            print(f"{FONTES[k]['nome']}: erro ({type(e).__name__}: {e}).")
            registar_pendencia(base, f"{FONTES[k]['nome']}: o script da leitura do Chrome falhou ({type(e).__name__}).",
                               "O erro no registo do GitHub Actions.", FONTES[k]["pagina_gratis"],
                               origem="senar_navegador.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
