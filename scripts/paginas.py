"""Encontrar a página própria de um curso, sem Claude.

Muitas fontes dão primeiro uma página geral (lista de cursos, página do campus, pesquisa de ofertas).
Quem clica no site tem de chegar à página DO CURSO, onde está a inscrição. Regras, iguais para todas as fontes:

- Uma página só conta como "página do curso" se o título do curso aparecer no título da página (<title>)
  ou no cabeçalho principal (<h1>; ou <h3> do título, no caso do Senac). Verificado por código.
- Se o link que temos já é a página do curso, fica esse.
- Se é uma página geral, procuram-se nela as ligações cujo texto contém o título do curso (ou cujo endereço
  contém o título escrito como nos endereços). Só se aceitam ligações para sites de confiança.
- Abre-se cada candidata e confirma-se que é mesmo a página do curso. Se ficar exatamente uma, é essa.
  Se houver várias (por exemplo, várias turmas), não se escolhe nenhuma: isso é tratado por turmas.
- Se nada se confirmar, a página do curso fica vazia e o site diz "Procurar este curso na página oficial".
"""
import html as _html
import re
import unicodedata
import urllib.parse

from comum import baixar, dominio_permitido

MAX_CANDIDATAS = 4


def chave(t):
    t = re.sub(r"(?s)<[^>]+>", " ", t or "")
    t = _html.unescape(t)
    t = re.sub(r"^\s*\d{4}\.\d+\.\d+\s*[–—-]\s*", "", t)  # código de turma do Senac
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def slug(t):
    return chave(t).replace(" ", "-")


def titulo_curto(titulo):
    """Tira o que acrescentamos ao título (ex.: "em Aracati", parênteses) para comparar com a fonte."""
    t = re.sub(r"\s*\([^)]*\)", "", titulo or "")
    t = re.sub(r"\s+(em|no|na)\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ ]*$", "", t)
    return t.strip() or titulo


def cabecalhos(bruto):
    partes = re.findall(r"(?is)<title[^>]*>(.*?)</title>", bruto)[:1]
    partes += re.findall(r"(?is)<h1[^>]*>(.*?)</h1>", bruto)[:2]
    partes += re.findall(r'(?is)<div class="content__title">\s*<h3>(.*?)</h3>', bruto)[:1]
    return [chave(p) for p in partes if chave(p)]


def e_pagina_do_curso(bruto, titulo):
    alvo = chave(titulo_curto(titulo))
    if len(alvo) < 6:
        return False
    return any(alvo in c for c in cabecalhos(bruto))


def ligacoes(bruto, base_url):
    for href, texto in re.findall(r'(?is)<a\s[^>]*href="([^"#][^"]*)"[^>]*>(.*?)</a>', bruto):
        href = _html.unescape(href).strip()
        if href.lower().startswith(("mailto:", "tel:", "javascript:", "whatsapp:")):
            continue
        yield urllib.parse.urljoin(base_url, href), chave(texto)


def candidatas(bruto, base_url, titulo):
    alvo, alvo_slug = chave(titulo_curto(titulo)), slug(titulo_curto(titulo))
    vistas, escolhidas = [], []
    for url, texto in ligacoes(bruto, base_url):
        sem_frag = url.split("#")[0].rstrip("/")
        if sem_frag == base_url.split("#")[0].rstrip("/") or sem_frag in vistas:
            continue
        caminho = urllib.parse.urlparse(url).path.lower()
        if (alvo and alvo in texto and len(texto) <= len(alvo) * 2 + 20) or (alvo_slug and alvo_slug in caminho):
            vistas.append(sem_frag)
            escolhidas.append(url.split("#")[0])
    return escolhidas


def encontrar_pagina(link, bruto, titulo, dominios, abrir=None):
    """Devolve (página do curso ou "", nota curta)."""
    abrir = abrir or (lambda u: baixar(u, timeout=30).decode("utf-8", "replace"))
    if isinstance(bruto, bytes):
        bruto = bruto.decode("utf-8", "replace")
    if e_pagina_do_curso(bruto, titulo):
        return link, "o link já é a página do curso"
    cands = [u for u in candidatas(bruto, link, titulo) if not dominios or dominio_permitido(u, dominios)]
    if not cands:
        return "", "o link leva a uma página geral e não tem ligação para a página deste curso"
    confirmadas = []
    for u in cands[:MAX_CANDIDATAS]:
        try:
            if e_pagina_do_curso(abrir(u), titulo):
                confirmadas.append(u)
        except Exception:  # noqa: BLE001
            continue
    if len(confirmadas) == 1:
        return confirmadas[0], "página do curso encontrada a partir da página geral"
    if len(confirmadas) > 1:
        return "", f"a página geral tem {len(confirmadas)} páginas para este curso (várias turmas)"
    return "", "o link leva a uma página geral e a página deste curso não foi confirmada"


