"""Turmas do Programa Senac de Gratuidade no Amazonas, lidas da consulta de vagas oficial, sem Claude (29/11/2026).

A página https://am.senac.br/programa-senac-de-gratuidade/consulta-de-vaga/?situacao=aberto lista as publicações de
abertura de vagas do PSG («N.402.2026. Senac Tefé. Inscrições abertas»), umas 130 de cada vez, em páginas de 30. Cada
publicação tem um PDF com o cronograma (Anexo I: inscrições, lista de aprovados, matrícula, local) e o quadro de vagas
(Anexo II: município, curso, pré-requisitos, carga horária, início, término, horário, vagas, documentos). As
inscrições duram um a cinco dias, por isso o leitor corre todos os dias. Abre a partir do GitHub (sonda de 29/11).

Regras:
- situação pelas datas do cronograma: «Por abrir» antes do primeiro dia das inscrições; Aberta até ao último; depois
  Encerrada; turma que sai da lista de abertas fica Encerrada;
- turmas de parceria exclusiva com uma empresa ou instituição («PARCERIA EXCLUSIVA», «parceria» no nome da publicação)
  não entram: não são abertas ao público;
- gratuidade: frase do Edital 001/2026 do PSG do Senac Amazonas («As vagas gratuitas descritas no anexo II deste
  Edital…»), e renda: frase da página do PSG, as duas conferidas por código a cada leitura (o nome do programa não
  chega, regra de 20/11/2026);
- pré-requisitos copiados do quadro de vagas, tal como estão escritos;
- AUDITORIA antes de publicar: nome, prazo, início, cidade e datas coerentes.
Os PDFs já lidos ficam em estado/senac_am_vagas.json (estado/senac_am.json é do senac_ma.py), para não os descarregar outra vez.
"""
import datetime
import html as _html
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, sim, texto_de_html
from comum import baixar, caminho
from turmas import ABA, chave, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://am.senac.br"
LISTA = SITE + "/programa-senac-de-gratuidade/consulta-de-vaga/"
ABERTAS = LISTA + "{pagina}?ordem_ano=desc&situacao=aberto"
PAGINA_PSG = SITE + "/programa-senac-de-gratuidade/"
EDITAL = SITE + "/wp-content/uploads/2026/01/EDITAL-001_2026_Programa-Senac-de-Gratuidade_PSG_Senac-Amazonas.doc.pdf"
ENTIDADE = "Senac Amazonas (Programa Senac de Gratuidade)"
FRASE_GRATUIDADE = "As vagas gratuitas descritas no anexo II deste Edital"
FRASE_RENDA = ("tem por objetivo garantir o acesso à educação profissional de qualidade para pessoas cuja renda "
               "familiar mensal per capita não ultrapasse dois salários mínimos")
REQUISITO_RENDA = "Renda familiar de até 2 salários mínimos por pessoa"
EXCLUSIVA = re.compile(r"parceria\s+exclusiva|turma\s+fechada|capta[çc][ãa]o\s+de\s+alunos", re.I)
DATA = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
LINHA_TURMA = re.compile(r"(?<![\d/])(\d{1,4})\s*h?\s+(\d{2}/\d{2}/\d{4})\s+(\d{2}/\d{2}/\d{4})(.*)$")
ESTADO = caminho("estado", "senac_am_vagas.json")
ROTULOS = re.compile(r"^(•|-|Pr[ée]-?requisitos|P[úu]blico|Dias de aula|Idade|Escolaridade|Requisito|Turno|Hor[áa]rio|"
                     r"Munic[íi]pio|Curso\b|Carga|Hor[áa]ria|Original|Documentos|\(para)", re.I)


def limpo(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or "")).replace("\xa0", " ")).strip()


def iso(m):
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else ""


def sem_acentos(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in n if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", sem_acentos(s)).strip("-")[:60]


def nome_proprio(s):
    """«MODELAGEM E HENNA PARA SOBRANCELHAS» → «Modelagem e henna para sobrancelhas»; nomes já escritos com
    maiúsculas e minúsculas ficam como estão."""
    s = re.sub(r"\s+", " ", s).strip(" -–:")
    if s.upper() != s:
        return s
    return s[:1] + s[1:].lower()


def cidade_propria(s):
    pequenas = {"da", "de", "do", "das", "dos", "e"}
    return " ".join(w if w in pequenas else w.capitalize() for w in s.lower().split())


def texto_pdf(dados):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(dados)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, check=True).stdout.decode(
            "utf-8", "replace")


