"""Turmas dos cursos livres gratuitos do SENAI-SP (Gratuidade Regimental), lidas no Chrome do responsável.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê: a 1/12/2026 o responsável viu que Guarulhos, a segunda maior cidade de SP, quase não tinha cursos. O SENAI-SP
estava no site só como um resultado geral (C-97c84bf3, «Escolas SENAI da capital, da Grande São Paulo e do interior»),
que não aparece na busca por cidade. Agora cada turma gratuita entra com a sua cidade e escola (2/12/2026).

Porquê o Chrome: o pedido das turmas (POST www.sp.senai.br/cursosturmas/) recusa o GitHub (403). O extrator
scripts/navegador/senai_sp.js corre no Chrome, numa página do site; o texto vai para estado/navegador/senai_sp.txt
(commit) e este script corre no GitHub (passo «senai_sp_navegador.py» do verificar.yml).

Formato do ficheiro (campos separados por «|», linhas separadas por «¶» ou mudança de linha):
- «#LIDO|AAAA-MM-DD»; «#GRATIS|<texto das perguntas frequentes à volta de «cursos livres gratuitos»>»;
- «C|cursoId|título|slug|carga horária|área|estratégia|descrição» (a descrição desde 28/12/2026: o texto de
  apresentação da página do curso);
- «T|cursoId|escolaId|cidade da escola|bairro|endereço|cidade na turma|modalidade|vagas|início|fim|período|horário|
  bolsa (1/0)|rodapé (ex.: «BOLSA INSCRIÇÃO PRESENCIAL»)|observações|requisitos».
O extrator só manda turmas presenciais que ainda não começaram.

Regras: só turmas com «BOLSA» no rodapé (a vaga gratuita da Gratuidade Regimental) e a frase das perguntas frequentes
«o SENAI-SP oferece alguns cursos livres gratuitos» conferida por código. Aberta até à véspera do início (as matrículas
«se encerram ao término das vagas»); a leitura tem de ter no máximo MAX_DIAS dias; turmas que saem de uma leitura nova
ficam «Encerrada». Requisitos copiados da turma, sem reescrever (regra do responsável de 25/11). Texto que pede vínculo de
trabalho ou experiência comprovada: curso fica em Novo (uma pessoa decide). Cursos de aprendizagem ficam fora (E13).
"""
import datetime
import hashlib
import os
import re
import sys

from base import DESCRICAO_PAGINA, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "senai_sp.txt")
MAX_DIAS = 3
SITE = "https://www.sp.senai.br"
ENTIDADE = "SENAI São Paulo (Gratuidade Regimental)"
PAGINA_GRATIS = "https://www.sp.senai.br/perguntas-frequentes"
FRASE_GRATIS = "o SENAI-SP oferece alguns cursos livres gratuitos"
CARTAO_GERAL = "C-97c84bf3"
MIN_TURMAS_PARA_OCULTAR_GERAL = 30
_TITULOS_FORA = re.compile(r"aprendiz", re.I)
_VINCULO = re.compile(r"experi[êe]ncia (comprovada|profissional|m[íi]nima)|registro (na|em) CTPS|carteira de trabalho assinada|"
                      r"v[íi]nculo empregat|deve (estar|ser) (atuando|empregad|trabalhando)|comprovar (atua|experi)|"
                      r"indicad[oa] pela empresa|encaminhad[oa] pela empresa", re.I)
_ORDEM = re.compile(r"(se encerram|encerram-se|até) (ao|o) (término|preenchimento) das vagas|ordem de (chegada|inscrição|matrícula)", re.I)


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
    lido, gratis, cursos, turmas = "", "", {}, []
    for linha in open(FICHEIRO, encoding="utf-8").read().replace("¶", "\n").splitlines():
        p = [x.strip() for x in linha.split("|")]
        if p[0] == "#LIDO" and len(p) > 1:
            lido = p[1]
        elif p[0] == "#GRATIS":
            gratis = "|".join(p[1:])
        elif p[0] == "C" and len(p) >= 7:
            cursos[p[1]] = {"titulo": p[2], "slug": p[3], "carga": p[4], "area": p[5], "estrategia": p[6],
                            "descricao": p[7] if len(p) > 7 else ""}
        elif p[0] == "T" and len(p) >= 17:
            turmas.append(dict(zip(["curso", "escola", "cidade_escola", "bairro", "endereco", "cidade_turma", "modo", "vagas",
                                    "ini", "fim", "periodo", "horario", "bolsa", "rodape", "obs", "requisitos"], p[1:17])))
            t = turmas[-1]
            # leituras de 2/12/2026: o bairro vinha junto da morada («Vila Alpina (11) 2100-2150 Rua …»)
            m = re.match(r"^(.*?)\s*\(\d{2}\)\s*[\d\s-]+\s*(.*)$", t["endereco"]) if not t["bairro"] else None
            if m:
                t["bairro"], t["endereco"] = m.group(1).strip(), m.group(2).strip()
    return lido, gratis, cursos, turmas