# ------------------------------------------------------------------ destino do link
# Regra do projeto: quem clica num botão do site tem de saber que página vai abrir. Cada link é classificado
# e o site escreve o botão e uma nota a partir desta classificação (ver construir_site.py e app.js):
#   curso      a página do próprio curso ou turma (o título do curso está no título ou cabeçalho da página)
#   acesso     uma página de entrada (login): é preciso entrar com uma conta antes de ver a inscrição
#   lista      uma lista geral onde o curso aparece: o site diz o nome exato a procurar
#   pdf        um documento PDF (edital): o site diz onde estão os cursos
#   formulario um formulário de inscrição (Google Forms, Microsoft Forms, etc.)
#   inicio     a página inicial do site: o site diz o nome a procurar
#   geral      uma página que não fala deste curso: não serve, o curso não é publicado sozinho
FORMULARIOS = ("docs.google.com/forms", "forms.gle", "forms.office.com", "forms.microsoft.com", "typeform.com",
               "jotform.com", "survio.com", "pesquisa.", "formulario")
ACESSO_URL = r"/(login|signin|sign-in|sign_in|entrar|acessar|acesso|auth|sso|oauth|cas/login)(/|\.php|\?|$)"


def destino_do_link(url_final, bruto, titulo):
    """Devolve (tipo, nome a procurar na página ou "")."""
    if isinstance(bruto, bytes):
        if bruto[:4] == b"%PDF":
            return "pdf", ""
        bruto = bruto.decode("utf-8", "replace")
    url = (url_final or "").lower()
    if re.search(r"\.pdf($|[?#])", url):
        return "pdf", ""
    if any(f in url for f in FORMULARIOS):
        return "formulario", ""
    caminho = urllib.parse.urlparse(url).path
    so_texto = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", bruto)
    pede_senha = re.search(r'(?i)<input[^>]+type=["\']?password', bruto) and len(chave(so_texto)) < 4000
    if re.search(ACESSO_URL, caminho) or pede_senha:
        return "acesso", ""
    if e_pagina_do_curso(bruto, titulo):
        return "curso", ""
    alvo = chave(titulo_curto(titulo))
    if len(alvo) >= 6:
        # o nome tal como está escrito na página (texto de uma ligação ou de um título que contém o curso)
        for bloco in re.findall(r"(?is)<(?:a|h[1-6]|strong|b)\b[^>]*>(.*?)</(?:a|h[1-6]|strong|b)>", so_texto):
            texto = re.sub(r"\s+", " ", _html.unescape(re.sub(r"(?s)<[^>]+>", " ", bloco))).strip()
            if alvo in chave(texto) and len(texto) <= 200:
                return ("inicio" if caminho in ("", "/") else "lista"), texto
        if alvo in chave(so_texto):
            return ("inicio" if caminho in ("", "/") else "lista"), titulo_curto(titulo)
    return "geral", ""


def destino_texto(tipo, procurar="", conta="", frase=""):
    """Forma escrita na coluna «Destino do link» (legível na folha e lida de volta por ler_destino)."""
    partes = [tipo]
    if procurar:
        partes.append(f"procurar: «{procurar}»")
    if conta:
        partes.append(f"conta: {conta}")
    if frase:
        partes.append(f"frase: «{frase}»")
    return " | ".join(partes)


def ler_destino(texto):
    d = {"tipo": "", "procurar": "", "conta": "", "frase": ""}
    for i, parte in enumerate((texto or "").split(" | ")):
        parte = parte.strip()
        if i == 0:
            d["tipo"] = parte
        elif ": " in parte:
            k, v = parte.split(": ", 1)
            if k in d:
                d[k] = v.strip().strip("«»")
    return d


