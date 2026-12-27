"""Cursos on-line abertos de três plataformas Moodle públicas e do Saber Virtual do CIEE, com prova por código (desde 28/11/2026).

- **MOOC do Centro Paula Souza** (cursosmooc.cps.sp.gov.br; o endereço antigo mooc.cps.sp.gov.br dá 404 desde a
  mudança para o «novo ambiente virtual», ligado na página da SEAD). A página inicial diz «Qualquer pessoa pode
  participar, sem custo e sem necessidade de matrícula formal.» (conferida por código a cada leitura) e lista os cursos
  disponíveis (cerca de 20). Não há descrição nem carga horária por curso. Certificado: a página diz que, ao concluir,
  «você recebe um certificado com carga horária estimada», mas não diz se tem custo: fica «desconhecido».
- **Plataforma +IFMG** (mais.ifmg.edu.br/maisifmg): a página inicial lista os «Cursos disponíveis» (cerca de 150), cada
  um com campos oficiais («Curso gratuito: Sim», «Oferece Certificado de Conclusão: Sim», «Carga Horária», «Requisitos
  para Ingresso», «Público-alvo»…), e a página «Informações do curso» (course/info.php?id=N, pública) repete
  «Gratuito : sim». Só entram os cursos com «Curso gratuito: Sim» (conferido por código, curso a curso). Sem seleção:
  a carta de serviços do IFMG no gov.br diz «Para a participação em cursos FIC ofertados pela Plataforma +IFMG, não há
  processo seletivo. Os cursos poderão ser realizados de imediato no momento da inscrição ao curso pela própria
  plataforma.» (o gov.br não abre a partir do GitHub: frase lida no navegador por Claude a 28/11/2026). Ficam fora as
  turmas com tutoria e datas («turma 2026», «2026.1»), os cursos com teste de entrada e as áreas ProGestores e
  Formação para EaD (para servidores e professores). O certificado de conclusão existe, mas as páginas oficiais não
  dizem se é gratuito: fica «desconhecido».

- **Saberes, do Instituto Legislativo Brasileiro (ILB, Senado Federal)** (saberes.senado.leg.br; desde 27/12/2026, pedido
  do responsável). As «Perguntas Frequentes» da página inicial dizem «Todos os cursos oferecidos pelo ILB, na modalidade
  a distância, com e sem tutoria, são sem custo para os alunos.» e «Nos cursos EaD sem tutoria, podem se matricular
  servidores dos legislativos federal, estadual, municipal e distrital, dos órgãos conveniados e o público em geral.»
  (as duas conferidas por código a cada leitura). Os cursos sem tutoria abrem por ofertas (duas por ano); só se lê a
  oferta com «Matrículas Abertas» no nome. A cada oferta o curso ganha um número novo na plataforma: por isso a chave
  é o título (sem «- Turma N») e o link é atualizado. Entre ofertas, os cursos ficam «Encerrado» e reabrem sozinhos.
  A página «Sumário» de cada curso (course/info.php?id=N, pública) dá o objetivo, a carga horária e a duração. Ficam
  fora os cursos com tutoria (têm seleção) e as áreas só para servidores. O certificado é emitido automaticamente com
  média superior a 70 pontos; as páginas não dizem, com essas palavras, que o certificado é gratuito: «desconhecido».
- **Saber Virtual, do CIEE** (desde 27/12/2026, decisão do responsável: entra, com aviso). Não é um Moodle, mas segue
  o mesmo caminho. O catálogo oficial (página montada por um programa, hospedada pelo CIEE) diz «100% Gratuito com
  Certificado» e traz a lista dos cursos com título, trilha, horas, dias, descrição, competências, nível e a página de
  cada um (sabervirtual.ciee.org.br/course/N/about). A plataforma é pensada para estudantes e o cadastro do CIEE pede
  «informações pessoais e escolares»: cada curso leva esse aviso no cartão («Aviso no site»). Certificado: «gratuito»,
  pela frase do catálogo.

Um curso que sai da lista da plataforma (ou deixa de dizer «Curso gratuito: Sim») passa a «Encerrado». O Claude só
escolhe os cursos que servem ao público do site e as necessidades de cada um; os já avaliados ficam em
`estado/moodle_abertos.json` para não voltarem ao Claude todos os dias. Cursos com o mesmo título de um curso on-line
já publicado (ex.: o mesmo curso do IFMG na Aprenda Mais) não entram outra vez. A verificação semanal não toca nestes
cursos. Ensaio: `SECO=1 python3 moodle_abertos.py` (lê e mostra, sem gravar nem chamar o Claude).
"""
import hashlib
import html
import os
import re
import sys
import time
import unicodedata

