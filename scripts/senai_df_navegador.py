"""Cursos gratuitos do SENAI DF (Gratuidade Regimental, Edital 01/2027), da lista do site lida no Chrome.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê (12/12/2026): os 80 cursos do Edital 01/2027 passaram a uma linha cada (M8) a partir da lista oficial
(sistemafibra.org.br/senai/cursos_gratuidade/indexCursos.php), lida no navegador; o site não responde ao GitHub. O
extrator scripts/navegador/senai_df.js corre numa página de sistemafibra.org.br e grava estado/navegador/senai_df.txt:
«#LIDO|data|url», «C|id|tipo|nome|descrição|requisitos» por curso e «T|id|escola|turno|carga horária» por oferta.
Este script mantém as linhas da aba Cursos em dia:
- curso novo na lista: entra com os campos comuns de um curso do SENAI DF já publicado (link, prazo, passos de
  inscrição, renda, evidência do edital) e os seus (nome, descrição, requisitos, escolas, turnos, carga horária);
- curso que muda (escolas, turnos, carga, requisitos, descrição): a linha é atualizada;
- curso que sai da lista: «Encerrado» (não se apaga). Se a leitura trouxer menos de metade dos cursos publicados,
  não se encerra nada e abre-se uma pendência (leitura incompleta);
- linhas «Revisto por pessoa» ou Ocultas não mudam (T2); leitura com mais de MAX_DIAS dias abre uma pendência.
SECO=1 só mostra o diagnóstico.
"""
import datetime
import os
import re
import sys

from base import Base, carregar_config, com_turno, registar_pendencia
from cursos import id_curso
from turmas import hoje_ceara

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "senai_df.txt")
MAX_DIAS = 10
LINK = "https://sistemafibra.org.br/senai/cursos_gratuidade/indexCursos.php"
ENTIDADE = "SENAI Distrito Federal (Gratuidade Regimental)"
SUFIXO = " – SENAI DF (Gratuidade Regimental, Edital 01/2027)"
REQUISITOS = ("Renda familiar de até 1,5 salário mínimo por pessoa (autodeclaração)\n"
              "Escolaridade e outros requisitos variam por curso (Anexo III do edital)")
ESCOLA = {"Senai Gama": "Gama", "Senai Brasília": "Brasília (SIG)", "Senai Taguatinga": "Taguatinga",
          "Senai Sobradinho": "Sobradinho"}
TURNO = {"Matutino": "Manhã", "Vespertino": "Tarde", "Noturno": "Noite"}
TEC = re.compile(r"banco de dados|desenvolvedor|python|cloud|ciberné|hacker|linux|red hat|aws|análise de dados|jogos|"
                 r"computadores", re.I)
DIG = re.compile(r"computador com ia|photoshop|indesign|illustrator|adobe", re.I)
NEG = re.compile(r"^gestão|produtividade|comprador|recursos humanos|metodologias", re.I)
CAMPOS = ["Descrição", "Requisitos", "Cidade", "Onde se inscrever", "Modalidade", "Turno", "Duração", "Idade mínima", "Escolaridade mínima", "Necessidades"]


def lista_e(xs):
    xs = list(xs)
    return ", ".join(xs[:-1]) + (" e " + xs[-1] if len(xs) > 1 else "".join(xs))


def idade(req):
    m = re.search(r"(\d{2})\s*anos", req)
    return f"{m.group(1)} anos" if m else ""


def escolaridade(req):
    t = req.lower()
    if re.search(r"t[ée]cnico ou forma[çc][ãa]o superior", t):
        return ""
    if re.search(r"m[ée]dio completo ou cursando|ensino m[ée]dio incompleto|cursando.{0,40}m[ée]dio|1º ano do ensino m[ée]dio|"
                 r"matr[íi]cula no ensino m[ée]dio", t):
        return "Médio incompleto"
    if re.search(r"conclu[íi]do o ensino m[ée]dio|ensino m[ée]dio completo", t):
        return "Médio completo"
    if re.search(r"fundamental (ii )?completo|conclu[íi]do (o )?ensino fundamental", t):
        return "Fundamental completo"
    if re.search(r"fundamental|[56]º ano|[56]ª série", t):
        return "Fundamental incompleto"
    return ""


def arrumar(t):
    """Tira o espaço antes da pontuação («16 anos .»), como no passo que separou os cursos."""
    return re.sub(r"\s+([.,;:])", r"\1", (t or "").strip())