def descricao_de(c):
    """Texto de apresentação da página do curso, como a fonte o escreve; fora do tamanho esperado, fica sem."""
    d = re.sub(r"\s+", " ", c.get("descricao") or "").strip()
    return d if 40 <= len(d) <= 900 else ""


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    lido = ler()
    if lido is None:
        print("SENAI-SP: ainda não há leitura do Chrome (estado/navegador/senai_sp.txt).")
        return 0
    dia, texto_gratis, cursos, turmas = lido
    try:
        idade = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(dia)).days
    except ValueError:
        idade = 999
    if idade > MAX_DIAS:
        print(f"SENAI-SP: a última leitura no Chrome é de {dia or '?'} ({idade} dias). Nada alterado.")
        registar_pendencia(base, f"SENAI-SP: a leitura no Chrome está atrasada (última: {dia or '?'}).",
                           "Se a tarefa do Chrome correu (computador ligado, Chrome aberto).",
                           SITE + "/cursos/cursos-livres/0?gratuito=1", origem="senai_sp_navegador.py")
        base.guardar()
        return 0
    gratuito = citacao_valida(FRASE_GRATIS, texto_gratis)
    print(f"SENAI-SP: leitura do Chrome de {dia}: {len(cursos)} cursos, {len(turmas)} turmas; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'}.")
    if len(turmas) < 20:
        print("SENAI-SP: poucas turmas na leitura; nada alterado.")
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
                  if (t.get("Link da turma") or "").startswith(SITE + "/curso/")}
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    novas, alteracoes, cursos_novos, vistos, fora, rever = [], [], [], set(), [], []
    ordem_por_curso = {}
    for t in turmas:
        c = cursos.get(t["curso"])
        if not c or not c["slug"]:
            continue
        if t["bolsa"] != "1":
            continue
        if _TITULOS_FORA.search(c["titulo"]):
            fora.append(c["titulo"][:50])
            continue
        pagina = f"{SITE}/curso/{c['slug']}/{t['curso']}"
        if pagina in ocultos:
            continue
        marca = hashlib.sha1(f"{t['periodo']}|{t['horario']}".encode()).hexdigest()[:6]
        link = f"{pagina}#escola-{t['escola']}-{t['ini']}-{marca}"
        if link in vistos:
            continue
        vistos.add(link)
        situacao = "Aberta" if t["ini"] and t["ini"] > hoje else "Encerrada"
        cidade = cidade_bonita(t["cidade_turma"] or t["cidade_escola"])
        prazo = (datetime.date.fromisoformat(t["ini"]) - datetime.timedelta(days=1)).isoformat() if t["ini"] else ""
        ordem = _ORDEM.search(t["obs"])
        if ordem:
            ordem_por_curso[pagina] = ordem.group(0)
        presencial = "PRESENCIAL" in t["rodape"].upper()
        escola = f"SENAI {cidade_bonita(t['cidade_escola'])}" + (f" – {t['bairro']}" if t["bairro"] else "")
        onde = ", ".join(x for x in [t["endereco"], t["bairro"], cidade_bonita(t["cidade_escola"])] if x)
        quando = f"{t['periodo']}, {t['horario']}".strip(", ")
        campos = {
            "Título na fonte": c["titulo"][:200], "Unidade na fonte": escola[:200], "Unidade": "",
            "Cidade": cidade, "Link de matrícula": pagina, "Início": t["ini"], "Fim": t["fim"],
            "Horário": quando[:120], "Dias": "", "Carga horária": f"{c['carga']} horas" if c["carga"] else "",
            "Vagas": t["vagas"], "Prazo de inscrição": prazo, "Idade mínima": "", "Escolaridade": "", "Documentos": "",
            "Mais informações": (f"Aulas de {br(t['ini'])} a {br(t['fim'])}, {quando}. {escola}" + (f" ({onde})" if onde else "")
                                 + "." + (f" {t['obs']}" if t["obs"] else "")
                                 + (f" Requisitos: {t['requisitos']}" if t["requisitos"] else ""))[:900],
            "Local na fonte": f"{escola}, {cidade}", "Modo de inscrição": "presencial" if presencial else "online",
            "Situação": situacao, "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": (f"Lido no Chrome a {dia} (turmas do curso na página www.sp.senai.br, «Ver turmas»): «{c['titulo']} — "
                          f"{escola} — {br(t['ini'])} a {br(t['fim'])} — {quando} — Vagas: {t['vagas']} — {t['rodape']}»"
                          + (f"; «{ordem.group(0)}»" if ordem else "") + "; encontrado no navegador (Chrome), conferido por código.")[:1500],
            "Auditoria": f"{hoje}: ok (escola, cidade, datas, vagas e «BOLSA» da página oficial, lida no Chrome a {dia}).",
        }
        ex = existentes.get(link)
        if ex:
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, ex.get("Estado") == "Publicado")
            continue
        if situacao != "Aberta":
            continue
        curso = cursos_id.get(pagina)
        if not curso:
            vinculo = _VINCULO.search(t["requisitos"])
            m_idade = re.search(r"no m[íi]nimo (\d{2}) anos", t["requisitos"])
            requisitos = "\n".join(x.strip() for x in re.split(r"(?<=[.;])\s*(?=[A-ZÁÉÍÓÚ])", t["requisitos"]) if x.strip())
            novo = {
                "ID": id_curso(pagina, c["titulo"]), "Estado": "Novo", "Título": c["titulo"][:200], "Entidade": ENTIDADE,
                "Link": pagina, "Local": "BR-SP", "Modalidade": "presencial", "País": "BR", "Região": "São Paulo",
                "Cidade": "", "Descrição": descricao_de(c),
                "Origem da descrição": DESCRICAO_PAGINA if descricao_de(c) else "",
                "Necessidades": necessidades("", c["titulo"]), "Perfis": "todos", "Condição de acesso": "",
                "Requisitos": requisitos[:1200], "Idade mínima": m_idade.group(1) if m_idade else "", "Renda máxima": "",
                "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                "Duração": f"{c['carga']} horas" if c["carga"] else "", "Link verificado": "SIM", "Primeiro visto": hoje,
                "Última verificação": hoje, "Origem": "turmas",
                "Notas": ("SENAI-SP, cursos livres gratuitos (Gratuidade Regimental), lidos no Chrome (o pedido das turmas recusa "
                          "o GitHub). Turma a turma desde 2/12/2026 (pedido do responsável: cobrir Guarulhos e o resto do estado)."
                          + (f" Requisito da turma pede «{vinculo.group(0)}»: decide uma pessoa." if vinculo else "")),
                "Como me inscrever": ("1. Abra a página do curso e procure a escola da sua cidade.\n"
                                      "2. Clique em «Ver turmas» e escolha uma turma com «BOLSA».\n"
                                      "3. Siga o que a turma indica: em muitas, a matrícula é presencial na secretaria da escola, "
                                      "até acabarem as vagas, com RG, CPF, comprovante de escolaridade e de endereço."),
                "Nota da verificação": f"{hoje}: curso criado a partir das turmas do SENAI-SP, lidas no Chrome a {dia}.",
                **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                "Evidência": " | ".join(x for x in [
                    f"gratuito: «{FRASE_GRATIS}» ({PAGINA_GRATIS}; conferida por código) e «BOLSA» na turma ({pagina}; lido no "
                    f"Chrome a {dia})" if gratuito else "",
                    f"idade: «{m_idade.group(0)}» ({pagina}; requisitos da turma, lido no Chrome)" if m_idade else ""] if x)[:1500],
                "Campos comprovados": ",".join(x for x in ["gratuito" if gratuito else "", "idade" if m_idade else ""] if x),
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
    # seleção: as observações de uma turma do curso dizem como se preenchem as vagas («se encerram ao término das vagas»)
    for n in cursos_novos:
        frase = ordem_por_curso.get(n["Página do curso"])
        if frase:
            n["Evidência"] = (n["Evidência"] + f" | seleção: «{frase}» ({n['Página do curso']}; observações da turma, lido no Chrome)")[:1500]
        else:
            n["O que falta confirmar"] += " Como as vagas são preenchidas não está escrito na turma."

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), []) and gratuito
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma com «BOLSA» na página oficial (lida no Chrome a {dia}) e gratuidade "
            "escrita nas perguntas frequentes do SENAI-SP.")
    for n in cursos_novos:
        if pode_publicar(n):
            n["Estado"], n["Nota da verificação"] = "Publicado", nota
    alteracoes_cursos = []
    por_pagina = {f"{SITE}/curso/{c['slug']}/{k}": c for k, c in cursos.items()}
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        n_abertas = por_curso.get(r["ID"].strip(), []).count("Aberta")
        campos = {}
        # curso já na base sem descrição: entra o texto de apresentação da página do curso (28/12/2026)
        c_pg = por_pagina.get((r.get("Link") or "").strip())
        if c_pg and descricao_de(c_pg) and not (r.get("Descrição") or "").strip():
            campos.update({"Descrição": descricao_de(c_pg), "Origem da descrição": DESCRICAO_PAGINA})
        if pode_publicar(r):
            campos.update({"Estado": "Publicado", "Nota da verificação": nota})
        nova = "Aberto" if n_abertas else "Encerrado"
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
                    "Notas": ((r.get("Notas") or "") + f"\n{hoje}: oculto: as turmas do SENAI-SP passaram a entrar uma a uma, "
                              "com cidade e escola (senai_sp_navegador.py; pedido do responsável de 1/12/2026).").strip()}))
                print(f"SENAI-SP: resultado geral {CARTAO_GERAL} oculto ({abertas} turmas abertas publicadas uma a uma).")
    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    base.guardar()
    cidades = sorted({t["Cidade"] for t in novas} | {c.get("Cidade", "") for _, c in alteracoes if c.get("Situação") == "Aberta"})
    print(f"SENAI-SP: {len(novas)} turmas novas, {len(alteracoes)} atualizadas, {abertas} abertas; {len(cursos_novos)} cursos "
          f"novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados); {len(cidades)} cidades "
          f"({', '.join(cidades[:12])}); fora: {len(fora)}; para uma pessoa decidir: {len(rever)} ({'; '.join(rever[:6])}).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"SENAI-SP: erro ({type(e).__name__}: {e}).")
        raise
