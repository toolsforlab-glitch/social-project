"""Cursos gratuitos da Escola de Ouro Andreense (Fundo Social de Solidariedade e Prefeitura de Santo André), lidos da
lista pública do portal, sem Claude.

Porquê (2/12/2026): o responsável pediu para cobrir a Grande São Paulo; Santo André (750 mil habitantes) tinha 1 curso
presencial na base. A Escola de Ouro reúne os cursos da prefeitura e dos parceiros (Senai, Senac, Fundo Social de SP,
Sebrae…) em www.escoladeouro.com.br. O portal é montado por JavaScript a partir de uma API pública que abre a partir
do GitHub (sonda de 2/12/2026): https://api.santoandre.sp.gov.br/escolaouro/api/cursos/courses/public?page=N
(10 por página, os mais novos primeiro). Cada curso tem página própria: www.escoladeouro.com.br/course/<slug>.

Regras:
- gratuito: a frase das perguntas frequentes do portal («TODOS os cursos disponíveis no portal são 100% gratuitos»),
  conferida por código no ficheiro JavaScript do próprio portal a cada leitura, e preço 0 na lista; sem a frase, os
  cursos ficam em Novo (uma pessoa decide);
- só cursos com inscrição «ABERTO» e visibilidade «PUBLICO»; o que sai da lista ou deixa de estar aberto fica Encerrado;
- eventos e oficinas de menos de 4 horas ficam fora (regra I11);
- requisitos copiados da lista, sem reescrever (regra do responsável de 25/11); «Ser morador de Santo André» vai para a
  condição de acesso;
- a inscrição é no portal, com aviso de que «é necessário aguardar o contato da administração da Escola de Ouro»: a
  forma de preenchimento das vagas não está escrita.
"""
import datetime
import hashlib
import json
import re
import sys

from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, frase_certificado_gratuito, registar_pendencia, texto_de_html
from comum import baixar
from turmas import hoje_ceara, necessidades

SITE = "https://www.escoladeouro.com.br"
API = "https://api.santoandre.sp.gov.br/escolaouro/api/cursos/courses/public"
ENTIDADE = "Prefeitura de Santo André – Escola de Ouro Andreense (Fundo Social de Solidariedade)"
FRASE_GRATIS = "TODOS os cursos disponíveis no portal são 100% gratuitos"
FRASE_CONTATO = "É necessário aguardar o contato da administração da Escola de Ouro"
FONTE = "escola_ouro"
PAGINAS = 12  # 120 cursos mais novos: os abertos estão sempre no início


def json_de(url):
    return json.loads(baixar(url, timeout=40).decode("utf-8", "replace"))


def texto_do_portal():
    """O texto das perguntas frequentes está no ficheiro JavaScript do portal (a página é montada por JavaScript)."""
    html = baixar(SITE + "/", timeout=40).decode("utf-8", "replace")
    textos = [html]
    for js in re.findall(r'src="(/assets/[^"]+\.js)"', html)[:4]:
        try:
            textos.append(baixar(SITE + js, timeout=60).decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            pass
    texto = "\n".join(textos)
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), texto)