def publicacoes_abertas():
    """[link da publicação] das páginas com a etiqueta «Aberto»."""
    out = []
    for n in range(1, 15):
        pag = baixar(ABERTAS.format(pagina=f"page/{n}/" if n > 1 else ""), timeout=60).decode("utf-8", "replace")
        achados = re.findall(r'href="(https://am\.senac\.br/consulta-de-vaga/n-[^"]+)"', pag)
        if not achados:
            break
        out += achados
    return list(dict.fromkeys(out))


def periodo_inscricao(anexo1, nome):
    """(início, fim) das inscrições: as datas do cronograma antes de «Divulgação». Quando o cronograma separa as
    inscrições por curso («Inscrições e matrículas para os cursos: A, B»), ficam as datas do bloco que nomeia o curso."""
    corte = re.split(r"Divulga[çc][ãa]o|Lista\s+Final|Resultado", anexo1, 1)[0]
    blocos = re.split(r"Inscri[çc][õo]es\s+e\s+matr[íi]culas\s+para\s+o?s?\s*cursos?\s*:?", corte, flags=re.I)
    if len(blocos) > 2:
        alvo = sem_acentos(nome)
        for b in blocos[1:]:
            if alvo and alvo[:25] in sem_acentos(re.sub(r"\s+", " ", b)):
                corte = b
                break
        else:
            return "", ""
    datas = [iso(m) for m in DATA.finditer(corte)]
    if not datas:
        return "", ""
    return datas[0], datas[1] if len(datas) > 1 else datas[0]