from base import (NECESSIDADES, necessidades_para_claude, registar_pendencia, DESCRICAO_PAGINA, HISTORICO, VERIFICACAO_INICIAL, Base,
                  carregar_config, citacao_valida, exige_prova, gratuidade_explicita, hoje_iso, registo_historico, texto_de_html)
from comum import baixar, claude, custo_estimado, extrair_json, gravar_json, ler_json

ESTADO = "estado/moodle_abertos.json"
SISTEMA = """Você escolhe cursos on-line gratuitos para um site que ajuda pessoas em situação de vulnerabilidade no \
Brasil a encontrar qualificação, emprego, a organizar o dinheiro ou a conhecer os seus direitos. Recebe cursos \
on-line abertos de uma instituição pública de ensino (gratuitos, no ritmo de cada um). Escolha os que servem a \
qualquer pessoa que quer aprender uma profissão, melhorar no trabalho, voltar a estudar, preparar-se para o ENEM ou \
abrir um negócio. Deixe de fora: os pensados só para quem já tem uma profissão ou um cargo (professores, servidores, \
gestores, profissionais de saúde ou de direito), os que pedem ser estudante ou profissional de uma área (curso \
técnico, superior), os de nível universitário muito especializado e os de programação ou engenharia avançada. Para \
cada escolhido, indique as necessidades (ids da lista dada). Responda só com JSON entre <json></json>: \
[{"n": número do curso na lista, "necessidades": ["id", ...]}]."""