def horas(duracao):
    """«40 horas», «12 Horas», «3 horas 30 minutos» → número de horas (ou None)."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*h", duracao or "", re.I)
    if not m:
        return None
    h = float(m.group(1).replace(",", "."))
    mm = re.search(r"(\d+)\s*min", duracao or "", re.I)
    return h + (int(mm.group(1)) / 60 if mm else 0)


def lista(v):
    if isinstance(v, list):
        return [str(x.get("text") or x.get("descricao") or x.get("value") or "") if isinstance(x, dict) else str(x)
                for x in v if x]
    if isinstance(v, str) and v.strip():
        try:
            return lista(json.loads(v))
        except ValueError:
            return [x.strip() for x in re.split(r"\n|;", v) if x.strip()]
    return []


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    itens = []
    try:
        for p in range(1, PAGINAS + 1):
            r = json_de(f"{API}?page={p}")
            itens += r.get("items") or []
            if not (r.get("pagination") or {}).get("has_next"):
                break
    except Exception as e:  # noqa: BLE001
        if not itens:
            print(f"Escola de Ouro: a lista de cursos não abriu ({type(e).__name__}: {e}). Nada alterado.")
            registar_pendencia(base, f"Escola de Ouro (Santo André): a lista de cursos não abriu ({type(e).__name__}).",
                               "Se o portal abre no seu navegador e mostra cursos.", SITE, origem="escola_ouro.py")
            base.guardar()
            return 0
    try:
        texto = texto_do_portal()
    except Exception:  # noqa: BLE001
        texto = ""
    gratuito = citacao_valida(FRASE_GRATIS, texto)
    contato = citacao_valida(FRASE_CONTATO, texto)
    abertos = {}
    for c in itens:
        if not isinstance(c, dict) or not c.get("ds_slug"):
            continue
        if c.get("st_inscricao") == "ABERTO" and c.get("st_visibilidade", "PUBLICO") == "PUBLICO" and c.get("fl_publicado", 1):
            abertos[f"{SITE}/course/{c['ds_slug']}"] = c
    print(f"Escola de Ouro: {len(itens)} cursos lidos, {len(abertos)} com inscrição aberta; gratuidade "
          f"{'conferida' if gratuito else 'NÃO conferida'} no portal.")
    if not gratuito:
        registar_pendencia(base, "Escola de Ouro (Santo André): a frase da gratuidade não foi achada no portal.",
                           "Se o portal continua a dizer que todos os cursos são gratuitos (perguntas frequentes).", SITE,
                           origem="escola_ouro.py")

    linhas = [r for r in base.tabela("Cursos") if r.get("ID") and (r.get("Link") or "").startswith(SITE + "/course/")]
    por_link = {r["Link"].strip(): r for r in linhas}
    alteracoes, novos, fora = [], [], []
    for link, r in por_link.items():
        if r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        c = abertos.get(link)
        situacao = "Aberto" if c and (not c.get("dt_inicio") or str(c["dt_inicio"])[:10] >= hoje) else "Encerrado"
        campos = {}
        if situacao != r.get("Situação das inscrições"):
            campos["Situação das inscrições"] = situacao
        if c:
            campos["Última verificação"] = hoje
        if campos:
            alteracoes.append((r["_linha"], campos))
    for link, c in abertos.items():
        if link in por_link:
            continue
        titulo = re.sub(r"\s+", " ", str(c.get("ds_titulo") or "")).strip()
        ini, fim = str(c.get("dt_inicio") or "")[:10], str(c.get("dt_fim") or "")[:10]
        if not titulo or (ini and ini < hoje):
            continue
        h = horas(c.get("ds_duracao"))
        # I11 revista (22/12/2026): com menos de 4 horas, só com certificado gratuito escrito na descrição oficial
        frase_cert = (frase_certificado_gratuito(texto_de_html(str(c.get("ds_descricao") or "").encode()))
                      if h is not None and h < 4 else "")
        if h is not None and h < 4 and not frase_cert:
            fora.append(f"{titulo[:50]} ({c.get('ds_duracao')}, menos de 4 horas)")
            continue
        preco = c.get("vl_preco")
        if preco not in (0, "0", "0.00", 0.0, None):
            fora.append(f"{titulo[:50]} (preço {preco})")
            continue
        reqs = lista(c.get("requirements"))
        morador = next((x for x in reqs if re.search(r"morador|resid", x, re.I)), "")
        m_idade = re.search(r"maior de (\d{2}) anos|(\d{2}) anos ou mais|m[íi]nimo (\d{2}) anos", " ".join(reqs), re.I)
        idade = c.get("nr_idade_minima") or (next(g for g in m_idade.groups() if g) if m_idade else "")
        horario = f"{str(c.get('hr_inicio_aula') or '')[:5]} às {str(c.get('hr_fim_aula') or '')[:5]}".strip(" à")
        local = re.sub(r"\s+", " ", str(c.get("ds_local") or "")).strip()
        externo = (c.get("ds_url_inscricao_ext") or "").strip()
        h_txt = f"{int(h) if h == int(h) else h} horas" if h else ""
        evid = [f"gratuito: «{FRASE_GRATIS}» ({SITE}; perguntas frequentes do portal, conferida por código) e preço 0 na lista "
                f"oficial ({API})" if gratuito else "",
                f"data: aulas de {br(ini)} a {br(fim)}, {horario} ({link}; lista oficial {API})" if ini else "",
                f"duração: «{c.get('ds_duracao')}» ({link})" if h_txt else "",
                f"público: «{morador}» ({link})" if morador else "",
                f"idade: «{m_idade.group(0)}» ({link})" if m_idade else "",
                f"certificado: «{frase_cert}» ({link})" if frase_cert else ""]
        comp = [x for x, ok in [("gratuito", gratuito), ("data", bool(ini)), ("duração", bool(h_txt)),
                                ("público", bool(morador)), ("idade", bool(m_idade)), ("certificado", bool(frase_cert))] if ok]
        descricao = re.sub(r"\s+", " ", texto_de_html(str(c.get("ds_descricao") or "").encode()))[:500]
        linha = {
            "ID": "C-" + hashlib.sha1(f"{link}|{titulo.lower()}".encode()).hexdigest()[:8],
            "Estado": "Publicado" if gratuito and not externo else "Novo", "Título": titulo[:200], "Entidade": ENTIDADE,
            "Link": link, "Local": "BR-SP", "Modalidade": "presencial", "País": "BR", "Região": "São Paulo",
            "Cidade": "Santo André", "Descrição": descricao, "Origem da descrição": "Texto da página" if descricao else "",
            "Necessidades": necessidades(c.get("ds_categoria") or "", titulo), "Perfis": "todos",
            "Condição de acesso": morador[:200], "Requisitos": "\n".join(reqs)[:1200], "Idade mínima": str(idade or ""),
            "Certificado": "gratuito" if frase_cert else "desconhecido", "Inscrições até": "", "Início": ini, "Duração": h_txt, "Link verificado": "SIM",
            "Primeiro visto": hoje, "Última verificação": hoje, "Origem": FONTE,
            "Notas": (f"{hoje}: Escola de Ouro Andreense, lido na lista pública do portal (escola_ouro.py; pedido do responsável de "
                      f"2/12/2026: cobrir a Grande São Paulo). Local: {local or '?'}; {horario}; {c.get('ds_horario_info') or ''}."
                      + (f" Inscrição num site externo ({externo}): decide uma pessoa." if externo else "")).strip(),
            "Como me inscrever": ("1. Abra a página do curso no portal da Escola de Ouro e clique em «Inscrever-se Gratuitamente».\n"
                                  "2. Faça o cadastro no portal.\n"
                                  "3. Aguarde o contato da administração da Escola de Ouro para confirmar a vaga.\n"
                                  "4. No primeiro dia de aula, leve o que os requisitos pedem (em geral, cópia do RG, CPF e "
                                  "comprovante de endereço)."),
            **VERIFICACAO_INICIAL,
            "Nota da verificação": (f"{hoje}: publicado automaticamente: curso com inscrição aberta na lista oficial da Escola de "
                                    "Ouro e gratuidade escrita nas perguntas frequentes do portal (conferida por código)."),
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
            "Evidência": " | ".join(x for x in evid if x)[:1500], "Campos comprovados": ", ".join(comp),
            "Página do curso": link, "Destino do link": "curso",
            "O que falta confirmar": ("A página não diz até quando vão as inscrições nem como as vagas são preenchidas"
                                      + (" (diz que «é necessário aguardar o contato da administração da Escola de Ouro»)." if contato else ".")),
            "Matrícula (como o edital diz)": f"«{FRASE_CONTATO}»." if contato else "",
            "Mudança a rever": "TRUE" if externo else "FALSE",
        }
        novos.append(linha)
        print(f"  + {titulo[:70]} | {h_txt} | {local[:30]} | {br(ini)}")
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"Escola de Ouro: {len(novos)} cursos novos ({sum(1 for n in novos if n['Estado'] == 'Publicado')} publicados), "
          f"{len(alteracoes)} atualizados; fora: {len(fora)} ({'; '.join(fora[:5])}).")
    curtos = [f for f in fora if "menos de 4 horas" in f]
    print(f"Escola de Ouro: {len(curtos)} com menos de 4 horas e sem certificado gratuito escrito (I11)"
          + (f": {'; '.join(curtos[:10])}." if curtos else "."))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Escola de Ouro: erro ({type(e).__name__}: {e}).")
        raise