# Fontes lidas por leitores próprios (turmas): o destino de cada link é conhecido e foi confirmado abrindo o
# link sem sessão iniciada. REGRA: uma fonte nova de turmas só entra com a sua linha nesta tabela; sem ela,
# construir_site.py avisa e o site mostra só «Ver na página oficial».
DESTINOS_FONTES = [
    # SENAI Amazonas (26/12/2026, auditoria, conferido no navegador): a chamada pública tem uma página; a lista dos
    # cursos fica na planilha anexa e a inscrição é por formulário on-line (item 1.4)
    (r"^https://fieam\.org\.br/senai/wp-content/uploads/.+Chamada-Publica", {
        "tipo": "pdf", "forcar": True,
        "nota": "É a chamada pública, de uma página: a lista dos cursos fica na planilha anexa, citada no texto. A "
                "inscrição é pelo formulário on-line indicado no item 1.4, no período da inscrição."}),
    # Centec Academy: o link de inscrição da turma abre primeiro a página de acesso (CPF e senha) - 20/11/2026
    (r"^https://academy\.centec\.org\.br/", {
        "tipo": "acesso", "conta": "Centec Academy",
        "nota": "Se ainda não tem conta, clique em “Criar uma conta” (são pedidos CPF, RG, e-mail, endereço e "
                "telefone). Depois de entrar, a inscrição nesta turma vai abrir; se não abrir, clique de novo no botão."}),
    # GO Recife (Qualifica Recife, Prefeitura do Recife): a plataforma lista os cursos; inscrição com a conta do Conecta
    # Recife ou na própria escola - 23/11/2026
    (r"^https://gorecife\.recife\.pe\.gov\.br/cursos", {
        "tipo": "lista", "nome": "GO Recife", "conta": "conta do Conecta Recife",
        "nota": "Na lista, procure o nome do curso. Para se inscrever, entre com a conta do Conecta Recife; quem tiver dificuldade pode se inscrever na própria escola."}),
    # Treinar para Empregar (Prefeitura de Salvador): uma página por turma, com o botão de inscrição (pede cadastro e
    # envio de documentos); /cursos é a lista de todas - 23/11/2026
    (r"^https://treinarparaempregar\.salvador\.ba\.gov\.br/cursos/.", {
        "tipo": "curso", "conta": "cadastro no Treinar para Empregar",
        "nota": "Na página da turma, faça o cadastro (ou entre) e envie as fotos dos documentos pedidos. A vaga só é "
                "confirmada depois de a prefeitura conferir os documentos."}),
    (r"^https://treinarparaempregar\.salvador\.ba\.gov\.br/cursos", {
        "tipo": "lista", "nome": "Treinar para Empregar", "conta": "cadastro no Treinar para Empregar",
        "nota": "Na lista, procure o nome do curso e abra a turma para se inscrever."}),
    # Caminhos Digitais (Paraíba): a página de inscrição lista as turmas por cidade; não há página por turma - 23/11/2026
    (r"^https://caminhosdigitais\.com\.br/inscricao", {
        "tipo": "lista", "nome": "Caminhos Digitais",
        "nota": "Na página, procure a sua cidade e o curso. A inscrição pede nome, CPF, data de nascimento e telefone."}),
    # OxeTech Lab (Alagoas): não há página por turma, só a lista; inscrição on-line no site com conta (CPF) - 23/11/2026
    (r"^https://oxetech\.al\.gov\.br/oxetechlab", {
        "tipo": "lista", "nome": "OxeTech", "conta": "conta OxeTech",
        "nota": "Na lista, escolha a cidade. É preciso criar a conta no site (botão «Cadastre-se», com o CPF)."}),
    # Centec presencial: não há página por turma, só a lista geral; inscrição na unidade com o CPF - 20/11/2026
    # O botão diz «Conferir na página do Centec»: serve só para conferir, a inscrição é presencial - 23/11/2026
    (r"^https://www\.centec\.org\.br/", {
        "tipo": "lista", "nome": "Centec", "nota": "A inscrição é feita na unidade, com o CPF."}),
    # Ifap – edital do PS Proeja 2027.1 (25/11/2026): quadro de vagas na página 5, inscrição no sistema do Ifap
    (r"^https://www\.ifap\.edu\.br/documents/1317/Edital_PROEJA_2027\.pdf", {
        "tipo": "pdf", "nota": "Os cursos e as vagas estão no quadro da página 5 do edital. A inscrição é pela "
                               "internet, em processoseletivo.ifap.edu.br/ps, entrando com a conta gov.br."}),
    # Cinco fontes sem destino até 12/12/2026 (aviso da auditoria); páginas abertas no navegador nesse dia:
    # Senac PR: página própria da turma; a vaga gratuita pede-se no bloco «Programa Senac de Gratuidade», em «candidatar-se»
    (r"^https://www\.pr\.senac\.br/cursos/\?uep=\d+&tc=\d+", {
        "tipo": "curso", "nota": "Na página da turma, a vaga gratuita fica no quadro “Programa Senac de Gratuidade”: "
                                 "clique em “candidatar-se”."}),
    # Senac ES: página do curso; escolhe-se a cidade em «Selecione a localidade» e a turma tem «Inscrever-se Gratuitamente»
    (r"^https://es\.senac\.br/cursos/", {
        "tipo": "curso", "nota": "Na página do curso, escolha a cidade em “Selecione a localidade” e, na turma, clique "
                                 "em “Inscrever-se Gratuitamente”. A página também mostra formas de pagamento: elas são "
                                 "do curso pago."}),
    # Senac DF: página geral do Programa de Bolsas; as turmas estão no PDF da oferta do trimestre e a inscrição é na
    # plataforma do Senac DF (cadastro com RG, CPF e comprovante de residência)
    (r"^https://www\.df\.senac\.br/programa-de-bolsas/", {
        "tipo": "lista", "nome": "Senac DF", "conta": "conta na plataforma do Senac DF",
        "nota": "As turmas estão em “Ver as ofertas (PDF)”. A inscrição é on-line, em “Login / Cadastro”; o cadastro "
                "pede RG, CPF e comprovante de residência."}),
    # Senac PB: página do PSG com as cidades; cada cidade abre os editais, que levam à inscrição na plataforma do Senac
    (r"^https://pb\.senac\.br/programa-senac-de-gratuidade/", {
        "tipo": "lista", "nome": "Senac PB",
        "nota": "Na página, clique na cidade da turma e abra o edital do curso: o link leva à inscrição na plataforma "
                "do Senac."}),
    # Cotec (Goiás): página do curso, com as turmas por cidade em «Turmas Disponíveis» e o botão «Inscreva-se»
    (r"^https://cotec\.go\.gov\.br/curso/", {
        "tipo": "curso", "nota": "Na página do curso, confira a sua cidade em “Turmas Disponíveis” e clique em "
                                 "“Inscreva-se”."}),
    # Editais do Senac e do SENAI (MA, AC, PI): o link abre o PDF do edital
    (r"\.pdf($|[?#])", {
        # 26/12/2026 (auditoria): «na tabela do anexo, perto do fim» muitas vezes não era verdade (o curso estava na
        # página 3, na 46, ou o edital tinha uma página só); o site diz só o que vale para todos os PDFs
        "tipo": "pdf", "nota": "Procure o nome do curso no documento: no celular, use a busca do leitor de PDF (a lupa "
                               "ou «Localizar»)."}),
    # Senac Ceará: página da própria turma, com o botão «matricule-se»
    (r"^https://psg\.ce\.senac\.br/oportunidade/", {
        "tipo": "curso", "nota": "Na página da turma, use o botão “matricule-se” e entregue os documentos na "
                                 "unidade dentro do prazo."}),
    (r"^https://psg\.ce\.senac\.br/", {"tipo": "lista", "nota": ""}),
    # Senac Maranhão: página do edital do curso, com «Documentos» e o botão «Inscrição» em «Quer participar?» - 20/11/2026
    # Escola Virtual de Governo: página própria do curso (lida pela API em evg.py), com «Inscreva-se» - 21/11/2026
    (r"^https://www\.escolavirtual\.gov\.br/cursos/", {
        "tipo": "curso", "conta": "Escola Virtual de Governo",
        "nota": "Na página do curso, clique em “Inscreva-se”. Para se inscrever, entre ou crie conta na Escola "
                "Virtual de Governo (a página diz: “Entre ou crie sua conta para realizar a inscrição”)."}),
    # Escola Virtual da Fundação Bradesco: página própria do curso, com o botão "Quero me matricular" - 21/11/2026
    (r"^https://www\.ev\.org\.br/(cursos|trilhas-de-conhecimento)/", {
        "tipo": "curso", "conta": "Escola Virtual da Fundação Bradesco",
        "nota": "Na página do curso, clique em “Quero me matricular”. É preciso entrar ou criar uma conta na Escola "
                "Virtual da Fundação Bradesco (o cadastro pede nome, CPF, data de nascimento, telefone e e-mail). O curso não tem data para começar: você "
                "estuda no seu ritmo."}),
    # Sebrae: página própria do curso na loja. 26/12/2026 (auditoria, conferido no navegador): o preço aparece como
    # R$ 0,00 e o botão é «Comprar» (antes era «Inscreva-se agora»). A loja pode abrir na versão do estado.
    (r"^https://loja\.sebrae\.com\.br/[a-z0-9-]+-(?:\d{9,}|a0[a-z0-9]{14,})/?$", {
        "tipo": "curso", "conta": "conta Sebrae",
        "nota": "Na página do curso, o preço aparece como R$ 0,00. Clique em “Comprar”: é assim que a loja do Sebrae "
                "faz a inscrição gratuita, sem pagar nada. A página pode abrir na loja do Sebrae do seu estado: é o "
                "mesmo curso."}),
    # Portais de inscrição que não são a página do curso (28/12/2026, pedido do responsável depois da EJA de Fortaleza:
    # «tem que bater com o que acontece ali após o clique»). Estavam com o destino «curso» e o botão prometia a página do
    # curso; cada um foi aberto no Chrome nesse dia e a nota diz o que a pessoa encontra.
    (r"^https://matriculaonline\.sme\.fortaleza\.ce\.gov\.br/", {
        "tipo": "acesso", "conta": "Matrícula Online da Prefeitura de Fortaleza", "forcar": True,
        "nota": "A página pede o CPF do aluno (sem CPF, pede o nome, a data de nascimento e o nome da mãe). Preencha e "
                "clique em «Continuar» para seguir com o pedido de matrícula."}),
    (r"^https://ematricula\.goiania\.pontoid\.com\.br/", {
        "tipo": "inicio", "forcar": True, "procurar": "Solicitação de vagas – 2027",
        "nota": "É a Central de Vagas da Prefeitura de Goiânia, com vários serviços na mesma página."}),
    (r"^https://www\.semecti\.com\.br/?$", {
        "tipo": "inicio", "forcar": True, "procurar": "Inscrição para Vaga Escolar",
        "nota": "É o site da Secretaria Municipal de Educação de Itaquaquecetuba; a opção fica no menu do alto."}),
    (r"^https://sescler\.sescalagoas\.com\.br/", {
        "tipo": "acesso", "conta": "site do processo seletivo do Sesc Ler (Sesc Alagoas)", "forcar": True,
        "nota": "A página só mostra dois botões: clique em «Registrar» para se cadastrar ou em «Login» se já tem cadastro."}),
    (r"^https://mecidiomas\.mec\.gov\.br/", {
        "tipo": "inicio", "forcar": True, "procurar": "Pular introdução",
        "nota": "É a plataforma MEC Idiomas, que abre com uma apresentação. Depois, entre com a sua conta Gov.br."}),
    (r"^https://cadeja\.mec\.gov\.br/", {
        "tipo": "inicio", "forcar": True, "procurar": "Quero voltar a estudar",
        "nota": "É o CadEJA, do MEC, onde a pessoa registra que quer voltar a estudar. A matrícula é feita na escola."}),
    # Sectet Pará (228 cursos): o link abre o portal de matrícula já na cidade do curso, com a lista dos cursos e o
    # botão «Fazer inscrição» em cada um; não é a página de um curso só.
    (r"^https://app\.proesc\.com/matricula_online_sectet/portal/cursos", {
        "tipo": "lista", "nome": "Sectet Pará", "forcar": True,
        # O portal escreve «TÉCNICO EM ADMINISTRAÇÃO-EMI-26», e não o título do site («Técnico em Administração –
        # Abaetetuba (PSA Sectet 2027/01)»): manda-se procurar só o nome do curso, em maiúsculas (28/12/2026, M34 b).
        "cortar": r"\s+–\s.*$", "maiusculas": True,
        # dois nomes que o edital escreve de um jeito e o portal de outro (conferido no portal a 28/12/2026)
        "trocar": {"TÉCNICO EM INSTRUMENTOS MUSICAIS": "TÉCNICO EM INSTRUMENTO MUSICAL",
                   "TÉCNICO EM SECRETARIADO ESCOLAR": "TÉCNICO EM SECRETARIA ESCOLAR"},
        "nota": "A lista já abre na cidade do curso. O nome aparece seguido da forma do curso: EJATEC, EMI (integrado "
                "ao ensino médio), PROEJA ou SUB/CONCOMITANTE. Na forma que quiser, clique em «Fazer inscrição»."}),
    # Senac Roraima e SENAI Maranhão (28/12/2026, aviso «fontes sem destino conhecido» do gerador): o link da turma abre a
    # página do edital. No Senac RR (send.rr.senac.br/site/psg/curso_selecao/N) há uma linha por turma, com cidade,
    # curso e período de inscrição (senac_rr.py). Na FIEMA (fiema.org.br/edital/N/…) a página tem o título, as datas e
    # o edital em PDF (senac_ma.py).
    (r"^https://send\.rr\.senac\.br/site/psg/curso_selecao/", {
        "tipo": "lista", "nome": "Senac Roraima",
        "nota": "Na página do edital, procure a sua cidade e o nome do curso: a linha da turma mostra o período de "
                "inscrição."}),
    (r"^https://www\.fiema\.org\.br/edital/", {
        "tipo": "curso", "nome": "SENAI Maranhão",
        "nota": "É a página do edital: os cursos, as vagas e a forma de inscrição estão no documento (PDF) que a "
                "página traz."}),
    # Senac Pará, Bahia e Tocantins (27/11/2026): o link da turma abre a página da seleção (PA) ou a lista de vagas (BA,
    # TO), como descrevem senac_pa.py, senac_ba.py e senac_to.py; não há página só da turma
    (r"^https://www\.pa\.senac\.br/psg/selecao/detalhar/", {
        "tipo": "lista", "nome": "Senac Pará",
        "nota": "Na página da seleção, procure o nome do curso e use o botão «Inscrever neste curso»."}),
    (r"^https://www\.ba\.senac\.br/page/psg-consulta-de-vagas", {
        "tipo": "lista", "nome": "Senac Bahia",
        "nota": "Na consulta de vagas, escolha a unidade e procure o nome do curso."}),
    (r"^https://www\.to\.senac\.br/cursos/abertos", {
        "tipo": "lista", "nome": "Senac Tocantins",
        "nota": "Na lista de cursos abertos, procure o nome do curso."}),
    # Senac MS (27/11/2026): a consulta de vagas lista os cursos por cidade, com o edital e a forma de inscrição
    (r"^https://www\.ms\.senac\.br/Cursos/Gratuitos-PSG/Consulta-de-Vagas", {
        "tipo": "lista", "nome": "Senac Mato Grosso do Sul",
        "nota": "Na consulta de vagas, abra a sua cidade e procure o nome do curso. A inscrição é na unidade (o "
                "endereço está por baixo do curso) ou pelo formulário, quando houver o botão «Matricule-se»."}),
    # Senac AM (29/11/2026): cada publicação de abertura de vagas tem o PDF com o cronograma e o quadro de vagas
    (r"^https://am\.senac\.br/consulta-de-vaga/", {
        "tipo": "curso", "nome": "Senac Amazonas",
        "nota": "Na página da publicação, abra o PDF: o curso está no quadro de vagas (Anexo II) e as datas e o local "
                "das inscrições no cronograma (Anexo I). A inscrição é presencial na unidade."}),
    (r"^https://am\.senac\.br/programa-senac-de-gratuidade/consulta-de-vaga/", {
        "tipo": "lista", "nome": "Senac Amazonas",
        "nota": "Na consulta de vagas, procure a publicação da sua cidade com inscrições abertas e abra o PDF."}),
    # Senac AM (29/11/2026): cada publicação de abertura de vagas tem o PDF com o cronograma e o quadro de vagas
    (r"^https://am\.senac\.br/consulta-de-vaga/", {
        "tipo": "curso", "nome": "Senac Amazonas",
        "nota": "Na página da publicação, abra o PDF: o curso está no quadro de vagas (Anexo II) e as datas e o local "
                "das inscrições no cronograma (Anexo I). A inscrição é presencial na unidade."}),
    (r"^https://am\.senac\.br/programa-senac-de-gratuidade/consulta-de-vaga/", {
        "tipo": "lista", "nome": "Senac Amazonas",
        "nota": "Na consulta de vagas, procure a publicação da sua cidade com inscrições abertas e abra o PDF."}),
    # Senac Sergipe (9/12/2026, senac_se.py): cada turma tem a sua página no portal do PSG
    (r"^https://psg\.se\.senac\.br/cursos/.+", {
        "tipo": "curso", "nome": "Senac Sergipe",
        "nota": "Na página da turma, confira o período de inscrição e use «Fazer Inscrição», seguindo as instruções do portal "
                "do PSG. A seleção segue as regras do edital do PSG do Senac Sergipe."}),
    (r"^https://psg\.se\.senac\.br/cursos/?$", {
        "tipo": "lista", "nome": "Senac Sergipe",
        "nota": "Na lista de cursos do PSG, filtre pelo município e abra o curso para ver as datas e se inscrever."}),
    # Senac SC, Senac RS, Senar SC e Senar PR (29/11/2026), como descrevem senac_sc.py, senac_rs.py, senar_sc.py e
    # senar_pr.py
    (r"^https://portal\.sc\.senac\.br/curso/", {
        "tipo": "curso", "nome": "Senac Santa Catarina",
        # 26/12/2026 (auditoria; conferido no navegador e nas perguntas frequentes do PSG): a turma mostra «Curso
        # Gratuito», as vagas e «Registrar Interesse»; a matrícula é combinada com a unidade
        "nota": "Na página do curso, veja a turma da sua cidade (as vagas disponíveis estão nela). Para se inscrever, fale "
                "com a unidade do Senac, como pedem as perguntas frequentes do programa, ou use «Registrar Interesse» na "
                "turma, com nome, e-mail e telefone, para a unidade entrar em contato."}),
    (r"^https://www\.senacrs\.com\.br/hotsite/psg/", {
        "tipo": "lista", "nome": "Senac RS",
        # a «Consulta de Vagas» oficial é uma página muito pesada (41 MB, 10 s num computador; no celular, mais): fica
        # um bom tempo em «Por favor, aguarde…». O portal não tem outra lista; por isso o aviso (28/12/2026, o
        # responsável abriu e viu «meio travado»).
        "nota": "A página do Senac RS é pesada e demora a abrir: espere sair o aviso «Por favor, aguarde…». Depois, "
                "clique em «Inscrições abertas» e procure o nome do curso e a unidade. O botão «Inscreva-se» leva ao "
                "sistema de inscrição do Senac RS, com o CPF; a seleção é pela ordem das inscrições."}),
    (r"^https://sistemafaesc\.com\.br/senar/agenda-de-treinamentos/", {
        "tipo": "lista", "nome": "Senar Santa Catarina",
        "nota": "Na agenda, escolha a região no mapa e procure o curso. A inscrição é feita no sindicato rural indicado "
                "na turma."}),
    (r"^https://www\.sistemafaep\.org\.br/cursos-busca/cursos-detalhes/", {
        "tipo": "curso", "nome": "Senar Paraná",
        "nota": "Na página do curso, veja «Próximos locais e turmas». A inscrição é feita no sindicato rural da cidade "
                "(telefone e e-mail estão na turma)."}),
    (r"^https://www\.sistemafaemg\.org\.br/senar/cursos/agenda", {
        "tipo": "lista", "nome": "Senar Minas",
        "nota": "A agenda abre já filtrada pelo nome do curso. Clique no curso da sua cidade para ver as datas e o telefone "
                "do sindicato ou entidade onde se faz a inscrição."}),
    # Senar RS e Senar SP, lidos no Chrome uma vez por semana (senar_navegador.py, 29/11/2026)
    (r"^https://www\.senar-rs\.com\.br/agendas/", {
        "tipo": "curso", "nome": "Senar RS",
        "nota": "A página da turma mostra as datas, a carga horária, a idade mínima e o sindicato rural onde se faz a "
                "inscrição, com telefone e e-mail. O site só abre a partir do Brasil."}),
    (r"^https://www\.senar-rs\.com\.br/agenda", {
        "tipo": "lista", "nome": "Senar RS",
        "nota": "Na agenda, escreva o nome do curso na pesquisa e escolha o município. A inscrição é feita no sindicato "
                "rural indicado na turma. O site só abre a partir do Brasil."}),
    (r"^https://faespsenar\.com\.br/single-curso/", {
        "tipo": "curso", "nome": "Senar São Paulo",
        "nota": "Na página do curso, abra o separador «Próximas Turmas»: data, horário, município e sindicato rural. "
                "Para se inscrever, fale com o sindicato rural da turma ou use o botão «Contato»."}),
    # Senac São Paulo, bolsas integrais lidas no Chrome turma a turma (senac_sp_navegador.py, 1/12/2026)
    (r"^https://www\.sp\.senac\.br/", {
        "tipo": "curso", "nome": "Senac São Paulo",
        # 26/12/2026 (auditoria, conferido na página oficial de bolsas): o botão é «Inscrever para bolsa de estudo»
        "nota": "Na página do curso, escolha a unidade e a turma e clique em «Inscrever para bolsa de estudo». As bolsas abrem às 12h "
                "do primeiro dia de inscrição e são preenchidas por ordem de inscrição: inscreva-se cedo."}),
    # SENAI-SP, cursos livres gratuitos lidos no Chrome turma a turma (senai_sp_navegador.py, 2/12/2026)
    (r"^https://www\.sp\.senai\.br/curso/", {
        "tipo": "curso", "nome": "SENAI-SP",
        # 26/12/2026 (auditoria, conferido no navegador): a página já lista as escolas, sem «Ver unidades»; a turma
        # gratuita tem «BOLSA» e o botão «Reserve sua vaga»
        "nota": "Na página do curso, procure a escola da sua cidade e clique em «Ver turmas». As turmas gratuitas têm a "
                "marca «BOLSA» e o botão «Reserve sua vaga». Quando a turma tem a marca «Inscrição presencial», a "
                "matrícula é na secretaria da escola, por ordem de chegada, enquanto houver vagas."}),
    # 26/12/2026 (auditoria do ChatGPT): fontes em que o tipo gravado na planilha estava errado; «forcar» faz a
    # tabela valer também sobre a coluna «Destino do link»
    (r"^https://(www\.)?cursofussp\.sp\.gov\.br/", {
        "tipo": "acesso", "conta": "site do Fundo Social de SP", "forcar": True,
        "nota": "Informe o CPF e a data de nascimento, resolva o código de segurança e aceite o “Termo de Uso”. Depois, "
                "procure a turma deste curso."}),
    (r"^https://fortaleza-link-unico\.onrender\.com/", {
        "tipo": "lista", "nome": "Prefeitura de Fortaleza", "forcar": True,
        "nota": "Abra o curso, escolha a turma do seu bairro e toque em “QUERO ME INSCREVER”."}),
    (r"^https://ingresso\.ifbaiano\.edu\.br/concursos/", {
        "tipo": "pagina", "forcar": True,
        "nota": "Veja os cursos e, em “Inscrições”, confira como, onde e até quando se inscrever."}),
    (r"^https://www\.sesipr\.org\.br/eja-gratuidade/", {
        "tipo": "pagina", "forcar": True,
        "nota": "A pré-inscrição é pelo formulário de “Fale conosco”, na mesma página."}),
    # Seduc PI (26/12/2026, auditoria): a matrícula pede primeiro o município e a escola
    (r"^https://seduc\.pi\.gov\.br/ofertas/", {
        "tipo": "lista", "nome": "Seduc PI",
        "nota": "Antes de mostrar a lista, a página pede o município e a escola: escolha os dois e confira se a escola oferece o curso."}),
    (r"^https://ma\.senac\.br/editais_psg/", {
        "tipo": "curso", "nota": "É a página do edital deste curso: em “Quer participar?” está o botão “Inscrição” e "
                                 "em “Documentos” está o edital completo."}),
]


def destino_fixo(link, procurar=""):
    """Destino de um link de uma fonte conhecida (tabela acima), ou None se a fonte não estiver na tabela."""
    for padrao, d in DESTINOS_FONTES:
        if re.search(padrao, link or "", flags=re.I):
            r = {"tipo": d["tipo"], "conta": d.get("conta", ""), "nota": d.get("nota", ""), "procurar": "", "frase": ""}
            if d.get("nome"):
                r["nome"] = d["nome"]  # nome curto da fonte, para o botão «Conferir na página do …»
            if d.get("forcar"):
                r["forcar"] = True
            if d["tipo"] in ("lista", "inicio"):
                # «procurar» fixo na tabela: o que a pessoa deve clicar na página que abre (28/12/2026)
                r["procurar"] = d.get("procurar") or procurar
                if d.get("cortar") and not d.get("procurar"):
                    r["procurar"] = re.sub(d["cortar"], "", r["procurar"]).strip()
                if d.get("maiusculas") and not d.get("procurar"):
                    r["procurar"] = r["procurar"].upper()
                r["procurar"] = (d.get("trocar") or {}).get(r["procurar"], r["procurar"])
            return r
    return None