def _tx(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def normal(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


# ------------------------------------------------------------------ MOOC do Centro Paula Souza
CPS_SITE = "https://cursosmooc.cps.sp.gov.br"
CPS_FRASE = "Qualquer pessoa pode participar, sem custo e sem necessidade de matrícula formal."
CPS_FRASE_CERT = ("Ao concluir todas as etapas e atividades propostas, você recebe um certificado com carga horária "
                  "estimada, válido para fins de formação e aperfeiçoamento.")


def ler_cps():
    """(frases conferidas, [cursos]) da página inicial do MOOC do CPS."""
    pag = baixar(CPS_SITE + "/", timeout=60).decode("utf-8", "replace")
    texto = texto_de_html(pag.encode())
    ok = citacao_valida(CPS_FRASE, texto) and gratuidade_explicita(CPS_FRASE)
    cert = citacao_valida(CPS_FRASE_CERT, texto)
    vistos, cursos = set(), []
    for cid, nome in re.findall(r'<h6><a href=["\']?https://cursosmooc\.cps\.sp\.gov\.br/course/view\.php\?id=(\d+)["\']?>([^<]+)</a>', pag):
        nome = _tx(nome)
        if cid in vistos or len(nome) < 3:
            continue
        vistos.add(cid)
        url = f"{CPS_SITE}/course/view.php?id={cid}"
        cursos.append({"chave": "cps|" + cid, "id": cid, "titulo": nome, "url": url, "area": "", "horas": "", "descricao": "",
                       "requisitos": "", "publico": "", "gratis": ok, "certificado_existe": cert})
    return ok, cursos


# ------------------------------------------------------------------ Plataforma +IFMG
IFMG_SITE = "https://mais.ifmg.edu.br/maisifmg"
IFMG_GOVBR = "https://www.gov.br/pt-br/servicos/participar-de-processo-seletivo-para-curso-de-formacao-inicial-e-continuada-ifmg"
IFMG_FRASE_SEM_SELECAO = ("Para a participação em cursos FIC ofertados pela Plataforma +IFMG, não há processo seletivo. "
                          "Os cursos poderão ser realizados de imediato no momento da inscrição ao curso pela própria plataforma.")
IFMG_AREAS_FORA = {"ProGestores", "Formação para EaD"}
_TURMA = re.compile(r"\bturmas?\b|\b20\d\d\.\d\b|com tutores|\biniciantes\s+20\d\d\b", re.I)


def ler_ifmg(tentativas=3, pausa=60):
    # 22/12/2026: a partir do GitHub a página inicial esgota o tempo em muitas leituras (18 a 21/12) e abre noutras
    # (21/12 à noite: 150 cursos). Tenta até 3 vezes, com mais tempo e uma pausa, antes de desistir.
    for i in range(tentativas):
        try:
            pag = baixar(IFMG_SITE + "/", timeout=150).decode("utf-8", "replace")
            if 'data-course-id="' in pag:
                break
            print(f"  · Plataforma +IFMG: tentativa {i + 1}: a página veio sem a lista de cursos.")
        except Exception as e:  # noqa: BLE001
            print(f"  · Plataforma +IFMG: tentativa {i + 1}: {e}")
            if i + 1 == tentativas:
                raise
        if i + 1 < tentativas:
            time.sleep(pausa)
    cursos = []
    for b in re.split(r'<div class="card dashboard-card " role="listitem"', pag)[1:]:
        cid = re.search(r'data-course-id="(\d+)"', b)
        nome = re.search(r'class="aalink coursename[^"]*">(.*?)</a>', b, re.S)
        if not cid or not nome:
            continue
        cat = re.search(r'class="course-category">(.*?)</div>', b, re.S)
        campos = {_tx(k): _tx(v) for k, v in re.findall(
            r'<span class="customfieldname">(.*?)</span><span class="customfieldseparator">: </span>'
            r'<span class="customfieldvalue">(.*?)</span>\s*</div>', b, re.S)}
        req = campos.get("Requisitos para Ingresso", "")
        cursos.append({
            "chave": "ifmg|" + cid[1], "id": cid[1], "titulo": _tx(nome[1]), "url": f"{IFMG_SITE}/course/info.php?id={cid[1]}",
            "area": _tx(cat[1]) if cat else "", "horas": campos.get("Carga Horária", ""),
            "descricao": campos.get("Ementa", "")[:500], "requisitos": req, "publico": campos.get("Público-alvo", ""),
            "gratis": campos.get("Curso gratuito", "").lower() == "sim",
            "certificado_existe": campos.get("Oferece Certificado de Conclusão", "").lower() == "sim",
            "fora": ("área " + _tx(cat[1]) if cat and _tx(cat[1]) in IFMG_AREAS_FORA else
                     "turma com tutoria e datas" if _TURMA.search(_tx(nome[1])) else
                     "teste de entrada" if (exige_prova(req) or re.search(r"\bteste\b", req, re.I)) else "")})
    return cursos


def confere_info_ifmg(c):
    """Lê a página «Informações do curso» e confere «Gratuito : sim»; devolve a frase ou ""."""
    texto = texto_de_html(baixar(c["url"], timeout=60))
    m = re.search(r"Gratuito\s*:\s*sim", texto, re.I)
    return m.group(0) if m else ""


# ------------------------------------------------------------------ Saberes (ILB, Senado Federal)
ILB_SITE = "https://saberes.senado.leg.br"
ILB_CATEGORIA = ILB_SITE + "/course/index.php?categoryid=134"  # «Cursos sem tutoria» (as ofertas ficam dentro)
ILB_FRASE = "Todos os cursos oferecidos pelo ILB, na modalidade a distância, com e sem tutoria, são sem custo para os alunos."
ILB_FRASE_PUBLICO = ("Nos cursos EaD sem tutoria, podem se matricular servidores dos legislativos federal, estadual, "
                     "municipal e distrital, dos órgãos conveniados e o público em geral.")
ILB_FRASE_CERT = ("Ao concluir o curso com média superior a 70 (setenta) pontos e decorridos 15 (quinze) dias da "
                  "matrícula no curso, seu certificado é emitido automaticamente.")
_ILB_TURMA = re.compile(r"\s*[-–]\s*turma\s*\d+\s*$", re.I)


ILB_COPIA = "estado/navegador/ilb_saberes.json"
ILB_VALIDADE = 14  # dias em que a cópia lida no navegador ainda vale


def ler_ilb():
    """Lê a plataforma diretamente; se ela não abrir a partir do GitHub (27/12/2026: esgota o tempo), usa a cópia lida
    no Chrome do responsável (`estado/navegador/ilb_saberes.json`) enquanto tiver até 14 dias. Cópia mais velha: erro
    (fica a pendência para reler no navegador e nada muda)."""
    try:
        return _ler_ilb_direto()
    except Exception as e:  # noqa: BLE001
        copia = ler_json(ILB_COPIA, None)
        if not copia:
            raise
        from datetime import date
        idade = (date.fromisoformat(hoje_iso()) - date.fromisoformat(copia["lido_em"])).days
        if idade > ILB_VALIDADE:
            raise ValueError(f"o site não abriu ({e}) e a cópia lida no navegador tem {idade} dias: reler no Chrome") from e
        print(f"  · Saberes (ILB): o site não abriu ({e}); uso a cópia lida no navegador a {copia['lido_em']}.")
    ok = bool(copia.get("frase_gratuito") and copia.get("frase_publico")) and gratuidade_explicita(ILB_FRASE)
    vistos, cursos = set(), []
    for of in copia.get("ofertas", []):
        if not re.search(r"matr[ií]culas\s+abertas", of.get("nome", ""), re.I):
            continue
        url_oferta = f"{ILB_SITE}/course/index.php?categoryid={of['categoria']}"
        for x in of.get("cursos", []):
            titulo = _ILB_TURMA.sub("", x["nome"]).strip()
            chave = "ilb|" + normal(titulo)
            if chave in vistos or len(titulo) < 3:
                continue
            vistos.add(chave)
            cursos.append({"chave": chave, "id": x["id"], "titulo": titulo, "url": f"{ILB_SITE}/course/info.php?id={x['id']}",
                           "area": "", "horas": x.get("horas", ""), "descricao": re.sub(r"^Geral\s+", "", x.get("objetivo", ""))[:500],
                           "prazo": x.get("prazo", ""), "requisitos": "", "publico": "", "gratis": ok,
                           "certificado_existe": bool(copia.get("frase_certificado")), "oferta": of["nome"],
                           "url_oferta": url_oferta, "copia": copia["lido_em"]})
    return ok, cursos


def _ler_ilb_direto():
    """(frases conferidas, [cursos]) da oferta com «Matrículas Abertas» dos cursos sem tutoria do ILB. Entre ofertas a
    lista vem vazia (e os cursos passam a «Encerrado»); se a página das ofertas não for reconhecida, levanta erro."""
    inicio = texto_de_html(baixar(ILB_SITE + "/", timeout=40))
    ok = (citacao_valida(ILB_FRASE, inicio) and gratuidade_explicita(ILB_FRASE)
          and citacao_valida(ILB_FRASE_PUBLICO, inicio))
    cert = citacao_valida(ILB_FRASE_CERT, inicio)
    pag = baixar(ILB_CATEGORIA, timeout=90).decode("utf-8", "replace")
    ofertas = re.findall(r'<a href="[^"]*categoryid=(\d+)"[^>]*>([^<]*oferta[^<]*)</a>', pag, re.I)
    if not ofertas:
        raise ValueError("a página dos cursos sem tutoria não mostra nenhuma oferta")
    vistos, cursos = set(), []
    for cat, nome_oferta in ofertas:
        if not re.search(r"matr[ií]culas\s+abertas", _tx(nome_oferta), re.I):
            continue
        url_oferta = f"{ILB_SITE}/course/index.php?categoryid={cat}"
        lista = baixar(url_oferta, timeout=90).decode("utf-8", "replace")
        for cid, nome in re.findall(r'<a class="propertiesTextColor" href="[^"]*/course/view\.php\?id=(\d+)">([^<]+)</a>', lista):
            titulo = _ILB_TURMA.sub("", _tx(nome)).strip()
            chave = "ilb|" + normal(titulo)
            if chave in vistos or len(titulo) < 3:
                continue
            vistos.add(chave)
            cursos.append({"chave": chave, "id": cid, "titulo": titulo, "url": f"{ILB_SITE}/course/info.php?id={cid}",
                           "area": "", "horas": "", "descricao": "", "requisitos": "", "publico": "", "gratis": ok,
                           "certificado_existe": cert, "oferta": _tx(nome_oferta), "url_oferta": url_oferta})
    return ok, cursos


def detalhes_ilb(c):
    """Preenche objetivo, carga horária e duração a partir da página «Sumário» do curso (pública)."""
    if c.get("copia"):  # já vem preenchido da cópia lida no navegador
        return c
    texto = texto_de_html(baixar(c["url"], timeout=60))
    m = re.search(r"Objetivo\s+(.*?)\s+Informações Gerais", texto, re.S)
    c["descricao"] = re.sub(r"^Geral\s+", "", m.group(1).strip() if m else "")[:500]
    m = re.search(r"Carga\s+horária\s*:\s*(\d+)\s*h", texto, re.I)  # a página põe por vezes espaço antes dos dois pontos
    c["horas"] = str(int(m.group(1))) if m else ""
    m = re.search(r"Duração\s*:\s*(mínima de \d+ dias e máxima de \d+ dias)", texto, re.I)
    c["prazo"] = m.group(1) if m else ""
    return c


# ------------------------------------------------------------------ Saber Virtual (CIEE)
CIEE_SITE = "https://sabervirtual.ciee.org.br"
CIEE_PORTAL = "https://portal.ciee.org.br/quero-me-preparar/saber-virtual/"
CIEE_CATALOGO = "https://ciee-comunicacao.s3.dualstack.sa-east-1.amazonaws.com/Catalogos/saber-virtual/"
CIEE_FRASE = "100% Gratuito com Certificado"  # no topo do catálogo oficial
CIEE_FRASE_PORTAL = ("Nossa plataforma tem mais de 50 cursos gratuitos e 100% online, para você acessar de onde quiser.")
CIEE_AVISO = ("O Saber Virtual é pensado para estudantes: o cadastro do CIEE pede as suas informações pessoais e "
              "escolares. A página não diz se quem não estuda consegue se cadastrar.")


def ler_ciee():
    """(frase conferida, [cursos]) do catálogo oficial do Saber Virtual. O catálogo é uma página montada por um
    programa (assets/index-….js) que traz dentro a lista dos cursos: título, trilha, horas, dias, descrição,
    competências, nível e o endereço da página do curso (sabervirtual.ciee.org.br/course/N/about). Lê-se esse
    programa; se o formato mudar e vierem menos de 20 cursos, levanta erro (pendência; nada muda)."""
    indice = baixar(CIEE_CATALOGO + "index.html", timeout=60).decode("utf-8", "replace")
    m = re.search(r'src="\.?/?(assets/index-[^"]+\.js)"', indice)
    if not m:
        raise ValueError("o catálogo do CIEE já não aponta para o programa com a lista de cursos")
    js = baixar(CIEE_CATALOGO + m.group(1), timeout=90).decode("utf-8", "replace")
    ok = CIEE_FRASE in js and gratuidade_explicita(CIEE_FRASE)
    trilhas = dict(re.findall(r"id:`(trilha-\d+)`,number:\d+,name:`([^`]*)`", js))
    campo = lambda bloco, nome: (re.search(nome + r":`([^`]*)`", bloco) or [None, ""])[1]  # noqa: E731
    vistos, cursos = set(), []
    for bloco in js.split("{id:`")[1:]:
        bloco = bloco[:6000]
        url = re.search(r"url:`(https://sabervirtual\.ciee\.org\.br/course/(\d+)/about)`", bloco)
        if not url or "trailId:" not in bloco[:400] or bloco.find("url:`") > bloco.find("{id:`") > 0:
            continue
        titulo = _tx(campo(bloco, "title"))
        chave = "ciee|" + url.group(2)
        if chave in vistos or len(titulo) < 3:
            continue
        vistos.add(chave)
        horas = re.search(r"hours:([\d.]+)", bloco)
        dias = re.search(r"days:(\d+)", bloco)
        comp = re.search(r"skills:\[([^\]]*)\]", bloco)
        cursos.append({"chave": chave, "id": url.group(2), "titulo": titulo, "url": url.group(1),
                       "area": trilhas.get(campo(bloco, "trailId"), ""),
                       "horas": str(int(float(horas.group(1)))) if horas else "",
                       "dias": dias.group(1) if dias else "", "descricao": _tx(campo(bloco, "description"))[:500],
                       "requisitos": "", "gratis": ok, "nivel": campo(bloco, "level"),
                       "publico": "nível " + campo(bloco, "level") + ("; competências: " + comp.group(1).replace("`", "")
                                                                      if comp else "")})
    if len(cursos) < 20:
        raise ValueError(f"só {len(cursos)} cursos lidos do catálogo do CIEE: o formato deve ter mudado")
    return ok, cursos


# ------------------------------------------------------------------ comum
FONTES = {
    "cps": {"entidade": "Centro Paula Souza (Cursos livres MOOC, Governo de SP)", "origem": "mooc_cps",
            "nome": "MOOC do Centro Paula Souza",
            "como": ("1. Abra a página do curso e clique em \"Criar uma conta\" (é gratuito).\n"
                     "2. Depois de entrar, faça a inscrição no curso e estude no seu ritmo, quando quiser.\n"
                     "3. Ao terminar todas as etapas e atividades, emita o certificado na plataforma."),
            "notas": ("Curso livre on-line, sem limite de vagas e sem processo seletivo: comece quando quiser. "
                      "Ao concluir, a plataforma dá um certificado com carga horária estimada; as páginas oficiais não "
                      "dizem se tem custo.")},
    "ifmg": {"entidade": "IFMG (Plataforma +IFMG, Instituto Federal de Minas Gerais)", "origem": "mais_ifmg",
             "nome": "Plataforma +IFMG",
             "como": ("1. Abra a página do curso na Plataforma +IFMG e clique em \"Entrar/Cadastrar\" para criar a sua conta.\n"
                      "2. Faça a matrícula no curso: não há processo seletivo e pode começar logo.\n"
                      "3. Estude no seu ritmo e faça as atividades.\n"
                      "4. Ao concluir, emita o certificado de conclusão na plataforma."),
             "notas": ("Curso FIC on-line do IFMG, sem processo seletivo: começa no momento da inscrição. "
                       "O curso oferece certificado de conclusão; as páginas oficiais não dizem se tem custo.")},
    "ilb": {"entidade": "Senado Federal (Instituto Legislativo Brasileiro, plataforma Saberes)", "origem": "ilb_saberes",
            "nome": "Saberes (ILB, Senado Federal)",
            "como": ("1. Abra a página do curso e clique em \"Inscreva-se\". Se ainda não tem conta na plataforma Saberes, "
                     "clique em \"Cadastre-se\", preencha os dados e confirme o cadastro pelo e-mail que receber.\n"
                     "2. Entre na plataforma com o seu CPF e a senha e faça a matrícula no curso.\n"
                     "3. Estude no seu ritmo: o curso não tem tutor e deve ser concluído em até 60 dias a contar da matrícula.\n"
                     "4. Faça a avaliação final. Com média superior a 70 pontos, o certificado é emitido pela plataforma "
                     "a partir de 15 dias depois da matrícula."),
            "notas": ("Curso on-line sem tutoria do Instituto Legislativo Brasileiro (Senado Federal), aberto ao público em "
                      "geral. As matrículas abrem por ofertas ao longo do ano. Cada pessoa pode estar matriculada em até "
                      "dois cursos ao mesmo tempo. O prazo para concluir é de 60 dias a contar da matrícula. As páginas "
                      "oficiais dizem que os cursos são sem custo e que o certificado é emitido automaticamente; não "
                      "dizem, com essas palavras, que o certificado é gratuito.")},
    "ciee": {"entidade": "CIEE – Centro de Integração Empresa-Escola (Saber Virtual)", "origem": "ciee_saber",
             "nome": "Saber Virtual (CIEE)",
             "como": ("1. Abra a página do curso e clique em \"Login/acesso\".\n"
                      "2. Entre com o seu CPF e a senha do cadastro do CIEE. Se ainda não tem cadastro, clique em "
                      "\"Cadastre-se\": o CIEE pede as suas informações pessoais e escolares.\n"
                      "3. Faça o curso no seu ritmo, dentro do prazo que a página indica.\n"
                      "4. Ao concluir, baixe o certificado na própria plataforma."),
             "notas": ("Curso on-line do Saber Virtual, a plataforma de cursos do CIEE (Centro de Integração "
                       "Empresa-Escola), pensada para estudantes que se preparam para o mundo do trabalho. O catálogo "
                       "oficial diz «100% Gratuito com Certificado». Entra-se com o cadastro do CIEE, que pede "
                       "informações pessoais e escolares.")},
}


def id_linha(chave_curso):
    return "C-" + hashlib.sha1(f"moodle|{chave_curso}".encode()).hexdigest()[:8]


def provas(fonte, c, frase_info=""):
    if fonte == "cps":
        ev = [f"gratuito: «{CPS_FRASE}» ({CPS_SITE}/; lida na página oficial, conferida por código)",
              f"situação: «Cursos disponíveis» — o curso está na lista da página inicial ({CPS_SITE}/; conferida por "
              f"código a cada leitura; curso sob demanda, sem limite de vagas)"]
        if c.get("certificado_existe"):
            ev.append(f"certificado: «{CPS_FRASE_CERT}» ({CPS_SITE}/; não diz se tem custo)")
        return " | ".join(ev)[:1500], "gratuito, situação"
    if fonte == "ciee":
        ev = [f"gratuito: «{CIEE_FRASE}» (catálogo oficial do Saber Virtual, {CIEE_CATALOGO}index.html; conferida por "
              f"código a cada leitura) e «{CIEE_FRASE_PORTAL}» ({CIEE_PORTAL}; lida no navegador por Claude a 27/12/2026)",
              f"situação: o curso está na lista do catálogo oficial (conferida por código a cada leitura), com a página "
              f"{c['url']}",
              f"certificado: «{CIEE_FRASE}» (mesmo catálogo)"]
        return " | ".join(ev)[:1500], "gratuito, situação, certificado"
    if fonte == "ilb":
        como = (f"lida no navegador por Claude a {c['copia']}; o site não abre a partir do GitHub" if c.get("copia")
                else "conferida por código a cada leitura")
        ev = [f"gratuito: «{ILB_FRASE}» ({ILB_SITE}/; Perguntas Frequentes da página oficial, {como})",
              f"situação: «{c.get('oferta', '')}» — o curso está na lista dessa oferta ({c.get('url_oferta', '')}; "
              f"{como}) e «{ILB_FRASE_PUBLICO}» ({ILB_SITE}/)"]
        if c.get("certificado_existe"):
            ev.append(f"certificado: «{ILB_FRASE_CERT}» ({ILB_SITE}/; não diz se tem custo)")
        return " | ".join(ev)[:1500], "gratuito, situação"
    ev = [f"gratuito: «Curso gratuito: Sim» e «{frase_info}» ({c['url']}; campos oficiais do curso, conferidos por código)",
          f"situação: «{IFMG_FRASE_SEM_SELECAO}» ({IFMG_GOVBR}; carta de serviços do IFMG, lida no navegador por Claude "
          f"a 28/11/2026; o gov.br não abre a partir do GitHub) e o curso está nos «Cursos disponíveis» da plataforma "
          f"(conferido por código a cada leitura)"]
    if c.get("requisitos"):
        ev.append(f"requisitos: «Requisitos para Ingresso: {c['requisitos'][:250]}» ({c['url']})")
    return " | ".join(ev)[:1500], "gratuito, situação" + (", requisitos" if c.get("requisitos") else "")


def main():
    seco = bool(os.environ.get("SECO") or os.environ.get("ENSAIO_PLANILHA"))
    base = None if seco else Base()
    cfg = carregar_config(base) if base else None
    hoje = hoje_iso()
    lidos = {}
    sitios = {"cps": CPS_SITE, "ifmg": IFMG_SITE, "ilb": ILB_SITE, "ciee": CIEE_PORTAL}
    for fonte, ler in (("cps", ler_cps), ("ifmg", ler_ifmg), ("ilb", ler_ilb), ("ciee", ler_ciee)):
        try:
            if fonte in ("cps", "ilb", "ciee"):
                ok, cursos = ler()
                if not ok:
                    print(f"  ! {FONTES[fonte]['nome']}: a frase da gratuidade não foi encontrada; nada muda.")
                    if base:
                        registar_pendencia(base, f"{FONTES[fonte]['nome']}: a frase «sem custo» saiu da página inicial; nada mudou.",
                                           "Se os cursos continuam gratuitos e se a plataforma mudou de endereço.", sitios[fonte],
                                           origem="moodle_abertos.py")
                    continue
            else:
                cursos = ler()
            if not cursos and fonte != "ilb":  # no ILB a lista vazia é normal entre duas ofertas
                raise ValueError("lista de cursos vazia")
            lidos[fonte] = cursos
            print(f"{FONTES[fonte]['nome']}: {len(cursos)} cursos na lista; gratuitos: {sum(c['gratis'] for c in cursos)}; "
                  f"fora pelas regras: {sum(bool(c.get('fora')) for c in cursos)}.")
        except Exception as e:  # noqa: BLE001
            print(f"  ! {FONTES[fonte]['nome']}: {e}")
            if base:
                registar_pendencia(base, f"{FONTES[fonte]['nome']}: a plataforma não abriu ou a lista de cursos não foi lida.",
                                   "Se a plataforma abre no seu navegador e se mudou de endereço.",
                                   sitios[fonte], origem="moodle_abertos.py")
    if seco:
        for c in lidos.get("ilb", [])[:3]:
            try:
                detalhes_ilb(c)
                print(f"  · ilb sumário {c['id']}: {c['horas']} h | {c.get('prazo', '')} | {c['descricao'][:90]}")
            except Exception as e:  # noqa: BLE001
                print(f"  ! ilb sumário {c['id']}: {e}")
        for fonte, cursos in lidos.items():
            for c in cursos[:200]:
                print(f"  · {fonte} {c['id']} | {c['titulo'][:60]} | {c['area']} | {c['horas']} | grátis={c['gratis']} | "
                      f"fora={c.get('fora', '')}")
        return 0
    linhas = base.tabela("Cursos")
    por_id = {r.get("ID"): r for r in linhas}
    titulos_online = {normal(r.get("Título")) for r in linhas
                      if r.get("Modalidade") == "online" and r.get("Estado") == "Publicado"
                      and r.get("Origem") not in ("mooc_cps", "mais_ifmg", "ilb_saberes", "ciee_saber")}
    estado = ler_json(ESTADO, {"avaliados": {}})
    alteracoes, historico, publicados, custo = [], [], [], 0.0
    for fonte, cursos in lidos.items():
        cfgf = FONTES[fonte]
        atuais = {id_linha(c["chave"]): c for c in cursos if c["gratis"]}
        # 1. cursos já na planilha: continuam na lista (e gratuitos)?
        for r in linhas:
            if r.get("Origem") != cfgf["origem"] or r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
                continue
            situacao = "Aberto" if r.get("ID") in atuais else "Encerrado"
            muda = {}
            if situacao != r.get("Situação das inscrições"):
                muda["Situação das inscrições"] = situacao
            if fonte == "ilb" and r.get("ID") in atuais and atuais[r["ID"]]["url"] != r.get("Link"):
                atual = atuais[r["ID"]]  # oferta nova: o curso tem outro número na plataforma
                evid, _ = provas(fonte, atual)
                muda.update({"Link": atual["url"], "Página do curso": atual["url"], "Evidência": evid})
            if muda:
                alteracoes.append((r["_linha"], {**muda, "Última verificação": hoje}))
                print(f"  = {r.get('Título', '')[:60]} | {situacao}{' | link da nova oferta' if 'Link' in muda else ''}")
        # 2. cursos novos: o Claude escolhe os úteis
        novos = [c for k, c in atuais.items() if k not in por_id and k not in estado["avaliados"]
                 and not c.get("fora") and normal(c["titulo"]) not in titulos_online]
        if not novos:
            continue
        if fonte == "ilb":
            for c in novos:
                try:
                    detalhes_ilb(c)
                    time.sleep(1)
                except Exception as e:  # noqa: BLE001
                    print(f"  ! sumário {c['id']}: {e}")
        escolha = {}
        for ini in range(0, len(novos), 80):
            lote = novos[ini:ini + 80]
            lista = "\n".join(f"{i} | {c['titulo'][:110]} | {c['area']} | {c['horas']}h | {c['descricao'][:150]} | "
                              f"Público: {c['publico'][:110]} | Requisitos: {c['requisitos'][:110]}"
                              for i, c in enumerate(lote, 1))
            texto, uso = claude(cfg["modelo_cursos"], SISTEMA,
                                f"Instituição: {cfgf['entidade']}.\nNecessidades (id = o que é): {necessidades_para_claude()}.\n\n"
                                f"Cursos (número | título | área | horas | ementa | público | requisitos):\n{lista}", max_tokens=6000)
            custo += custo_estimado(uso, cfg["modelo_cursos"])
            for x in (extrair_json(texto) or []):
                if isinstance(x, dict) and str(x.get("n", "")).isdigit() and 1 <= int(x["n"]) <= len(lote):
                    escolha[ini + int(x["n"]) - 1] = x
        print(f"{cfgf['nome']}: {len(novos)} cursos novos; o Claude escolheu {len(escolha)}.")
        for k, c in enumerate(novos):
            estado["avaliados"][id_linha(c["chave"])] = f"{hoje} {c['titulo'][:80]}"
            x = escolha.get(k)
            if not x:
                continue
            frase_info = ""
            if fonte == "ifmg":
                try:
                    frase_info = confere_info_ifmg(c)
                except Exception as e:  # noqa: BLE001
                    print(f"  ! info {c['id']}: {e}")
                if not frase_info:
                    estado["avaliados"].pop(id_linha(c["chave"]), None)  # volta a tentar amanhã
                    continue
            evid, comp = provas(fonte, c, frase_info)
            nec = [n for n in (x.get("necessidades") or []) if n in NECESSIDADES]
            horas = re.search(r"\d+", c.get("horas") or "")
            linha = {
                "ID": id_linha(c["chave"]), "Estado": "Publicado", "Título": c["titulo"][:200], "Entidade": cfgf["entidade"],
                "Link": c["url"], "Local": "online", "Modalidade": "online", "País": "BR", "Região": "", "Cidade": "",
                "Descrição": c["descricao"], "Origem da descrição": DESCRICAO_PAGINA if c["descricao"] else "",
                "Necessidades": ", ".join(nec), "Perfis": "todos", "Condição de acesso": "",
                "Requisitos": c.get("requisitos", "")[:300], "Certificado": "desconhecido",
                "Inscrições até": "", "Início": "", "Duração": f"{horas.group(0)} horas" if horas else "",
                "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": cfgf["origem"],
                "Notas": cfgf["notas"], "Como me inscrever": cfgf["como"], **VERIFICACAO_INICIAL,
                "Nota da verificação": f"{hoje}: publicado automaticamente: curso da {cfgf['nome']}; gratuidade e lista de "
                                       f"cursos disponíveis " + (f"lidas no navegador a {c['copia']} (o site não abre a "
                                       f"partir do GitHub)." if c.get("copia") else "conferidas por código."),
                "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": evid,
                "Campos comprovados": comp, "Página do curso": c["url"]}
            if fonte == "ciee":
                linha.update({"Certificado": "gratuito", "Aviso no site": CIEE_AVISO,
                              "Destino do link": "curso | conta: cadastro do CIEE"})
                if c.get("dias") and horas:
                    linha["Duração"] = f"{horas.group(0)} horas"
                    linha["Notas"] = cfgf["notas"] + f" Prazo para concluir, segundo o catálogo: {c['dias']} dias."
            publicados.append(linha)
            historico.append(registo_historico(linha, f"Catálogo {cfgf['nome']}", "Publicado", linha, c["url"]))
            print(f"  + {c['titulo'][:60]} | {c['horas']} | {', '.join(nec)}")
    gravar_json(ESTADO, estado)
    base.atualizar("Cursos", alteracoes)
    if publicados:
        base.acrescentar("Cursos", publicados)
    if historico:
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    print(f"Plataformas Moodle: {len(alteracoes)} cursos atualizados, {len(publicados)} novos publicados. "
          f"Custo estimado: {custo:.3f} USD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