def turmas_do_pdf(texto, slug_pub):
    """[turma] do quadro de vagas (Anexo II)."""
    i = texto.find("ANEXO II")
    anexo1, quadro = (texto[:i], texto[i:]) if i >= 0 else (texto, "")
    linhas = quadro.splitlines()
    pre = [k for k, l in enumerate(linhas) if re.match(r"\s*Pr[ée]-?requisitos", l)]
    if not pre:
        return []
    col = min(len(linhas[k]) - len(linhas[k].lstrip()) for k in pre)
    cab = next((l for l in linhas if "Carga" in l), "")
    col_fim = cab.find("Carga") - 1 if "Carga" in cab else 70
    curso_col = lambda l: l[max(col - 2, 0):col_fim].strip()
    cidade = ""
    inicio_tab = next((k for k, l in enumerate(linhas) if re.search(r"Munic[íi]pio", l)), 0)
    for l in linhas[inicio_tab + 1:]:
        esq = re.sub(r"\s*[-–/]\s*AM\b.*$", "", l[:max(col - 2, 0)].strip(), flags=re.I)
        esq = re.sub(r"^MANAUS\b.*", "MANAUS", esq)
        if (esq and esq.upper() == esq and len(esq) >= 3 and re.search(r"[A-Z]", esq) and ":" not in esq
                and not re.match(r"(SENAC|CARRETA|UNIDADE|CEP|MUNIC|ANEXO|QUADRO|CURSO)", esq)):
            cidade = cidade_propria(esq)
            break
    if not cidade:
        m = re.search(r"senac-([a-z-]+?)-(?:centro|cidade-nova|cei|cth|carreta|inscricoes)", slug_pub)
        cidade = cidade_propria(m.group(1).replace("-", " ")) if m else ""
        cidade = "Manaus" if cidade.startswith("Manaus") else cidade
        cidade = {"Tefe": "Tefé", "Maues": "Maués", "Humaita": "Humaitá"}.get(cidade, cidade)
    unidade = re.search(r"SENAC\s+[A-ZÀ-Ú][A-ZÀ-Ú ]{2,30}", anexo1)
    modo = "online" if re.search(r"TURMAS?\s+(?:EAD|ON-?LINE|REMOTAS?)", texto[:1500], re.I) else "presencial"
    out = []
    for n, k in enumerate(pre):
        nome = []
        j = k - 1
        while j >= 0 and len(nome) < 3:
            t = curso_col(linhas[j])
            if not t:
                if nome:
                    # nome em duas linhas separadas por uma linha em branco: continua se a linha de cima acaba
                    # numa palavra de ligação («Biossegurança em Farmácias e» / «Drogarias»)
                    acima = next((curso_col(linhas[x]) for x in range(j - 1, max(j - 3, -1), -1) if curso_col(linhas[x])), "")
                    if not re.search(r"\b(e|de|da|do|das|dos|em|para|com|ao|à|no|na|a|o)$", acima, re.I):
                        break
                j -= 1
                continue
            if (ROTULOS.match(t) or t.endswith((".", ";", ",")) or t[:1].islower()
                    or REQUISITO_SOLTO.search(t)):
                break
            nome.insert(0, t)
            j -= 1
        fim_bloco = (pre[n + 1] - 3) if n + 1 < len(pre) else len(linhas)
        linha_turma, idx = None, None
        for j in range(k, min(fim_bloco + 3, len(linhas))):
            m = LINHA_TURMA.search(linhas[j])
            if m:
                linha_turma, idx = m, j
                break
        if not nome or not linha_turma:
            continue
        resto = linha_turma.group(4)
        partes = [p for p in re.split(r"\s{2,}", resto.strip()) if p]
        horario = partes[0] if partes and not re.fullmatch(r"\d{1,3}", partes[0]) else ""
        vagas = next((p for p in partes[1:] if re.fullmatch(r"\d{1,3}", p)), "")
        if not vagas:
            for j in (idx + 1, idx - 1):
                if 0 <= j < len(linhas):
                    v = re.findall(r"(?<![\d/:h])\b(\d{1,3})\b(?![\d/:h])", linhas[j][col_fim:col_fim + 110])
                    if v:
                        vagas = v[0]
                        break
        bloco = " ".join(curso_col(l) for l in linhas[k:max(fim_bloco, idx + 1)] if curso_col(l))
        bloco = re.sub(r"\s+", " ", bloco)
        idade = re.search(r"Idade m[íi]nima:?\s*(\d{2})", bloco, re.I)
        esc = re.search(r"Escolaridade:?\s*(.+?)(?:\s*•|\s*P[úu]blico|\s*Dias de aula|\s*Requisito|$)", bloco, re.I)
        req_esp = re.search(r"Requisito espec[íi]fico:?\s*(.+?)(?:\s*•|\s*P[úu]blico|\s*Dias de aula|$)", bloco, re.I)
        dias = re.search(r"Dias de aula:?\s*(.+?)(?:\.|$)", bloco, re.I)
        titulo = limpar_nome(" ".join(nome), cidade)
        if not titulo:
            continue
        # a segunda turma do mesmo curso às vezes só deixa ver a última linha do nome («Drogarias»)
        if out and " " not in titulo and sem_acentos(out[-1]["nome"]).endswith(sem_acentos(titulo)):
            titulo = out[-1]["nome"]
        ins_ini, ins_fim = periodo_inscricao(anexo1, titulo)
        ini_aulas = iso(DATA.match(linha_turma.group(2)))
        if ins_fim and ini_aulas and ins_fim > ini_aulas:
            ins_fim = ini_aulas  # inscrição que continua depois do início: só conta até ao primeiro dia de aula
        out.append({
            "nome": titulo, "cidade": cidade, "unidade": cidade_propria(unidade.group(0)) if unidade else "",
            "carga": f"{linha_turma.group(1)} horas", "ini": iso(DATA.match(linha_turma.group(2))),
            "fim": iso(DATA.match(linha_turma.group(3))), "horario": horario[:80], "vagas": vagas,
            "idade": idade.group(1) if idade else "", "escolaridade": esc.group(1).strip(" .;") if esc else "",
            "requisito": req_esp.group(1).strip(" .;") if req_esp else "", "dias": dias.group(1).strip() if dias else "",
            "insc_ini": ins_ini, "prazo": ins_fim, "modo": modo, "texto": bloco[:500],
            "linha": re.sub(r"\s+", " ", linhas[idx]).strip()[:300]})
    return out


REQUISITO_SOLTO = re.compile(r"Ensino\s+(?:M[ée]dio|Fundamental)|anos\s+completos|\bcompleto\b|cursando", re.I)


def limpar_nome(s, cidade):
    """Tira do nome o que não é nome: a cidade da coluna ao lado, «-AM», observações entre parênteses no começo
    («(aulas de segunda a sexta)»), e «Educação Flexível» (o formato da oferta)."""
    s = re.sub(r"\s+", " ", s).strip()
    m = re.match(rf"^\W*{re.escape(cidade)}(?:\s*[-–/]\s*AM\b)?\W*", s, re.I) if cidade else None
    if m:
        s = s[m.end():]
    s = re.sub(r"^\s*\([^)]*\)\s*", "", s)
    s = re.sub(r"^Educa[çc][ãa]o\s+Flex[íi]vel\s*", "", s, flags=re.I)
    s = s.strip(" -–:")
    if len(s) < 4 or (cidade and sem_acentos(s) == sem_acentos(cidade)):
        return ""
    return nome_proprio(s)


