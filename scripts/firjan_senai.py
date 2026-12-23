"""Turmas gratuitas da Firjan SENAI (Rio de Janeiro, Gratuidade Regimental), lidas do edital oficial, sem Claude
(30/11/2026, pedido do responsável: mais cursos nos estados com pouca oferta).

A página https://firjansenai.com.br/sobre/conheca-a-firjan-senai/editais-gratuitos liga ao «Edital para Preenchimento
de Vagas Gratuitas em Cursos de Qualificação Profissional do SENAI-RJ» (o de 23/11/2026 tem 11.260 vagas e umas 440
turmas, com início entre janeiro e abril de 2027). A tabela do item 4.1 tem, por turma: unidade, endereço, curso,
pré-requisito, carga horária, formato, turno, horário, dias, início, fim e vagas. O leitor lê a tabela com pdfplumber.
O site da Firjan recusa a VPN do Brasil, mas abre a partir do GitHub (sonda de 30/11).

Regras, com a frase do edital conferida por código a cada leitura (citacao_valida):
- gratuidade: «vagas gratuitas, no âmbito da gratuidade regimental do SENAI-RJ, que serão destinadas a pessoas de baixa
  renda»; renda: «Possuir renda familiar mensal per capita bruta de até 1,5 salário-mínimo federal»;
- escolha por ordem de inscrição (regra I5): «a ordem de inscrição»;
- inscrições e matrículas no período do item 3.19 («Inscrições e Matrículas … até …»), presencialmente na unidade; cada
  turma fica aberta até ao primeiro dia de aula (ou até ao fim do período, se for antes), como no Senac AM;
- entram todas as turmas (decisão do responsável, 30/11/2026): presenciais, «EaD Semipresencial» e «EaD 50% online»
  (com aulas na unidade) e «EaD 100% online». Um curso só com turmas 100% on-line fica com modalidade on-line e local
  BR-RJ: o site mostra-o só no Rio de Janeiro (não na lista nacional de cursos on-line), com o aviso de que o edital
  não diz se aceita alunos de fora do estado;
- o edital do Programa de Qualificação Setorial fica fora: a inscrição é feita pelos sindicatos (item 2.2);
- a cidade vem do nome da unidade; se o endereço da turma não tiver essa cidade, a turma fica para rever.
Os PDFs já lidos ficam em estado/firjan_senai.json.
"""
import html as _html
import io
import json
import os
import re
import sys
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim
from comum import baixar, caminho
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://www.firjansenai.com.br"
EDITAIS = "https://firjansenai.com.br/sobre/conheca-a-firjan-senai/editais-gratuitos"
ENTIDADE = "Firjan SENAI (Gratuidade Regimental)"
TITULO_EDITAL = "Edital para Preenchimento de Vagas Gratuitas em Cursos de Qualificação Profissional do SENAI-RJ"
FRASE_GRATUIDADE = ("vagas gratuitas, no âmbito da gratuidade regimental do SENAI-RJ, que serão destinadas a pessoas "
                    "de baixa renda")
FRASE_RENDA = "Possuir renda familiar mensal per capita bruta de até 1,5 salário-mínimo federal"
FRASE_ORDEM = "a ordem de inscrição"
PERIODO = re.compile(r"Inscri[çc][õo]es\s+e\s+Matr[íi]culas\s*\d?\s+(\d{2})/(\d{2})/(\d{4})\s+at[ée]\s+(\d{2})/(\d{2})/(\d{4})", re.I)
FRASE_DOCUMENTOS = "Documentos obrigatórios para a matrícula"
DOCUMENTOS = ("Documento de identificação oficial com foto e CPF; comprovante de escolaridade conforme o pré-requisito; "
              "autodeclaração de baixa renda (modelo no Anexo I do edital); menores de idade vão com o responsável legal")
