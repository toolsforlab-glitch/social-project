"""Passo temporário (T13/T8, 10/12/2026): cria um cartão geral por escola da Fundação Bradesco com os cursos FIC
presenciais (decisão do responsável, 10/12: modelo do cartão geral do Senac RJ e do SENAI DF, M8). Lê a lista de escolas
e o catálogo de cada uma pela API pública do site (fundacao.bradesco/fic). Apagar logo a seguir."""
import html, json, os, re, secrets, sys, urllib.request, http.cookiejar
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base, gratuidade_comprovada

B = "https://fundacao.bradesco/fic"
ESTADOS = {"AC":"Acre","AL":"Alagoas","AP":"Amapá","AM":"Amazonas","BA":"Bahia","CE":"Ceará","DF":"Distrito Federal","ES":"Espírito Santo","GO":"Goiás","MA":"Maranhão","MT":"Mato Grosso","MS":"Mato Grosso do Sul","MG":"Minas Gerais","PA":"Pará","PB":"Paraíba","PR":"Paraná","PE":"Pernambuco","PI":"Piauí","RJ":"Rio de Janeiro","RN":"Rio Grande do Norte","RS":"Rio Grande do Sul","RO":"Rondônia","RR":"Roraima","SC":"Santa Catarina","SP":"São Paulo","SE":"Sergipe","TO":"Tocantins"}
FIC_INFO = "https://fundacao.bradesco/como-atuamos/formacao-inicial-e-continuada-fic"
HOJE = "2026-12-10"
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
UA = {"User-Agent": "Mozilla/5.0 (EstudarDeGraca)", "X-Requested-With": "XMLHttpRequest",
      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
def post(u): return json.loads(op.open(urllib.request.Request(u, data=b"", headers=UA), timeout=60).read().decode("utf-8"))

base = Base()
cursos_planilha = base.tabela("Cursos")
links_existentes = {(r.get("Link") or "").strip() for r in cursos_planilha}
escolas = post(B + "/AjaxRequest/ObterListaDeEscolas")
print(len(escolas), "escolas")
novos = []
for e in escolas:
    cat = post(B + "/AjaxRequest/ObterCatalogoDeCursos?p1=" + e["codigo"] + "&p2=")
    cat = [c for c in cat if not c.get("exibeMensagemVagasPreenchidas")]
    link = B + "/CatalogoCursos?" + e["codigo"]
    cidade = (e.get("cidadedescricao") or "").strip()
    print(f'{e["fundbradescodescricao"]} | {cidade}/{e["cidadeuf"]} | {len(cat)} cursos')
    if not cat or link in links_existentes:
        continue
    nomes = [f'{c["cursoDescricao"].strip()} ({str(c["cargaHoraria"]).strip()} h)' for c in cat]
    cats = {c["cursoCategoriaDescricao"] for c in cat}
    nec = ["profissao"]
    if "Tecnologia da Informação" in cats: nec.append("digital")
    if "Negócios e Empreendedorismo" in cats: nec.append("negocio")
    if any(re.search(r"libras|ingl[êe]s|espanhol", c["cursoDescricao"], re.I) for c in cat): nec.append("linguas")
    idade = min(int(c["idadeMinima"]) for c in cat if c.get("idadeMinima"))
    endereco = f'{e.get("unidadeEndereco") or ""}, {e.get("bairroDescricao") or ""}, {cidade} ({e["cidadeuf"]})'.replace(" ,", ",")
    novos.append({
        "ID": "C-" + secrets.token_hex(4), "Estado": "Publicado",
        "Título": f"Cursos gratuitos de qualificação da Fundação Bradesco em {cidade} (presenciais, inscrição na lista de interesse)",
        "Entidade": "Fundação Bradesco (cursos FIC presenciais)", "Link": link, "Local": "BR-" + e["cidadeuf"],
        "Modalidade": "presencial", "País": "BR", "Região": ESTADOS.get(e["cidadeuf"], ""), "Cidade": cidade,
        "Descrição": (f"Cursos curtos de qualificação profissional (Formação Inicial e Continuada, FIC), gratuitos e presenciais, na escola "
                      f"da Fundação Bradesco em {endereco}. Catálogo da escola em {HOJE[8:]}/{HOJE[5:7]}/{HOJE[:4]} ({len(cat)} cursos): "
                      + "; ".join(nomes) + "."),
        "Necessidades": ", ".join(nec), "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": f"Idade mínima de {idade} anos\nCada curso tem os seus pré-requisitos (escolaridade, leitura e escrita, curso anterior ou conhecimento equivalente), escritos no catálogo da escola",
        "Certificado": "", "Inscrições até": "", "Início": "", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "página oficial",
        "Notas": (f"{HOJE}: cartão geral da escola criado pelo Claude (decisão do responsável, 10/12/2026: um cartão por escola da Fundação Bradesco, "
                  "como o do Senac RJ e o do SENAI DF), a partir da lista de escolas e do catálogo da API pública do site do FIC "
                  "(AjaxRequest/ObterListaDeEscolas e ObterCatalogoDeCursos). A lista de cursos é a desse dia; atualizar a cada dois ou três meses. "
                  "Verificação automática desligada: a página monta o catálogo com JavaScript."),
        "Como me inscrever": ("1. Abra o catálogo da escola e veja os cursos e os pré-requisitos de cada um.\n"
                              "2. Faça no site o cadastro de intenção de curso (lista de interesse).\n"
                              "3. Confirme o cadastro pelo link enviado para o seu e-mail.\n"
                              "4. Aguarde ser convocado pela escola quando a turma for formada."),
        "Nota da verificação": f"{HOJE}: conferido na lista de escolas e no catálogo do site do FIC e na página «Formação Inicial e Continuada (FIC)» da Fundação Bradesco.",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
        "Impressão da página": "", "Página mudou em": "", "Próxima verificação": "",
        "Evidência": (f"gratuito: «com cursos gratuitos e presenciais voltados à qualificação profissional em todo país» ({FIC_INFO}) | "
                      f"situação: «Preenchimento do cadastro online de intenção de curso» ({B}) | "
                      f"idade: «Idade mínima de {idade} anos» ({link}) | local: «{e.get('enderecoCompleto','')}» ({B}/LocalCurso)"),
        "Campos comprovados": "situação, gratuito, idade, local", "Revisto por pessoa": "", "Mudança a rever": "FALSE",
        "O que falta confirmar": ("A inscrição é um cadastro numa lista de interesse: a escola convoca quando forma a turma, e o catálogo avisa: "
                                  "«As vagas são limitadas. A oferta do curso está sujeita à formação da turma.» A página não diz como as vagas são "
                                  "preenchidas nem quando abrem as próximas turmas."),
        "Onde se inscrever": link, "Idade mínima": str(idade), "Escolaridade mínima": "", "Renda máxima": "",
        "Prioridade CadÚnico": "", "Turno": "", "Precisa de internet": "", "Ajuda de custo ou transporte": "", "Documentos pedidos": "",
        "Antes de começar": f"Contato da escola: {e.get('unidadeNroTelefone') or ''} · {e.get('unidadeEmail') or ''}".strip(" ·"),
        "Página do curso": link, "Idade máxima": "", "Destino do link": "curso", "Origem da descrição": "resumo",
        "Matrícula (como o edital diz)": "", "Inscrições abrem em": "", "Turmas abertas (cartão geral)": "",
        "Turmas contadas em": "", "O que se contou": "", "Aviso no site": "",
    })
print(len(novos), "cartões novos; gratuidade:", {gratuidade_comprovada(r) for r in novos})
base.acrescentar("Cursos", novos)
base.guardar()
