"""Turmas dos cursos de capacitação dos Colégios Tecnológicos de Goiás (Cotec), lidas do site oficial, sem Claude (5/12/2026).

Porquê: Goiânia e o interior de Goiás tinham poucos cursos no site (regra T27). O Cotec (Governo de Goiás, Secretaria
da Retomada, com o CETT/UFG) tem 16 colégios e o «Cotec Itinerante»; o site https://cotec.go.gov.br («As inscrições
já estão abertas!») mostra, por cidade, os cursos com turmas e a inscrição pela internet.

Como se lê (páginas Next.js, com os dados em JSON no próprio HTML):
- /cidades: lista das cidades com cursos («id», «name», «coursesCount»);
- /cidades/<id>: links /curso/<id> dos cursos da cidade;
- /curso/<id>: o curso («name», «category», «hasEdital», «minAge», «maxAge», «workload») e as turmas («shift»,
  «startTime», «endTime», «weekDays», «startDate», «modality», «cityName», «school»).

Regras:
- entram as capacitações e qualificações presenciais; os técnicos de nível médio (com edital) ficam de fora, porque
  a seleção é pelo histórico escolar ou por notas (E3); as turmas a distância ficam de fora por agora;
- a inscrição é pela internet até ao início da turma (prazo = véspera do início); turma que já começou: «Encerrada»;
- gratuidade conferida a cada leitura na página «Quem somos».
"""
import json
import collections
import re
import sys

from base import DESCRICAO_PAGINA, HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia, texto_de_html, frase_certificado_gratuito
from comum import baixar
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades, registo

SITE = "https://cotec.go.gov.br"
QUEM_SOMOS = SITE + "/institucional/quem-somos"
ENTIDADE = "Colégios Tecnológicos de Goiás (Cotec) – Governo de Goiás"
FRASE_GRATUIDADE = ("São 16 Colégios Tecnológicos, distribuídos em 16 municípios goianos, com oferta de cursos gratuitos "
                    "nas modalidades presencial e a distância.")
_CIDADE = re.compile(r'\{"id":"([0-9a-f-]{36})","name":"([^"]+)","coursesCount":(\d+)\}')
_CURSO = re.compile(r"/curso/([0-9a-f-]{36})")


def pagina(url):
    """HTML com as aspas do JSON do Next.js já sem a barra («\\"» → «"»)."""
    return baixar(url, timeout=60).decode("utf-8", "replace").replace('\\"', '"')


def ler_curso(cid):
    h = pagina(f"{SITE}/curso/{cid}")
    i = h.find('"course":{"id":"')
    if i < 0:
        return None
    dec = json.JSONDecoder()
    try:
        curso, _ = dec.raw_decode(h, i + len('"course":'))
    except ValueError:
        return None
    return curso if isinstance(curso, dict) else None


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def vespera(d):
    import datetime
    return (datetime.date.fromisoformat(d) - datetime.timedelta(days=1)).isoformat()