REQUISITO_RENDA = "Renda familiar de até 1,5 salário mínimo por pessoa (autodeclaração na matrícula)"
ESTADO = caminho("estado", "firjan_senai.json")
VERSAO_LEITOR = 3   # sobe quando a leitura da tabela muda: o edital já lido volta a ser lido (2: colunas pela posição; 3: só quando o
#                     nome do curso está na posição esperada, senão o modo antigo; 4/12/2026)
DATA = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
SO_DATA = re.compile(r"^\d{2}/\d{2}/\d{4}$")
ONLINE = re.compile(r"EaD\s+100\s*%", re.I)   # aulas todas pela internet
A_DISTANCIA = re.compile(r"EaD", re.I)          # 50% on-line, semipresencial e 100% on-line
LINK_EAD = re.compile(r"https?://\S*firjansenaisesi\S*", re.I)
RIO = "Rio de Janeiro"
# cidade de cada unidade (pelo nome da unidade; os bairros do Rio ficam «Rio de Janeiro»)
CIDADE_UNIDADE = {"angra dos reis": "Angra dos Reis", "barra mansa": "Barra Mansa", "benfica": RIO,
                  "campos": "Campos dos Goytacazes", "duque de caxias": "Duque de Caxias", "friburgo": "Nova Friburgo",
                  "itaguai": "Itaguaí", "itaperuna": "Itaperuna", "jacarepagua": RIO, "laranjeiras": RIO, "macae": "Macaé",
                  "maracana": RIO, "niteroi": "Niterói", "nova iguacu": "Nova Iguaçu", "padua": "Santo Antônio de Pádua",
                  "petropolis": "Petrópolis", "regiao dos lagos": "São Pedro da Aldeia", "resende": "Resende",
                  "sao goncalo": "São Gonçalo", "tijuca": RIO, "tres rios": "Três Rios", "valenca": "Valença",
                  "vicente de carvalho": RIO, "vila isabel": RIO, "volta redonda": "Volta Redonda", "caxias": "Duque de Caxias"}