def auditar(c):
    p = []
    if not c["nome"]:
        p.append("a turma não tem nome")
    if not c["prazo"]:
        p.append("sem prazo de inscrição")
    if not c["ini"]:
        p.append("sem data de início")
    elif c["fim"] and c["fim"] < c["ini"]:
        p.append(f"a data final ({c['fim']}) é anterior ao início ({c['ini']})")
    if c["insc_ini"] and c["prazo"] and c["prazo"] < c["insc_ini"]:
        p.append("o fim das inscrições é antes do início")
    if not c["cidade"]:
        p.append("a turma não indica a cidade")
    return p


def ler_estado():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    seco = bool(os.environ.get("SECO"))
    base = None if seco else Base()
    if base:
        carregar_config(base)
        garantir_aba(base)
    hoje = hoje_ceara()
    try:
        publicacoes = publicacoes_abertas()
        texto_psg = texto_de_html(baixar(PAGINA_PSG, timeout=60))
        texto_edital = re.sub(r"\s+", " ", texto_pdf(baixar(EDITAL, timeout=60)))
    except Exception as e:  # noqa: BLE001
        print(f"Senac Amazonas: a consulta de vagas ou o edital do PSG não abriu ({type(e).__name__}: {e}). Nada alterado.")
        if base:
            registar_pendencia(base, f"Senac Amazonas (PSG): a consulta de vagas ou o edital não abriu ({type(e).__name__}).",
                               "Se a página abre no seu navegador.", LISTA, origem="senac_am.py")
            base.guardar()
        return 0
    gratuito = citacao_valida(FRASE_GRATUIDADE, texto_edital)
    renda = citacao_valida(FRASE_RENDA, texto_psg)
    estado = ler_estado()
    lidas, fora = [], 0
    for url in publicacoes:
        if "parceria" in url:
            fora += 1
            continue
        try:
            if url in estado:
                pdf_url, turmas_lidas = estado[url]["pdf"], estado[url]["turmas"]
            else:
                pag = baixar(url, timeout=60).decode("utf-8", "replace")
                m = re.search(r'href="([^"]+\.pdf)"', pag)
                if not m:
                    print(f"  ! {url}: sem PDF")
                    continue
                pdf_url = _html.unescape(m.group(1))
                texto = texto_pdf(baixar(pdf_url, timeout=60))
                if EXCLUSIVA.search(texto):
                    estado[url] = {"pdf": pdf_url, "turmas": [], "exclusiva": True}
                    fora += 1
                    continue
                turmas_lidas = turmas_do_pdf(texto, url.rsplit("/", 2)[-2])
                estado[url] = {"pdf": pdf_url, "turmas": turmas_lidas, "lido": hoje}
        except Exception as e:  # noqa: BLE001
            print(f"  ! {url}: {type(e).__name__}: {e}")
            continue
        for c in turmas_lidas:
            lidas.append(dict(c, url=url, pdf=pdf_url))
    # o estado só guarda as publicações que ainda estão na lista de abertas
    estado = {u: v for u, v in estado.items() if u in publicacoes}
    if not seco:
        with open(ESTADO, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=1)
    for c in lidas:
        if c["prazo"] and hoje > c["prazo"]:
            c["situacao"] = "Encerrada"
        elif c["insc_ini"] and hoje < c["insc_ini"]:
            c["situacao"] = "Por abrir"
        else:
            c["situacao"] = "Aberta" if c["prazo"] else "Encerrada"
    print(f"Senac Amazonas: {len(publicacoes)} publicações abertas ({fora} de parceria exclusiva, fora); {len(lidas)} turmas "
          f"lidas; gratuidade {'conferida' if gratuito else 'NÃO conferida'}; renda {'conferida' if renda else 'não'}.")
    if seco:
        for c in lidas:
            print(f"  {c['nome'][:45]} | {c['cidade']} | {c['carga']} | aulas {c['ini']} a {c['fim']} | inscrições "
                  f"{c['insc_ini']} a {c['prazo']} | {c['situacao']} | {c['vagas'] or '?'} vagas | idade {c['idade'] or '-'} "
                  f"| {'; '.join(auditar(c)) or 'ok'}")
        return 0
    if not gratuito:
        registar_pendencia(base, "Senac Amazonas (PSG): a frase de gratuidade saiu do Edital 001/2026; as turmas novas não "
                                 "são publicadas.", "Se o PSG continua gratuito e se há um edital novo para 2027.",
                           EDITAL, origem="senac_am.py")

    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(LISTA)]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(chave(r.get("Título", "")))
        else:
            cursos.setdefault(chave(r.get("Título", "")), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA)
                  if (t.get("Link da turma") or "").startswith(SITE + "/consulta-de-vaga/")}
    novas, alteracoes, historico, cursos_novos, vistos = [], [], [], [], set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    for c in lidas:
        k = chave(c["nome"])
        if not c["nome"] or k in ocultos:
            continue
        link = f"{c['url']}#{slug(c['nome'])[:50]}-{c['ini']}"
        if link in vistos:
            continue
        vistos.add(link)
        problemas = auditar(c)
        situacao = c["situacao"]
        reqs = "; ".join(x for x in [f"Idade mínima: {c['idade']} anos" if c["idade"] else "",
                                      f"Escolaridade: {c['escolaridade']}" if c["escolaridade"] else "",
                                      c["requisito"]] if x)
        campos = {
            "Título na fonte": c["nome"], "Unidade na fonte": c["unidade"], "Unidade": "", "Cidade": c["cidade"],
            "Link de matrícula": c["url"], "Início": c["ini"], "Fim": c["fim"], "Horário": c["horario"],
            "Dias": c["dias"][:200], "Carga horária": c["carga"], "Vagas": c["vagas"], "Prazo de inscrição": c["prazo"],
            "Idade mínima": c["idade"], "Escolaridade": c["escolaridade"][:400], "Documentos": "",
            "Mais informações": (f"Inscrições de {br(c['insc_ini'])} a {br(c['prazo'])}"
                                 + (f", presencialmente no {c['unidade']}" if c["unidade"] and c["modo"] == "presencial" else "")
                                 + "; depois sai a lista de aprovados e a matrícula, conforme o cronograma da publicação."
                                 + (f" Requisito: {c['requisito']}." if c["requisito"] else "")),
            "Local na fonte": c["unidade"] or c["cidade"], "Modo de inscrição": "presencial", "Situação": situacao,
            "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": f"quadro de vagas ({c['pdf']}): «{c['linha']}» | pré-requisitos: «{c['texto'][:300]}»"[:900],
            "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
            f"{hoje}: ok (nome, prazo, datas e cidade da publicação oficial do PSG do Senac Amazonas).",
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
                    "ID": id_curso(LISTA, c["nome"]), "Estado": "Novo", "Título": c["nome"][:200], "Entidade": ENTIDADE,
                    "Link": LISTA, "Local": "BR-AM", "Modalidade": "online" if c["modo"] == "online" else "presencial",
                    "País": "BR", "Região": "Amazonas", "Cidade": "", "Descrição": "", "Origem da descrição": "",
                    "Necessidades": necessidades("", c["nome"]), "Perfis": "todos", "Condição de acesso": "",
                    "Requisitos": "; ".join(x for x in [reqs, REQUISITO_RENDA if renda else ""] if x)[:500],
                    "Certificado": "desconhecido", "Inscrições até": "", "Início": "", "Duração": c["carga"],
                    "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                    "Notas": "", "Como me inscrever": "",
                    "Nota da verificação": f"{hoje}: curso criado a partir de uma turma da consulta de vagas do PSG do Senac Amazonas.",
                    **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto" if situacao == "Aberta" else "Por confirmar",
                    "Verificar automaticamente": "FALSE",
                    "Evidência": " | ".join(x for x in [
                        f"gratuito: «{FRASE_GRATUIDADE}» ({EDITAL})" if gratuito else "",
                        f"renda: «{FRASE_RENDA}» ({PAGINA_PSG})" if renda else ""] if x),
                    "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "renda" if renda else ""] if x),
                    "Renda máxima": REQUISITO_RENDA if renda else "",
                    "O que falta confirmar": "" if gratuito else "O edital oficial não diz que o curso é gratuito.",
                }
                cursos_novos.append(novo)
                curso = cursos[k] = novo["ID"]
            novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                          "Link da turma": link, "Primeiro visto": hoje, **campos})
            estado_final[link] = (curso, situacao, not problemas)
        print(f"  {'·' if ex else '+'} {c['nome'][:45]} | {c['cidade']} | inscrições {c['insc_ini']} a {c['prazo'] or '?'} "
              f"| {situacao}" + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))

    for link, t in existentes.items():
        if link not in vistos and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu das publicações abertas do PSG do Senac Amazonas."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)

    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas" and not sim(r.get("Mudança a rever"))
                and any(s in ("Aberta", "Por abrir") for s in por_curso.get(str(r.get("ID", "")).strip(), []))
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = (f"{hoje}: publicado automaticamente: turma aberta (ou por abrir) aprovada na auditoria e gratuidade escrita "
            f"no edital oficial do PSG do Senac Amazonas.")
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
    print(f"\nSenac Amazonas: {len(lidas)} turmas lidas; {len(novas)} turmas novas, {len(alteracoes)} atualizadas; "
          f"{len(cursos_novos)} cursos novos ({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