def titulo_bonito(nome):
    """«CONFEITARIA: BOLOS NATALINOS» → «Confeitaria: bolos natalinos» (o site escreve tudo em maiúsculas)."""
    s = re.sub(r"\s+", " ", nome).strip().lower()
    s = s[:1].upper() + s[1:]
    s = re.sub(r"\b(ead|vant|nr)\b", lambda m: m.group(1).upper(), s)
    return re.sub(r"(:\s*)([a-zà-ú])", lambda m: m.group(1) + m.group(2), s)


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    try:
        texto_qs = texto_de_html(baixar(QUEM_SOMOS, timeout=60))
        cidades = [(m.group(1), m.group(2)) for m in _CIDADE.finditer(pagina(f"{SITE}/cidades"))]
    except Exception as e:  # noqa: BLE001
        print(f"Cotec: o site não abriu ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Cotec (Goiás): o site não abriu ({type(e).__name__}).", "Se o site abre no navegador.",
                           SITE + "/cidades", origem="cotec.py")
        base.guardar()
        return 0
    cidades = list(dict.fromkeys(cidades))
    gratuito = citacao_valida(FRASE_GRATUIDADE, texto_qs)
    ids = []
    for cid, nome in cidades:
        try:
            ids += _CURSO.findall(pagina(f"{SITE}/cidades/{cid}"))
        except Exception as e:  # noqa: BLE001
            print(f"  ! cidade {nome}: não abriu ({type(e).__name__}).")
    ids = list(dict.fromkeys(ids))
    print(f"Cotec: {len(cidades)} cidades, {len(ids)} cursos; gratuidade {'conferida' if gratuito else 'NÃO conferida'}.")
    if not gratuito:
        registar_pendencia(base, "Cotec (Goiás): a frase da gratuidade saiu da página «Quem somos»; as turmas novas não são publicadas.",
                           "Se os cursos continuam gratuitos.", QUEM_SOMOS, origem="cotec.py")
    linhas_cursos = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(SITE + "/curso/")]
    cursos, ocultos = {}, set()
    for r in linhas_cursos:
        if r.get("Estado") == "Oculto":
            ocultos.add(r["Link"].strip())
        else:
            cursos.setdefault(r["Link"].strip(), r["ID"].strip())
    existentes = {t["Link da turma"].strip(): t for t in base.tabela(ABA) if (t.get("Link da turma") or "").startswith(SITE)}
    novas, alteracoes, historico, cursos_novos, vistos, lidos = [], [], [], [], set(), set()
    estado_final = {l: (t.get("Curso", ""), t.get("Situação", ""), t.get("Estado") == "Publicado") for l, t in existentes.items()}
    fora_tecnico, fora_ead, cidade_link = [], 0, {}
    sem_descricao = collections.Counter()
    descricoes = {}  # página do curso -> texto de apresentação da página («siteText»), a descrição do curso (28/12/2026)
    for cid in ids:
        try:
            c = ler_curso(cid)
        except Exception as e:  # noqa: BLE001
            c = None
            print(f"  ! curso {cid}: não abriu ({type(e).__name__}).")
        url = f"{SITE}/curso/{cid}"
        if not c:
            for link in existentes:
                if link.startswith(url):
                    vistos.add(link)  # não se encerram turmas de um curso que não abriu hoje
            continue
        lidos.add(url)
        if url in ocultos:
            continue
        apresentacao = re.sub(r"\s+", " ", texto_de_html(str(c.get("siteText") or "").encode())).strip()
        # texto mais longo do que cabe no cartão: ficam as frases inteiras do começo, tal como a página as escreve
        # (29/12/2026; 37 cursos estavam sem descrição); texto vazio ou muito curto continua de fora
        if len(apresentacao) > 900:
            corte = apresentacao[:900].rfind(". ")
            apresentacao = apresentacao[:corte + 1] if corte >= 120 else ""
            sem_descricao["longa" if apresentacao else "longa sem frase inteira"] += 1
        elif len(apresentacao) < 40:
            sem_descricao["vazia ou curta"] += 1
        if 40 <= len(apresentacao) <= 900:
            descricoes[url] = apresentacao
        nome = titulo_bonito(c.get("name") or "")
        categoria = (c.get("category") or "").upper()
        if c.get("hasEdital") or "TÉCNIC" in categoria or "SUPERIOR" in categoria:
            fora_tecnico.append(nome)
            continue
        carga = str(c.get("workload") or "").strip()
        idade = str(c.get("minAge") or "").strip()
        for t in c.get("classes") or []:
            if str(t.get("modality", "")).lower() != "presencial":
                fora_ead += 1
                continue
            link = f"{url}?cidade={t.get('cityId', '')}#turma-{t.get('id', '')}"
            if link in vistos:
                continue
            vistos.add(link)
            ini = (t.get("startDate") or "")[:10]
            cidade = (t.get("cityName") or "").strip()
            cidade_link[link] = cidade
            aberta = bool(ini) and ini > hoje
            situacao = "Aberta" if aberta else "Encerrada"
            prazo = vespera(ini) if ini else ""
            horario = " ".join(x for x in [t.get("shift") or "", f"{t.get('startTime', '')}–{t.get('endTime', '')}"
                                           if t.get("startTime") else ""] if x)
            escola = (t.get("school") or "").strip()
            problemas = []
            if not ini:
                problemas.append("a turma não tem data de início")
            if not carga:
                problemas.append("o curso não tem carga horária")
            elif carga.isdigit() and int(carga) < 4 and not frase_certificado_gratuito(
                    texto_de_html(str(c.get("description") or c.get("descricao") or "").encode())):
                problemas.append("menos de 4 horas e sem certificado gratuito escrito (I11)")
            campos = {
                "Título na fonte": c.get("name", ""), "Unidade na fonte": f"Cotec {escola}" if escola else "Cotec",
                "Unidade": "", "Cidade": cidade,
                "Link de matrícula": f"{SITE}/inscricao?curso={cid}&cidade={t.get('cityId', '')}",
                "Início": ini, "Fim": "", "Horário": horario, "Dias": t.get("weekDays") or "", "Carga horária": carga,
                "Vagas": "", "Prazo de inscrição": prazo, "Idade mínima": idade, "Escolaridade": "", "Documentos": "",
                "Mais informações": (f"{titulo_bonito(categoria) or 'Curso'} de {carga} horas no Colégio Tecnológico "
                                     f"{escola} ({cidade}). Turno {(t.get('shift') or '—').lower()}, "
                                     f"{t.get('startTime', '')} às {t.get('endTime', '')}, {t.get('weekDays', '')}; "
                                     f"início a {br(ini)}. Inscrição gratuita pela internet no site do Cotec."
                                     + (f" Idade mínima: {idade} anos." if idade else ""))[:1000],
                "Local na fonte": cidade, "Modo de inscrição": "online", "Situação": situacao,
                "Última verificação": hoje, "Falhas seguidas": 0,
                "Evidência": (f"Página do curso no site do Cotec ({url}): «{c.get('name', '')}», {categoria}, "
                              f"{carga} h; turma em {cidade}, {escola}, {t.get('shift', '')} {t.get('startTime', '')}-"
                              f"{t.get('endTime', '')}, {t.get('weekDays', '')}, início {br(ini)}, modalidade "
                              f"{t.get('modality', '')}")[:1500],
                "Auditoria": (f"{hoje}: não passou: " + "; ".join(problemas) + ".") if problemas else
                f"{hoje}: ok (turma presencial com data de início e carga horária na página oficial do curso).",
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
            elif aberta:
                curso = cursos.get(url)
                if not curso:
                    novo = {
                        "ID": id_curso(url, nome), "Estado": "Novo", "Título": nome[:200], "Entidade": ENTIDADE,
                        "Link": url, "Local": "BR-GO", "Modalidade": "presencial", "País": "BR", "Região": "Goiás",
                        "Cidade": "", "Descrição": descricoes.get(url, ""),
                        "Origem da descrição": DESCRICAO_PAGINA if descricoes.get(url) else "",
                        "Necessidades": necessidades("", nome),
                        "Perfis": "todos", "Condição de acesso": "", "Requisitos": f"Idade mínima: {idade} anos" if idade else "",
                        "Certificado": "desconhecido", "Inscrições até": "", "Início": "",
                        "Duração": f"{carga} horas" if carga else "", "Link verificado": "SIM", "Primeiro visto": hoje,
                        "Última verificação": hoje, "Origem": "turmas", "Notas": "",
                        "Como me inscrever": ("1. Abra a página do curso no site do Cotec e veja as turmas da sua cidade.\n"
                                              "2. Clique em «Inscreva-se» e preencha os seus dados.\n"
                                              "3. Vá à primeira aula no Colégio Tecnológico indicado na turma."),
                        "Nota da verificação": f"{hoje}: curso criado a partir das turmas da página oficial do Cotec.",
                        **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                        "Idade mínima": idade,
                        "Evidência": " | ".join(x for x in [
                            f"gratuito: «{FRASE_GRATUIDADE}» ({QUEM_SOMOS})" if gratuito else "",
                            f"duração: «workload: {carga}» ({url})" if carga else "",
                            f"idade: «minAge: {idade}» ({url})" if idade else ""] if x),
                        "Campos comprovados": ", ".join(x for x in ["gratuito" if gratuito else "", "duração" if carga else "",
                                                                    "idade" if idade else ""] if x),
                        "O que falta confirmar": "" if gratuito else "A página oficial não diz que o curso é gratuito.",
                    }
                    cursos_novos.append(novo)
                    curso = cursos[url] = novo["ID"]
                novas.append({"ID": id_turma(link), "Curso": curso, "Estado": "Rever" if problemas else "Publicado",
                              "Link da turma": link, "Primeiro visto": hoje, **campos})
                estado_final[link] = (curso, situacao, not problemas)
            print(f"  {'·' if ex else ('+' if aberta else '-')} {nome[:45]} | {cidade} | início {ini} | {situacao}"
                  + (f" | AUDITORIA: {'; '.join(problemas)}" if problemas else ""))
    if fora_tecnico:
        print(f"Cotec: fora (técnicos com edital, seleção por histórico ou notas, E3): {'; '.join(sorted(set(fora_tecnico)))}.")
    print(f"Cotec: descrições: {len(descricoes)} lidas; casos à parte: {dict(sem_descricao)}.")
    if fora_ead:
        print(f"Cotec: {fora_ead} turmas a distância ficaram de fora.")
    listados = {f"{SITE}/curso/{i}" for i in ids}
    for link, t in existentes.items():
        url_curso = link.split("?")[0].split("#")[0]
        saiu = url_curso in lidos or (ids and url_curso not in listados)
        if link not in vistos and saiu and t.get("Situação") != "Encerrada":
            alteracoes.append((t["_linha"], {"Situação": "Encerrada", "Última verificação": hoje,
                                             "Notas": "Saiu da lista de turmas do Cotec."}))
            estado_final[link] = (t.get("Curso", ""), "Encerrada", False)
    por_curso = {}
    for curso, sit, visivel in estado_final.values():
        if visivel:
            por_curso.setdefault(curso, []).append(sit)

    def pode_publicar(r):
        return (r.get("Estado") == "Novo" and r.get("Origem") == "turmas"
                and "Aberta" in por_curso.get(str(r.get("ID", "")).strip(), [])
                and "gratuito" in (r.get("Campos comprovados") or ""))
    nota = f"{hoje}: publicado automaticamente: turma presencial aberta aprovada na auditoria e gratuidade escrita na página oficial do Cotec."
    # cidades do curso: as das turmas abertas e visíveis
    abertas_por_curso = {}
    for link, (curso, sit, visivel) in estado_final.items():
        if visivel and sit == "Aberta" and cidade_link.get(link):
            abertas_por_curso.setdefault(curso, set()).add(cidade_link[link])
    for n in cursos_novos:
        n["Cidade"] = ", ".join(sorted(abertas_por_curso.get(n["ID"], set())))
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
            cid = ", ".join(sorted(abertas_por_curso.get(r["ID"].strip(), set())))
            if cid and cid != (r.get("Cidade") or ""):
                campos["Cidade"] = cid
        # curso já na base sem descrição: entra o texto de apresentação da página do curso (28/12/2026)
        apresentacao = descricoes.get((r.get("Link") or "").strip())
        if apresentacao and not (r.get("Descrição") or "").strip():
            campos.update({"Descrição": apresentacao, "Origem da descrição": DESCRICAO_PAGINA})
        if campos:
            alteracoes_cursos.append((r["_linha"], campos))
    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novas)
    base.atualizar("Cursos", alteracoes_cursos)
    base.acrescentar("Cursos", cursos_novos)
    if historico and HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    print(f"\nCotec: {len(novas)} turmas novas, {len(alteracoes)} atualizadas; {len(cursos_novos)} cursos novos "
          f"({sum(1 for n in cursos_novos if n['Estado'] == 'Publicado')} publicados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