def ler():
    """{id: {tipo, nome, desc, req, turmas: [(escola, turno, ch)]}} e a data da leitura."""
    cursos, data = {}, ""
    with open(FICHEIRO, encoding="utf-8") as f:
        for linha in f.read().splitlines():
            p = linha.split("|")
            if p[0] == "#LIDO":
                data = p[1]
            elif p[0] == "C" and len(p) >= 6:
                cursos[p[1]] = {"tipo": p[2], "nome": p[3].strip(), "desc": arrumar(p[4]), "req": arrumar(p[5]), "turmas": []}
            elif p[0] == "T" and len(p) >= 5 and p[1] in cursos:
                cursos[p[1]]["turmas"].append((p[2].strip(), p[3].strip(), p[4].strip()))
    return cursos, data


def campos(c):
    """Os campos próprios de um curso, como no passo de 12/12/2026 que separou o cartão geral."""
    nome, req, desc = c["nome"], c["req"], c["desc"]
    escolas, online = {}, False
    for esc, turno, _ in c["turmas"]:
        e = ESCOLA.get(esc, esc.replace("Senai ", ""))
        escolas.setdefault(e, [])
        v = "on-line" if turno == "Online" else {"Matutino": "manhã", "Vespertino": "tarde", "Noturno": "noite"}.get(turno, turno.lower())
        online = online or turno == "Online"
        if v not in escolas[e]:
            escolas[e].append(v)
    ordem = ["manhã", "tarde", "noite", "on-line"]
    turmas_txt = "; ".join(f"{e} ({lista_e(sorted(v, key=lambda x: ordem.index(x) if x in ordem else 9))})"
                           for e, v in escolas.items())
    turnos = [TURNO[t] for t in ("Matutino", "Vespertino", "Noturno") if any(x[1] == t for x in c["turmas"])]
    cargas = sorted({x[2] for x in c["turmas"] if x[2].isdigit()}, key=int)
    tipo = "qualificação profissional" if c["tipo"].startswith("Qualifica") else "aperfeiçoamento profissional"
    texto = (f"Curso gratuito de {tipo} do SENAI DF para pessoas de baixa renda (Gratuidade Regimental, Edital 01/2027)"
             + (f", com {' ou '.join(cargas)} horas-aula" if cargas else "") + f". {desc} Turmas: {turmas_txt}."
             + (" Nas turmas on-line, as aulas são pela internet, mas a matrícula é feita na escola do SENAI." if online else ""))
    # 28/12/2026: os requisitos de cada curso, como a lista do SENAI DF os escreve, vão para «Requisitos» (um por linha),
    # em vez da frase geral «variam por curso» e de uma repetição no fim da descrição; assim a busca lê a escolaridade
    reqs = REQUISITOS.split("\n")[0] + "".join("\n" + x.strip().rstrip(".") for x in re.split(r";|\.\s+(?=[A-ZÀ-Ú])", req) if x.strip()) if req else REQUISITOS
    nec = ["profissao", "emprego"] + (["tecnologia"] if TEC.search(nome) else []) + (["digital"] if DIG.search(nome) else []) \
        + (["negocio"] if NEG.search(nome) else [])
    return {"Título": nome + SUFIXO, "Descrição": texto[:1500], "Requisitos": reqs, "Cidade": lista_e(escolas),
            "Modalidade": "misto" if online else "presencial", "Turno": ", ".join(turnos),
            "Duração": f"{' ou '.join(cargas)} horas-aula" if cargas else "", "Idade mínima": idade(req),
            "Escolaridade mínima": escolaridade(req), "Necessidades": ", ".join(nec)}


