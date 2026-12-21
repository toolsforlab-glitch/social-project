"""Cursos do Programa Autonomia e Renda Petrobras, sem Claude (19/12/2026).

Pedido do responsável (19/12/2026, depois da ronda de programas que pagam ajuda a quem faz o curso): o programa abre
editais ao longo do ano com o SENAI, a Firjan SESI e os institutos federais (pela FAIFSul), em vários estados, com
cursos gratuitos de qualificação, bolsa-auxílio mensal e auxílio-alimentação, e escolha por sorteio. Até aqui os
cursos entravam à mão (3 a 19/12/2026).

Fonte: o site https://www.autonomiaerenda.com.br/editais é montado no navegador, mas lê uma lista pública em JSON:
  https://crud.autonomiaerenda.com.br/api/notices
Cada edital traz o número, as datas de inscrição, a página de inscrição, os documentos (o PDF do edital primeiro) e os
cursos (nome, cidade, turno).

Regras:
- um curso por linha, por cidade (M8); entra quando as inscrições estão abertas, ou como «Por abrir» quando abrem nos
  próximos 60 dias (M5);
- gratuidade, sorteio, idade, renda e ajuda: frases do PDF do edital, copiadas tal como estão (texto do PDF; se o PDF
  for imagem, OCR, marcado na Evidência). Sem a frase de gratuidade ou sem a do sorteio, o curso entra em «Rever»;
- edital com prova, entrevista ou análise de currículo fica fora (E3) e abre uma pendência;
- os cursos que já estão na planilha (os 3 criados à mão a 9/12/2026) não se repetem: o mesmo curso na mesma cidade,
  com o link de um documento do edital ou a página de inscrição, conta como o mesmo;
- quando o edital fecha as inscrições, as linhas desta origem passam a «Encerrado».
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

import ajuda
from base import VERIFICACAO_INICIAL, Base, carregar_config, exige_prova, frase_de_gratuidade, registar_pendencia
from comum import baixar
from turmas import hoje_ceara

API = "https://crud.autonomiaerenda.com.br/api/notices"
SITE = "https://www.autonomiaerenda.com.br/editais"
ORIGEM = "autonomia_renda"
PROGRAMA = "Programa Autonomia e Renda Petrobras"
DIAS_POR_ABRIR = 60
AQUI = os.path.dirname(os.path.abspath(__file__))
DIAGNOSTICO = os.path.join(AQUI, "..", "estado", "autonomia_renda_diagnostico")
MARCA_OCR = "(OCR do PDF)"

ESTADOS = {"Acre": "AC", "Alagoas": "AL", "Amapá": "AP", "Amazonas": "AM", "Bahia": "BA", "Ceará": "CE",
           "Distrito Federal": "DF", "Espírito Santo": "ES", "Goiás": "GO", "Maranhão": "MA", "Mato Grosso": "MT",
           "Mato Grosso do Sul": "MS", "Minas Gerais": "MG", "Pará": "PA", "Paraíba": "PB", "Paraná": "PR",
           "Pernambuco": "PE", "Piauí": "PI", "Rio de Janeiro": "RJ", "Rio Grande do Norte": "RN",
           "Rio Grande do Sul": "RS", "Rondônia": "RO", "Roraima": "RR", "Santa Catarina": "SC", "São Paulo": "SP",
           "Sergipe": "SE", "Tocantins": "TO"}
NOME_UF = {v: k for k, v in ESTADOS.items()}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def municipios():
    with open(os.path.join(AQUI, "..", "conteudo", "municipios.json"), encoding="utf-8") as f:
        return json.load(f)["municipios"]


def uf_da_cidade(cidade, titulo, muni):
    """UF da cidade: pelo nome do estado no título do edital (editais da Firjan) ou, senão, pela cidade, se o nome
    só existe num estado."""
    alvo = norm(cidade)
    ufs = [uf for uf, cid in muni.items() if any(norm(c) == alvo for c in cid)]
    no_titulo = [uf for nome, uf in sorted(ESTADOS.items(), key=lambda x: -len(x[0])) if norm(nome) in norm(titulo)]
    for uf in no_titulo:
        if uf in ufs:
            return uf
    return ufs[0] if len(ufs) == 1 else ""


def texto_pdf(dados):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(dados)
        f.flush()
        try:
            return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, check=True,
                                  timeout=120).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            pass
    try:  # sem o pdftotext: o pypdf (já instalado), sem manter as colunas
        import io
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(dados)).pages)
    except Exception:  # noqa: BLE001
        return ""


def texto_ocr(dados, max_paginas=14):
    with tempfile.TemporaryDirectory() as pasta:
        origem = os.path.join(pasta, "e.pdf")
        with open(origem, "wb") as f:
            f.write(dados)
        try:
            subprocess.run(["pdftoppm", "-r", "250", "-png", "-l", str(max_paginas), origem, os.path.join(pasta, "p")],
                           capture_output=True, timeout=240, check=True)
            partes = []
            for img in sorted(x for x in os.listdir(pasta) if x.endswith(".png")):
                r = subprocess.run(["tesseract", os.path.join(pasta, img), "-", "-l", "por", "--psm", "4"],
                                   capture_output=True, timeout=120)
                partes.append(r.stdout.decode("utf-8", "replace"))
            return "\n".join(partes)
        except (OSError, subprocess.SubprocessError):
            return ""


_cache = {}


def ler_edital(url):
    """(texto, por_ocr) do PDF do edital; o OCR só entra quando o PDF quase não tem texto ou não fala de gratuidade."""
    if url in _cache:
        return _cache[url]
    dados = baixar(url, timeout=90)
    texto, ocr = texto_pdf(dados), False
    if os.path.exists(DIAGNOSTICO):
        print(f"  [diag] {url} -> {len(dados)} bytes, início {dados[:12]!r}, texto {len(texto)} car.")
    if len(texto.strip()) < 3000 or not re.search(r"gratuit", texto, re.I):
        alt = texto_ocr(dados)
        if len(alt.strip()) > len(texto.strip()) or (re.search(r"gratuit", alt, re.I) and not re.search(r"gratuit", texto, re.I)):
            texto, ocr = alt, True
    _cache[url] = (texto, ocr)
    return texto, ocr


def frases(texto):
    """As frases do texto corrido (o PDF parte as frases em linhas)."""
    corrido = re.sub(r"[ \t]+", " ", re.sub(r"-\n(?=[a-zà-ú])", "", texto or ""))
    corrido = re.sub(r"\n(?!\s*(?:\d+(?:\.\d+)*\.?\s|[a-z]\)|[IVX]+\s*[-–.]))", " ", corrido)
    return [re.sub(r"\s+", " ", f).strip() for f in re.split(r"(?<=[.;:])\s+|\n", corrido) if f.strip()]


def achar(fs, padrao, maximo=300, minimo=0):
    rx = re.compile(padrao, re.I)
    for f in fs:
        if rx.search(f) and minimo <= len(f) <= maximo:
            return f
    for f in fs:  # frase longa: só o trecho à volta
        m = rx.search(f)
        if m:
            return f[max(0, m.start() - 120):m.end() + 160].strip()
    return ""


def data_br(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return ""


def duracao(texto, curso):
    """Carga horária do curso, pela linha da tabela do edital que tem o nome do curso e «NNNh» ou «NNN horas»."""
    alvo = norm(curso)
    for linha in (texto or "").splitlines():
        if alvo and alvo in norm(linha):
            m = re.search(r"\b(\d{2,4})\s*(?:h\b|horas)", linha, re.I)
            if m:
                return f"{m.group(1)} horas", re.sub(r"\s+", " ", linha).strip()[:200]
    return "", ""


def executor(n):
    ed = n.get("editalNumber") or ""
    m = re.search(r"FAIFSul.*?-\s*(\w+)\s*\(([^)]+)\)", ed)
    if m:
        return f"{m.group(1)} {m.group(2)}", f"{m.group(1)} – {m.group(2)}, com a FAIFSul e a Petrobras ({PROGRAMA})"
    if "Firjan" in ed:
        return "Firjan SESI", f"Firjan SESI, com a Petrobras ({PROGRAMA})"
    return "", f"{PROGRAMA} ({ed[:80]})"


def id_linha(n, c):
    return "C-" + hashlib.sha1(f"{ORIGEM}|{n['id']}|{norm(c.get('name'))}|{norm(c.get('city'))}".encode()).hexdigest()[:8]


def situacao(n, hoje):
    ini, fim = (n.get("startSubscriptionDate") or "")[:10], (n.get("endSubscriptionDate") or "")[:10]
    if n.get("isSubscriptionFinished") or (fim and fim < hoje):
        return "Encerrado"
    if ini and ini > hoje:
        dias = (datetime.date.fromisoformat(ini) - datetime.date.fromisoformat(hoje)).days
        return "Por abrir" if dias <= DIAS_POR_ABRIR else ""
    return "Aberto"


def provas(n):
    """Frases do PDF do edital (ou None se não há PDF). Devolve dict com as frases, o link e se veio por OCR."""
    docs = [d.get("url") for d in n.get("documents") or [] if (d.get("url") or "").lower().endswith(".pdf")]
    if not docs:
        return None
    url = docs[0]
    texto, ocr = ler_edital(url)
    fs = frases(texto)
    ini, fim = data_br(n.get("startSubscriptionDate") or ""), data_br(n.get("endSubscriptionDate") or "")
    return {
        "url": url, "ocr": ocr, "texto": texto,
        "gratuito": frase_de_gratuidade(" ".join(fs).replace(". ", ".\n")) or achar(fs, r"gratuit[ao]mente|gratuitos?\b"),
        # uma frase que diga como se escolhe (não o título da secção «DA SELEÇÃO POR SORTEIO PÚBLICO»)
        "sorteio": achar(fs, r"(?:sele[çc][ãa]o|preenchimento das vagas|vagas ser[ãa]o)[^.]{0,160}sorteio|sorteio[^.]{0,80}"
                             r"(?:eletr[ôo]nico|p[úu]blico)[^.]{0,80}(?:ser[áa]|realizad)", minimo=40),
        "prova": exige_prova(" ".join(fs)),
        "idade": achar(fs, r"\b1[4-8]\s*\([a-zà-ú]+\)\s*anos|\b1[4-8] anos"),
        "renda": achar(fs, r"meio sal[áa]rio m[íi]nimo|renda (?:familiar )?(?:mensal )?per capita"),
        # o valor da bolsa ou do auxílio, numa frase com «R$» (não o título «BOLSA-AUXÍLIO»)
        "ajuda": achar(fs, r"(?:bolsa|aux[íi]lio)[^.;]{0,220}R\$\s*\d|R\$\s*\d[^.;]{0,160}(?:bolsa|aux[íi]lio)", minimo=40)
                 or ajuda.frase_da_ajuda(" ".join(fs)),
        "data": (achar(fs, re.escape(fim)) if fim else "") or achar(fs, r"far[áa] sua inscri[çc][ãa]o[^.]{0,200}(?:at[ée]|encerramento)"),
        "abertura": achar(fs, re.escape(ini)) if ini else "",
    }


def linha_nova(n, c, p, uf, hoje, sit):
    curto, entidade = executor(n)
    fonte = f"{p['url']}; {'texto lido por OCR do PDF oficial' if p['ocr'] else 'texto do PDF oficial'}, por código"
    horas, linha_horas = duracao(p["texto"], c.get("name"))
    ev, campos, falta = [], [], []
    for rot, chave in (("gratuito", "gratuito"), ("vagas", "sorteio"), ("data", "data"), ("idade", "idade"),
                       ("renda", "renda"), ("ajuda", "ajuda")):
        if p.get(chave):
            ev.append(f"{rot}: «{p[chave][:300]}» ({fonte})")
            campos.append(rot)
    if sit == "Por abrir" and p.get("abertura"):
        ev.append(f"abertura: «{p['abertura'][:300]}» ({fonte})")
        campos.append("abertura")
    if linha_horas:
        ev.append(f"duração: «{linha_horas}» ({fonte})")
        campos.append("duração")
    if not p.get("gratuito"):
        falta.append("a frase de gratuidade do edital")
    if not p.get("sorteio"):
        falta.append("a forma de seleção (sorteio)")
    if not uf:
        falta.append("o estado da cidade")
    if sit == "Por abrir" and not p.get("abertura"):
        falta.append("a data de abertura no texto do edital")
    estado = "Publicado" if not falta else "Rever"
    fim, ini = (n.get("endSubscriptionDate") or "")[:10], (n.get("startSubscriptionDate") or "")[:10]
    turno = (c.get("shift") or "").strip().lower()
    requisitos = [x for x in (p.get("idade"), p.get("renda")) if x]
    nome = re.sub(r"\s+", " ", c.get("name") or "").strip()
    cidade = re.sub(r"\s+", " ", c.get("city") or "").strip()
    desc = (f"Curso gratuito de {nome} em {cidade}, pelo {PROGRAMA}"
            + (f" ({horas})" if horas else "") + (f", no turno da {turno}" if turno in ("manhã", "tarde", "noite") else "")
            + ". As vagas são sorteadas entre os inscritos que cumprem os requisitos do edital."
            + (" Quem faz o curso recebe ajuda, nas condições do edital." if p.get("ajuda") else ""))
    return {
        "ID": id_linha(n, c), "Estado": estado,
        "Título": f"{nome} – {curto + ' ' if curto and curto != 'Firjan SESI' else ''}{cidade} ({PROGRAMA})"[:200],
        "Entidade": entidade, "Link": p["url"], "Local": f"BR-{uf}" if uf else "", "Modalidade": "presencial",
        "País": "BR", "Região": NOME_UF.get(uf, ""), "Cidade": cidade, "Descrição": desc,
        "Origem da descrição": "Resumo", "Necessidades": "profissao, emprego", "Perfis": "todos",
        "Requisitos": "\n".join(requisitos)[:500], "Certificado": "desconhecido",
        "Inscrições até": fim, "Duração": horas, "Link verificado": "SIM", "Primeiro visto": hoje,
        "Última verificação": hoje, "Origem": ORIGEM,
        "Notas": f"{hoje}: criado por autonomia_renda.py ({n.get('editalNumber', '')}); lista pública do programa ({API}).",
        "Como me inscrever": (f"1. {'De ' + data_br(ini) + ' até ' if ini else 'Até '}{data_br(fim)}, inscreva-se pela internet "
                              f"no sistema do {PROGRAMA} ({n.get('subscriptionLink') or SITE}). É preciso criar uma conta.\n"
                              "2. A seleção é por sorteio entre os inscritos; as datas da lista de inscritos, do sorteio e do "
                              "resultado estão no edital.\n"
                              "3. Se for chamado, faça a matrícula com os documentos pedidos no edital."),
        **VERIFICACAO_INICIAL,
        "Nota da verificação": f"{hoje}: {'publicado' if estado == 'Publicado' else 'em Rever'} automaticamente "
                               "(autonomia_renda.py): frases conferidas no PDF do edital.",
        "Situação das inscrições": sit, "Inscrições abrem em": ini if sit == "Por abrir" else "",
        "Verificar automaticamente": "FALSE", "Evidência": " | ".join(ev)[:2000], "Campos comprovados": ", ".join(campos),
        "O que falta confirmar": ("Falta: " + "; ".join(falta) + ".") if falta else "",
        "Turno": turno if turno in ("manhã", "tarde", "noite") else "",
        "Ajuda de custo ou transporte": p.get("ajuda", "")[:300],
        "Idade mínima": (re.search(r"\b(1[4-8])\b", p.get("idade") or "") or [None, ""])[1],
        # 21/12/2026: o link de inscrição é a página de inscrição do programa, não o PDF do edital
        "Página do curso": n.get("subscriptionLink") or p["url"], "Destino do link": "curso" if n.get("subscriptionLink") else "pdf",
        "Precisa de internet": "",
    }


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    try:
        editais = json.loads(baixar(API, timeout=60).decode("utf-8", "replace"))
        if not isinstance(editais, list) or len(editais) < 10:
            raise ValueError(f"lista com {len(editais) if isinstance(editais, list) else '?'} editais")
    except Exception as e:  # noqa: BLE001
        print(f"Autonomia e Renda: a lista de editais não foi lida ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Autonomia e Renda: a lista pública de editais não foi lida ({type(e).__name__}).",
                           "Se o site abre e se a lista mudou de endereço.", SITE, API, origem="autonomia_renda.py")
        base.guardar()
        return 0
    muni = municipios()
    situacoes = {n.get("id"): situacao(n, hoje) for n in editais}
    vivos = [n for n in editais if situacoes[n.get("id")] in ("Aberto", "Por abrir") and n.get("public", "students") == "students"]
    print(f"Autonomia e Renda: {len(editais)} editais na lista; {len(vivos)} com inscrições abertas ou a abrir.")

    linhas = base.tabela("Cursos")
    por_id = {r.get("ID"): r for r in linhas}
    existentes = []  # (curso, cidade, links) das linhas que já cobrem o programa, de qualquer origem
    for r in linhas:
        if "Autonomia e Renda" in (r.get("Título") or "") + (r.get("Entidade") or "") + (r.get("Notas") or ""):
            existentes.append((norm(r.get("Título")), norm(r.get("Cidade")), {r.get("Link"), r.get("Página do curso")}))

    def ja_existe(n, c):
        links = {d.get("url") for d in n.get("documents") or []} | {n.get("subscriptionLink")}
        nome, cid = norm(c.get("name")), norm(c.get("city"))
        return any(t.startswith(nome) and cid in (cc, "") and (ls & links) for t, cc, ls in existentes)

    novos, alteracoes, fora = [], [], []
    vivos_ids = set()
    for n in vivos:
        sit = situacoes[n["id"]]
        try:
            p = provas(n)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {n.get('editalNumber')}: o PDF do edital não foi lido ({type(e).__name__}: {e})")
            registar_pendencia(base, f"Autonomia e Renda: o PDF do {n.get('editalNumber')} não foi lido.",
                               "Ler o edital à mão e criar os cursos.", n.get("subscriptionLink") or SITE,
                               origem="autonomia_renda.py")
            continue
        if p is None:
            print(f"  ! {n.get('editalNumber')}: sem PDF do edital na lista")
            continue
        if p["prova"]:
            fora.append(n.get("editalNumber"))
            print(f"  - {n.get('editalNumber')}: fica fora (E3): «{p['prova'][:120]}»")
            continue
        print(f"  {n.get('editalNumber')} | {sit} | {(n.get('startSubscriptionDate') or '')[:10]} a "
              f"{(n.get('endSubscriptionDate') or '')[:10]} | {'OCR' if p['ocr'] else 'texto'} | "
              f"gratuito={'sim' if p['gratuito'] else 'NÃO'} sorteio={'sim' if p['sorteio'] else 'NÃO'} "
              f"ajuda={'sim' if p['ajuda'] else 'não'} | {len(n.get('courses') or [])} cursos")
        if not n.get("courses"):
            # editais da Firjan SESI: os cursos só vêm nas tabelas do PDF, que o código não lê com segurança
            print("    ! sem cursos na lista do programa: fica uma pendência para os criar à mão")
            registar_pendencia(base, f"Autonomia e Renda: edital {sit.lower()} sem cursos na lista pública "
                               f"({n.get('editalNumber', '')}, inscrições até {data_br(n.get('endSubscriptionDate') or '')}).",
                               "Ler as tabelas de cursos do edital e criar os cursos à mão (um por cidade), com as "
                               "frases do edital na Evidência.", p["url"], n.get("subscriptionLink") or SITE,
                               origem="autonomia_renda.py")
        for c in n.get("courses") or []:
            k = id_linha(n, c)
            vivos_ids.add(k)
            if k in por_id:
                r = por_id[k]
                mud = {"Última verificação": hoje}
                if r.get("Situação das inscrições") != sit and not (r.get("Revisto por pessoa") or "").strip():
                    mud["Situação das inscrições"] = sit
                alteracoes.append((r["_linha"], mud))
                continue
            if ja_existe(n, c):
                print(f"    = {c.get('name')} | {c.get('city')}: já está na planilha (criado à mão)")
                continue
            uf = uf_da_cidade(c.get("city"), n.get("editalNumber", ""), muni)
            novos.append(linha_nova(n, c, p, uf, hoje, sit))
            print(f"    + {c.get('name')} | {c.get('city')}-{uf or '?'} | {novos[-1]['Estado']} | {novos[-1]['Duração'] or 'sem horas'}")
    # editais que fecharam: as linhas desta origem passam a «Encerrado»
    for r in linhas:
        if r.get("Origem") != ORIGEM or r.get("ID") in vivos_ids or r.get("Estado") == "Oculto":
            continue
        if r.get("Situação das inscrições") != "Encerrado" and not (r.get("Revisto por pessoa") or "").strip():
            alteracoes.append((r["_linha"], {"Situação das inscrições": "Encerrado", "Última verificação": hoje}))
            print(f"  x {r.get('Título', '')[:70]}: Encerrado")
    if fora:
        registar_pendencia(base, f"Autonomia e Renda: {len(fora)} edital(is) com prova ou entrevista ficaram fora (E3).",
                           "Conferir se a regra se aplica: " + "; ".join(fora)[:400], SITE, origem="autonomia_renda.py")
    # diagnóstico (só quando o ficheiro estado/autonomia_renda_diagnostico existe): mostra o que se acha nos editais
    # fechados mais recentes e as linhas que entrariam, sem gravar nada na planilha
    if os.path.exists(DIAGNOSTICO):
        fechados = sorted((n for n in editais if situacoes[n.get("id")] == "Encerrado"),
                          key=lambda n: n.get("endSubscriptionDate") or "", reverse=True)[:4]
        for n in fechados:
            try:
                p = provas(n)
            except Exception as e:  # noqa: BLE001
                print(f"  [diag] {n.get('editalNumber')}: erro {type(e).__name__}: {e}")
                continue
            if not p:
                continue
            print(f"  [diag] {n.get('editalNumber')} | {'OCR' if p['ocr'] else 'texto'} {len(p['texto'])} car. | "
                  f"{len(n.get('courses') or [])} cursos na lista | docs: {[d.get('title') for d in n.get('documents') or []][:4]}")
            for k in ("gratuito", "sorteio", "prova", "idade", "renda", "ajuda", "data", "abertura"):
                print(f"         {k}: {(p.get(k) or '—')[:300]}")
            for c in (n.get("courses") or [])[:3]:
                print(f"         curso: {c.get('name')} | {c.get('city')}-{uf_da_cidade(c.get('city'), n.get('editalNumber', ''), muni) or '?'} | {duracao(p['texto'], c.get('name'))[0] or 'sem horas'}")
    if os.path.exists(DIAGNOSTICO):
        for x in novos:
            print("  [diag] linha:", json.dumps({k: x[k] for k in ("ID", "Estado", "Título", "Local", "Duração",
                  "Idade mínima", "Ajuda de custo ou transporte", "O que falta confirmar", "Evidência")}, ensure_ascii=False))
        print("  [diag] modo de teste: nada gravado.")
        return 0
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"\nAutonomia e Renda: {len(novos)} cursos novos ({sum(1 for x in novos if x['Estado'] == 'Publicado')} publicados), "
          f"{len(alteracoes)} conferidos ou encerrados, {len(fora)} editais fora pela E3.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