def sem_acentos(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", sem_acentos(s)).strip("-")[:60]


def limpo(s):
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def iso(m):
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def cidade_da_unidade(unidade):
    u = sem_acentos(unidade)
    for k in sorted(CIDADE_UNIDADE, key=len, reverse=True):
        if k in u:
            return CIDADE_UNIDADE[k]
    return ""


def unidade_propria(s):
    s = limpo(s)
    return re.sub(r"^Senai\b", "SENAI", s)


def editais():
    """[url do PDF] ligados na página de editais gratuitos (o de Qualificação Profissional é escolhido pelo título)."""
    pag = baixar(EDITAIS, timeout=60).decode("utf-8", "replace")
    urls = [_html.unescape(h) for h in re.findall(r'href="([^"]+\.pdf)"', pag, re.I)]
    return list(dict.fromkeys(u if u.startswith("http") else SITE + u for u in urls))


def ler_pdf(dados):
    """(texto, [linhas das tabelas]) do PDF."""
    import pdfplumber
    texto, linhas = [], []
    with pdfplumber.open(io.BytesIO(dados)) as pdf:
        for p in pdf.pages:
            texto.append(p.extract_text() or "")
            for t in p.extract_tables():
                linhas += [[limpo(c) for c in row] for row in t]
    return "\n".join(texto), linhas


def turmas_das_tabelas(linhas):
    """[turma] da tabela do item 4.1. Colunas: unidade, endereço, curso, pré-requisito, carga, formato, turno, horário,
    dias, início, fim e vagas. A linha de turma acha-se pelas duas datas seguidas (início e fim); os outros campos leem-se
    pela posição em relação a elas na linha tal como veio do PDF, com as células vazias no lugar (4/12/2026: um
    pré-requisito vazio, com as vazias tiradas, punha o endereço como nome do curso em Nova Iguaçu). Unidade e endereço
    vazios (célula fundida com a linha de cima) herdam os da linha anterior."""
    out, unidade, endereco = [], "", ""
    for row in linhas:
        row = [c or "" for c in row]
        j = next((k for k in range(len(row) - 1) if SO_DATA.match(row[k]) and SO_DATA.match(row[k + 1])), None)
        if j is not None and j >= 7 and re.fullmatch(r"\d{1,4}\s*h?", row[j - 5], re.I) and row[j - 7]:
            campos = row[j - 7:j]
            resto = [c for c in row[j + 2:] if c]
            antes = [c for c in row[:j - 7] if c]
        else:  # linha com colunas a mais ou a menos (ex.: SENAI Niterói, com o nome do curso vazio na posição esperada):
            # posição contada sem as células vazias, como até 4/12/2026
            cel = [c for c in row if c]
            j = next((k for k in range(len(cel) - 1) if SO_DATA.match(cel[k]) and SO_DATA.match(cel[k + 1])), None)
            if j is None or j < 7 or not re.fullmatch(r"\d{1,4}\s*h?", cel[j - 5], re.I):
                continue
            campos, resto, antes, row = cel[j - 7:j], cel[j + 2:], cel[:j - 7], cel
        vagas = resto[0] if resto and re.fullmatch(r"\d{1,4}", resto[0]) else ""
        if len(antes) >= 2:
            unidade, endereco = antes[0], antes[1]
        elif len(antes) == 1:
            unidade = antes[0]
        nome, prereq, carga, formato, turno, horario, dias = campos
        out.append({"nome": nome, "prerequisito": prereq, "carga": f"{int(re.match(r'\d+', carga).group())} horas",
                    "formato": formato, "turno": turno, "horario": horario, "dias": dias,
                    "ini": iso(DATA.match(row[j])), "fim": iso(DATA.match(row[j + 1])), "vagas": vagas,
                    "unidade": unidade_propria(unidade), "endereco": endereco,
                    "cidade": cidade_da_unidade(unidade), "linha": " | ".join(c for c in row if c)[:300]})
    return out


NOME_CORTADO = re.compile(r"\b(de|da|do|das|dos|e|em|para|com|a|o)$", re.I)
PARECE_ENDERECO = re.compile(r"\bCEP\b|\d{5}-?\s?\d{3}|^(rua|av\.?|avenida|estrada|rodovia|travessa|pra[çc]a)\b", re.I)


# Nomes cortados no quadro do edital cujo nome inteiro foi lido no PDF, no Chrome (T18/T29), quando a regra geral de
# completar_nomes não acha um candidato único: (unidade, nome cortado, horas mín., horas máx., nome inteiro).
NOMES_CONFERIDOS = [
    # 5/12/2026: página 39-40 do quadro de ofertas, SENAI Niterói, 6 turmas de 180-182 h (início 05/01 e 15/03/2027)
    ("SENAI Niterói", "Mecânico de", 175, 185, "Mecânico de Manutenção e Instalação de Aparelhos de Climatização e Refrigeração"),
]


def completar_nomes(turmas):
    """Nome cortado no edital (célula com o nome em várias linhas, ex.: «Mecânico de» no SENAI Niterói): se houver no
    mesmo edital um único nome inteiro que comece pelo cortado e tenha a mesma carga horária (± 5 h, porque o edital
    traz 180, 181 e 182 h para a mesma oferta), usa-se esse nome. Sem candidato único, fica como está e a auditoria
    manda a turma para Rever (5/12/2026: nome completo conferido no PDF, no Chrome, regra T29)."""
    def horas(t):
        m = re.match(r"\d+", t.get("carga") or "")
        return int(m.group()) if m else None
    for t in turmas:
        for unidade, cortado, h_min, h_max, inteiro in NOMES_CONFERIDOS:
            h = horas(t)
            if (t["nome"] == cortado and h is not None and h_min <= h <= h_max
                    and chave_simples(t.get("unidade") or "") == chave_simples(unidade)):
                t["nome_no_edital"], t["nome"] = t["nome"], inteiro
    inteiros = {}
    for t in turmas:
        if t["nome"] and not NOME_CORTADO.search(t["nome"]) and horas(t) is not None:
            inteiros.setdefault(t["nome"], set()).add(horas(t))
    for t in turmas:
        if not NOME_CORTADO.search(t["nome"] or "") or horas(t) is None:
            continue
        cands = {n for n, hs in inteiros.items() if n.startswith(t["nome"] + " ") and any(abs(h - horas(t)) <= 5 for h in hs)}
        if len(cands) == 1:
            t["nome_no_edital"], t["nome"] = t["nome"], cands.pop()
    return turmas


def chave_simples(s):
    return re.sub(r"[^a-z0-9]", "", sem_acentos(s))


def auditar(c):
    p = []
    if len(c["nome"]) < 4:
        p.append("a turma não tem nome")
    elif PARECE_ENDERECO.search(c["nome"]) or (c["endereco"] and chave_simples(c["nome"]) == chave_simples(c["endereco"])):
        p.append(f"o nome do curso («{c['nome'][:60]}») parece um endereço")
    elif NOME_CORTADO.search(c["nome"]):
        p.append(f"o nome do curso («{c['nome']}») parece cortado no edital")
    if not c["ini"]:
        p.append("sem data de início")
    elif c["fim"] < c["ini"]:
        p.append(f"a data final ({c['fim']}) é anterior ao início ({c['ini']})")
    if not c["cidade"]:
        p.append(f"não sei a cidade da unidade «{c['unidade']}»")
    elif c["endereco"] and sem_acentos(c["cidade"].split()[-1]) not in sem_acentos(c["endereco"]).replace(" ", "") \
            and sem_acentos(c["cidade"]) not in sem_acentos(c["endereco"]):
        p.append(f"o endereço («{c['endereco'][:60]}») não é de {c['cidade']}")
    if not c["prazo"]:
        p.append("sem prazo de inscrição (o período de inscrições não está no edital)")
    return p


def ler_estado():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def da_firjan(t):
    return re.match(r"https://(www\.)?firjansenai\.com\.br/sites/default/files/", (t.get("Link da turma") or "").strip())


def limpar_repetidas(base):
    """Os PDFs estão em firjansenai.com.br, sem «www»: até 23/12/2026 o filtro só aceitava SITE (com «www»), nenhuma
    turma contava como já existente e cada leitura acrescentava todas de novo (5.031 linhas repetidas; a página de
    Assistente de Operações em Logística mostrava 434 turmas, eram 31). As repetidas saem aqui: fica a mais recente."""
    por_link = {}
    for t in base.tabela(ABA):
        if da_firjan(t):
            por_link.setdefault(t["Link da turma"].strip(), []).append(t)
    repetidas = [t["_linha"] for lst in por_link.values() if len(lst) > 1
                 for t in sorted(lst, key=lambda t: ((t.get("Última verificação") or ""), t["_linha"]))[:-1]]
    if repetidas:
        print(f"Firjan SENAI: {len(repetidas)} turmas repetidas removidas da aba {ABA}.")
        base.remover_linhas(ABA, repetidas)


def main():
    seco = bool(os.environ.get("SECO"))
    base = None if seco else Base()
    if base:
        carregar_config(base)
        garantir_aba(base)
        limpar_repetidas(base)
    hoje = hoje_ceara()
    estado = ler_estado()
    try:
        urls = editais()
    except Exception as e:  # noqa: BLE001
        print(f"Firjan SENAI: a página de editais gratuitos não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if base:
            registar_pendencia(base, f"Firjan SENAI: a página de editais gratuitos não abriu ({type(e).__name__}).",
                               "Se a página abre no seu navegador (sem a VPN).", EDITAIS, origem="firjan_senai.py")
            base.guardar()
        return 0
    edital, info = None, None
    for url in urls:
        try:
            if url not in estado or ("turmas" in estado[url] and estado[url].get("versao") != VERSAO_LEITOR):
                texto, linhas = ler_pdf(baixar(url, timeout=120))
                if not citacao_valida(TITULO_EDITAL, texto):
                    estado[url] = {"outro": True}
                    continue
                m = PERIODO.search(texto)
                estado[url] = {"lido": hoje, "versao": VERSAO_LEITOR, "turmas": turmas_das_tabelas(linhas),
                               "link_ead": (LINK_EAD.findall(texto.replace("\n", "")) or [""])[0].rstrip(".,;)"),
                               "periodo": [f"{m.group(3)}-{m.group(2)}-{m.group(1)}",
                                           f"{m.group(6)}-{m.group(5)}-{m.group(4)}"] if m else [],
                               "regras": {"gratuito": citacao_valida(FRASE_GRATUIDADE, texto),
                                          "renda": citacao_valida(FRASE_RENDA, texto),
                                          "ordem": citacao_valida(FRASE_ORDEM, texto),
                                          "documentos": citacao_valida(FRASE_DOCUMENTOS, texto)}}
        except Exception as e:  # noqa: BLE001
            print(f"  ! {url}: {type(e).__name__}: {e}")
            continue
        if not estado[url].get("outro"):
            edital, info = url, estado[url]
    estado = {u: v for u, v in estado.items() if u in urls}
    if not seco:
        with open(ESTADO, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=1)
    if not edital:
        print("Firjan SENAI: nenhum edital de Qualificação Profissional gratuita na página. Nada alterado.")
        return 0
    regras = info["regras"]
    gratuito, renda, ordem = regras.get("gratuito"), regras.get("renda"), regras.get("ordem")
    insc_ini, insc_fim = (info.get("periodo") or ["", ""])
    turmas, fora = [], 0
    link_ead = info.get("link_ead", "")
    # 30/11/2026 (decisão do responsável): as turmas EaD também entram; as 100% on-line ficam só na página do RJ,
    # com o aviso de que o edital não diz se aceitam alunos de fora do estado
    completar_nomes(info["turmas"])
    so_online = {}
    for c in info["turmas"]:
        so_online[chave(c["nome"])] = so_online.get(chave(c["nome"]), True) and bool(ONLINE.search(c["formato"]))
    for c in info["turmas"]:
        prazo = min(x for x in (c["ini"], insc_fim) if x) if insc_fim and c["ini"] else ""
        if prazo and hoje > prazo:
            situacao = "Encerrada"
        elif insc_ini and hoje < insc_ini:
            situacao = "Por abrir"
        else:
            situacao = "Aberta" if prazo else "Encerrada"
        turmas.append(dict(c, pdf=edital, prazo=prazo, insc_ini=insc_ini, situacao=situacao))
    abertas = [t for t in turmas if t["situacao"] == "Aberta"]
    print(f"Firjan SENAI: edital {edital}; inscrições {insc_ini or '?'} a {insc_fim or '?'}; {len(info['turmas'])} turmas "
          f"no edital ({sum(1 for t in turmas if ONLINE.search(t['formato']))} 100% on-line), {len(abertas)} abertas; "
          f"gratuidade {'conferida' if gratuito else 'NÃO conferida'}; renda {'conferida' if renda else 'não'}; "
          f"ordem de inscrição {'conferida' if ordem else 'não'}.")
    if seco:
        for t in turmas:
            print(f"  {t['nome'][:45]} | {t['unidade']} | {t['cidade']} | {t['carga']} | {t['formato']} | {t['turno']} "
                  f"{t['horario']} | aulas {t['ini']} a {t['fim']} | prazo {t['prazo'] or '?'} | {t['situacao']} | "
                  f"{t['vagas'] or '?'} vagas | {'; '.join(auditar(t)) or 'ok'}")
        return 0
    if not gratuito or not ordem:
        registar_pendencia(base, "Firjan SENAI: a frase de gratuidade ou a de ordem de inscrição não está no edital de "
                                 "Qualificação Profissional; as turmas novas não são publicadas.",
                           "Se saiu um edital novo com outro texto.", edital, origem="firjan_senai.py")

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(EDITAIS)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if da_firjan(t)}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    renomeadas = {}  # link antigo (nome cortado) -> nome inteiro
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    for c in turmas:
        k = chave(c["nome"])
        if k in ocultos:
            continue
        link = f"{c['pdf']}#{slug(c['nome'])[:40]}-{c['ini']}-{slug(c['turno'])}-{slug(c['unidade'])[:30]}"
        if c.get("nome_no_edital"):
            renomeadas[f"{c['pdf']}#{slug(c['nome_no_edital'])[:40]}-{c['ini']}-{slug(c['turno'])}-{slug(c['unidade'])[:30]}"] = c["nome"]
        if link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(c)
        situacao = c["situacao"]
        idade = re.search(r"Idade m[íi]nima de (\d{2})", c["prerequisito"], re.I)
        esc = re.search(r"Escolaridade[^:]*:\s*(.+?)(?:\.\s|$)", c["prerequisito"], re.I)
        online = bool(ONLINE.search(c["formato"]))
        distancia = bool(A_DISTANCIA.search(c["formato"]))
        if online:
            como = (f"Curso 100% on-line, oferecido pelo {c['unidade'] or 'SENAI-RJ'}. O edital não diz se aceita alunos "
                    f"de fora do estado do Rio de Janeiro: confirme antes de se inscrever. ")
        elif re.search(r"50\s*%", c["formato"]):
            como = f"Metade das aulas é pela internet e metade no {c['unidade'] or 'SENAI'}. "
        elif distancia:
            como = f"Curso a distância com 20% das aulas no {c['unidade'] or 'SENAI'}. "
        else:
            como = ""
        if distancia:
            insc = (f"Inscrição pela internet ({link_ead}), por ordem de inscrição, até {br(c['prazo'])} ou até "
                    f"acabarem as vagas." if link_ead else
                    f"Inscrição por ordem de inscrição até {br(c['prazo'])}; veja no edital (item 3) como se inscrever "
                    f"nos cursos a distância.")
        else:
            insc = (f"Inscrição e matrícula presencial no {c['unidade'] or 'SENAI'} ({c['endereco']}), por ordem de "
                    f"inscrição, até {br(c['prazo'])} ou até acabarem as vagas.")
        campos = {
            "Título na fonte": c["nome"], "Unidade na fonte": c["unidade"], "Unidade": "", "Cidade": c["cidade"],
            "Link de matrícula": link_ead if distancia and link_ead else EDITAIS, "Início": c["ini"], "Fim": c["fim"],
            "Horário": " ".join(x for x in (c["turno"], c["horario"]) if x)[:80], "Dias": c["dias"][:200],
            "Carga horária": c["carga"], "Vagas": c["vagas"], "Prazo de inscrição": c["prazo"],
            "Idade mínima": idade.group(1) if idade else "", "Escolaridade": (esc.group(1).strip(" .") if esc else "")[:400],
            "Documentos": DOCUMENTOS if regras.get("documentos") else "",
            "Mais informações": (como + insc + (f" Pré-requisito: {c['prerequisito']}" if c["prerequisito"] else ""))[:900],
            "Local na fonte": c["unidade"] or c["cidade"],
            "Modo de inscrição": "online" if distancia and link_ead else "presencial", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": f"quadro de vagas ({c['pdf']}): «{c['linha']}»"[:900],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (nome, datas, unidade e cidade do edital oficial da Firjan SENAI).",
        }
        ex = existentes.get(link)
        if ex:
            if problemas and ex.get("Estado") == "Publicado":
                campos["Estado"] = "Rever"
                historico.append(registo(ex, "Auditoria", "Rever", campos["Auditoria"]))
            elif not problemas and ex.get("Estado") == "Rever" and not (ex.get("Notas") or "").strip():
                campos["Estado"] = "Publicado"
            alteracoes.append((ex["_linha"], campos))
            estado_final[link] = (ex.get("Curso", ""), situacao, campos.get("Estado", ex.get("Estado")) == "Publicado")
        elif situacao in ("Aberta", "Por abrir"):
            curso = cursos.get(k)
            if not curso:
                novo = {
                    "ID": id_curso(EDITAIS, c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                    "Link": EDITAIS, "Local": "BR-RJ", "Modalidade": "online" if so_online.get(k) else "presencial",
                    "País": "BR",
                    "Região": "Rio de Janeiro", "Cidade": "", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades("", c["nome"]), "Perfis": "todos",
                    "Condição de acesso": ("Oferta da Firjan SENAI para o Rio de Janeiro; o edital não diz se aceita alunos "
                                           "de fora do estado: confirme antes de se inscrever." if so_online.get(k) else ""),
                    "Requisitos": REQUISITO_RENDA if renda else "",
                    "Certificado": "desconhecido", "Inscrições até": "", "Início": "", "Duração": c["carga"],
                    "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                    "Notas": "", "Como me inscrever": "",
                    "Nota da verificação": f"{hoje}: curso criado a partir de uma turma do edital de Qualificação "
                                           f"Profissional gratuita da Firjan SENAI.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Por confirmar",
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({edital})" if gratuito else "",
                        f"renda: «{FRASE_RENDA}» ({edital})" if renda else "",
                        f"ordem de inscrição: «{FRASE_ORDEM}» ({edital})" if ordem else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "",
                                                                "renda" if renda else ""] if x),
                    "Renda máxima": REQUISITO_RENDA if renda else "",
                    "O que falta confirmar": "" if gratuito else "O edital oficial não diz que o curso é gratuito.",
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)

    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            nota = (f"Nome do curso completado (no edital vinha cortado): a turma passou para «{renomeadas[link]}»."
                    if link in renomeadas else "Saiu do edital de Qualificação Profissional da Firjan SENAI.")
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje, "Notas": nota}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)

    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and any(s in ("Aberta", "Por abrir") for s in por_curso.get(str(r.get("ID", "")).strip(), []))
                and "gratuito" in (r.get("Campos comprovados") or "") and ordem)
    nota = (f"{hoje}: publicado automaticamente: turma aberta aprovada na auditoria, gratuidade e ordem de inscrição "
            f"escritas no edital oficial da Firjan SENAI.")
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
        nova = "Aberto" if "Aberta" in sits else "Por confirmar" if "Por abrir" in sits else "Encerrado"
        if nova != (r.get("Situação das inscrições") or ""):
            campos["Situação das inscrições"] = nova
        if sits:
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
    print(f"\nFirjan SENAI: {len(turmas)} turmas; {len(novas)} turmas novas, {len(alteracoes)} atualizadas; "
          f"{len(cursos_novos)} cursos novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