def main():
    seco = bool(os.environ.get("SECO"))
    hoje = hoje_ceara()
    if not os.path.exists(FICHEIRO):
        print("SENAI DF: não há leitura do Chrome (estado/navegador/senai_df.txt). Nada feito.")
        return 0
    lidos, data = ler()
    base = None if seco else Base()
    if base:
        carregar_config(base)
    idade_dias = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(data)).days if data else 999
    print(f"SENAI DF: leitura de {data or '?'} ({idade_dias} dias), {len(lidos)} cursos, "
          f"{sum(len(c['turmas']) for c in lidos.values())} ofertas.")
    if idade_dias > MAX_DIAS:
        if base:
            registar_pendencia(base, f"SENAI DF: a última leitura no Chrome é de {data} ({idade_dias} dias).",
                               "Correr de novo a leitura semanal do SENAI DF no Chrome (navegador/senai_df.js).", LINK,
                               origem="senai_df_navegador.py")
            base.guardar()
        return 0
    if seco:
        for c in list(lidos.values())[:3]:
            print(campos(c))
        return 0
    linhas = [r for r in base.tabela("Cursos") if r.get("Entidade") == ENTIDADE and r.get("Link") == LINK
              and r.get("Título", "").endswith(SUFIXO)]
    modelo = next((r for r in linhas if r.get("Estado") == "Publicado"), None)
    if not modelo:
        print("SENAI DF: nenhum curso publicado para servir de modelo; nada feito.")
        return 0
    por_id = {r["ID"]: r for r in linhas}
    # escolas com endereço na aba Organizações (regra M39, 28/12/2026): a inscrição é pela internet, por isso o campo vai
    # com «aulas:» à frente e o site mostra «Onde são as aulas», com o endereço de cada escola que tem o curso
    orgs = {(o.get("Município") or "").strip(): o["ID"].strip() for o in (base.tabela("Organizações") if "Organizações" in base.abas() else [])
            if (o.get("Entidade responsável") or "").strip() == "SENAI Distrito Federal" and o.get("ID")}

    def onde(c):
        # 29/12/2026 (achado da auditoria): curso só com turmas on-line não tem aulas na escola, só a matrícula; aí o
        # bloco chama-se «Onde é a matrícula». Com turmas presenciais, entram só as escolas que as têm.
        presenciais = [t for t in c["turmas"] if t[1] != "Online"]
        ids = list(dict.fromkeys(orgs.get(ESCOLA.get(esc, esc), "") for esc, _, _ in (presenciais or c["turmas"])))
        return ("aulas: " if presenciais else "matricula: ") + ", ".join(ids) if ids and all(ids) else ""
    vistos, novos, alts = set(), [], []
    ev_base = (modelo.get("Evidência") or "").split(" | requisitos: «")[0]
    for c in lidos.values():
        f = campos(c)
        if onde(c):
            f["Onde se inscrever"] = onde(c)
        ident = id_curso(LINK, f["Título"])
        vistos.add(ident)
        ev = (ev_base + f" | requisitos: «{c['req']}» ({LINK})")[:2500] if c["req"] else ev_base
        r = por_id.get(ident)
        if r:
            if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
                continue
            mud = {k: v for k, v in f.items() if k in CAMPOS and (r.get(k) or "") != v}
            mud.update(com_turno(r, f.get("Turno") or ""))
            mud["Última verificação"] = hoje
            if (r.get("Situação das inscrições") or "") == "Encerrado" and (modelo.get("Inscrições até") or "") >= hoje:
                mud["Situação das inscrições"] = modelo.get("Situação das inscrições") or "Aberto"
            if len(mud) > 1:
                mud["Evidência"] = ev
                mud["Notas"] = ((r.get("Notas") or "") + f"\n{hoje}: atualizado por senai_df_navegador.py ("
                                + ", ".join(k for k in mud if k in CAMPOS or k == "Situação das inscrições") + ").").strip()
            alts.append((r["_linha"], mud))
            continue
        d = {k: v for k, v in modelo.items() if not k.startswith("_")}
        for k in ("Turmas abertas (cartão geral)", "Turmas contadas em", "O que se contou", "Impressão da página",
                  "Página mudou em", "Próxima verificação", "Revisto por pessoa", "Aviso no site"):
            d[k] = ""
        d.update(f)
        d.update(com_turno(d, f.get("Turno") or ""))
        d.update({"ID": ident, "Estado": "Publicado", "Primeiro visto": hoje, "Última verificação": hoje,
                  "Destino do link": f"lista | procurar: «{c['nome']}»", "Evidência": ev,
                  "Origem da descrição": "Resumo",
                  "Notas": f"{hoje}: criado por senai_df_navegador.py a partir da lista do SENAI DF lida no Chrome; campos "
                           f"comuns copiados de {modelo['ID']}."})
        novos.append(d)
    fora = [r for i, r in por_id.items() if i not in vistos and r.get("Estado") == "Publicado"
            and not (r.get("Revisto por pessoa") or "").strip() and r.get("Situação das inscrições") != "Encerrado"]
    publicados = sum(1 for r in linhas if r.get("Estado") == "Publicado")
    if publicados and len(lidos) < publicados / 2:
        registar_pendencia(base, f"SENAI DF: a leitura trouxe {len(lidos)} cursos, menos de metade dos {publicados} publicados.",
                           "Ver se a página mudou ou se a leitura falhou; nenhum curso foi encerrado.", LINK,
                           origem="senai_df_navegador.py")
        fora = []
    for r in fora:
        alts.append((r["_linha"], {"Situação das inscrições": "Encerrado", "Última verificação": hoje,
                                   "Notas": ((r.get("Notas") or "") + f"\n{hoje}: saiu da lista do SENAI DF (leitura de "
                                             f"{data}); Encerrado.").strip()}))
    base.atualizar("Cursos", alts)
    base.acrescentar("Cursos", novos)
    base.guardar()
    mudados = sum(1 for _, m in alts if len(m) > 1 and "Encerrado" not in m.values())
    print(f"SENAI DF: {len(novos)} cursos novos, {mudados} atualizados, {len(fora)} encerrados (saíram da lista).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
