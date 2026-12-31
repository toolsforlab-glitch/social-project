"""Rotina semanal de cursos gratuitos: o Claude pesquisa só em fontes de confiança, classifica cada curso,
e a rotina confirma que o link abre antes de o acrescentar à folha."""
import datetime
import difflib
import hashlib
import json
import os
import re
import sys

from base import NECESSIDADES_GUIA, DESCRICAO_PAGINA, DESCRICAO_RESUMO, VERIFICACAO_INICIAL, Base, carregar_config, exige_prova, hoje_iso
from comum import ErroClaude, claude, custo_estimado, dominio_permitido, extrair_json, hoje, verificar_link

ABA = "Cursos"
LOCALIZACAO = {
    "PT": {"type": "approximate", "country": "PT", "timezone": "Europe/Lisbon"},
    "BR-MA": {"type": "approximate", "country": "BR", "region": "Maranhão", "city": "São Luís", "timezone": "America/Fortaleza"},
    "BR-CE": {"type": "approximate", "country": "BR", "region": "Ceará", "city": "Fortaleza", "timezone": "America/Fortaleza"},
    "BR-AC": {"type": "approximate", "country": "BR", "region": "Acre", "city": "Rio Branco", "timezone": "America/Rio_Branco"},
    "BR-PI": {"type": "approximate", "country": "BR", "region": "Piauí", "city": "Teresina", "timezone": "America/Fortaleza"},
    "BR-PE": {"type": "approximate", "country": "BR", "region": "Pernambuco", "city": "Recife", "timezone": "America/Recife"},
    "BR-AL": {"type": "approximate", "country": "BR", "region": "Alagoas", "city": "Maceió", "timezone": "America/Maceio"},
    "BR-PB": {"type": "approximate", "country": "BR", "region": "Paraíba", "city": "João Pessoa", "timezone": "America/Fortaleza"},
    "BR-BA": {"type": "approximate", "country": "BR", "region": "Bahia", "city": "Salvador", "timezone": "America/Bahia"},
    "BR-RN": {"type": "approximate", "country": "BR", "region": "Rio Grande do Norte", "city": "Natal", "timezone": "America/Fortaleza"},
    "BR-SE": {"type": "approximate", "country": "BR", "region": "Sergipe", "city": "Aracaju", "timezone": "America/Maceio"},
    "BR-PA": {"type": "approximate", "country": "BR", "region": "Pará", "city": "Belém", "timezone": "America/Belem"},
    "BR-AM": {"type": "approximate", "country": "BR", "region": "Amazonas", "city": "Manaus", "timezone": "America/Manaus"},
    "BR-RO": {"type": "approximate", "country": "BR", "region": "Rondônia", "city": "Porto Velho", "timezone": "America/Porto_Velho"},
    "BR-RR": {"type": "approximate", "country": "BR", "region": "Roraima", "city": "Boa Vista", "timezone": "America/Boa_Vista"},
    "BR-AP": {"type": "approximate", "country": "BR", "region": "Amapá", "city": "Macapá", "timezone": "America/Belem"},
    "BR-TO": {"type": "approximate", "country": "BR", "region": "Tocantins", "city": "Palmas", "timezone": "America/Araguaina"},
    "BR-GO": {"type": "approximate", "country": "BR", "region": "Goiás", "city": "Goiânia", "timezone": "America/Sao_Paulo"},
    "BR-DF": {"type": "approximate", "country": "BR", "region": "Distrito Federal", "city": "Brasília", "timezone": "America/Sao_Paulo"},
    "BR-MT": {"type": "approximate", "country": "BR", "region": "Mato Grosso", "city": "Cuiabá", "timezone": "America/Cuiaba"},
    "BR-MS": {"type": "approximate", "country": "BR", "region": "Mato Grosso do Sul", "city": "Campo Grande", "timezone": "America/Campo_Grande"},
    "BR-SP": {"type": "approximate", "country": "BR", "region": "São Paulo", "city": "São Paulo", "timezone": "America/Sao_Paulo"},
    "BR-RJ": {"type": "approximate", "country": "BR", "region": "Rio de Janeiro", "city": "Rio de Janeiro", "timezone": "America/Sao_Paulo"},
    "BR-MG": {"type": "approximate", "country": "BR", "region": "Minas Gerais", "city": "Belo Horizonte", "timezone": "America/Sao_Paulo"},
    "BR-ES": {"type": "approximate", "country": "BR", "region": "Espírito Santo", "city": "Vitória", "timezone": "America/Sao_Paulo"},
    "BR-PR": {"type": "approximate", "country": "BR", "region": "Paraná", "city": "Curitiba", "timezone": "America/Sao_Paulo"},
    "BR-SC": {"type": "approximate", "country": "BR", "region": "Santa Catarina", "city": "Florianópolis", "timezone": "America/Sao_Paulo"},
    "BR-RS": {"type": "approximate", "country": "BR", "region": "Rio Grande do Sul", "city": "Porto Alegre", "timezone": "America/Sao_Paulo"},
}
NOMES_LOCAIS = {"BR-MA": "Maranhão", "BR-CE": "Ceará", "BR-AC": "Acre", "BR-PI": "Piauí", "BR-PE": "Pernambuco", "BR-AL": "Alagoas", "BR-PB": "Paraíba", "BR-BA": "Bahia", "BR-RN": "Rio Grande do Norte", "BR-SE": "Sergipe", "BR-PA": "Pará", "BR-AM": "Amazonas", "BR-RO": "Rondônia", "BR-RR": "Roraima", "BR-AP": "Amapá", "BR-TO": "Tocantins", "BR-GO": "Goiás", "BR-DF": "Distrito Federal", "BR-MT": "Mato Grosso", "BR-MS": "Mato Grosso do Sul", "BR-SP": "São Paulo", "BR-RJ": "Rio de Janeiro", "BR-MG": "Minas Gerais", "BR-ES": "Espírito Santo", "BR-PR": "Paraná", "BR-SC": "Santa Catarina", "BR-RS": "Rio Grande do Sul"}

SISTEMA = """Procuras cursos GRATUITOS para pessoas em situação de vulnerabilidade, para um site público \
em português. Pesquisa na web e usa só informação que encontraste nas páginas dos resultados.

Um curso só entra se cumprir TODAS estas regras:
1. É gratuito para quem o frequenta (aulas sem custo; inscrição sem custo, ou com taxa de que ainda se pode pedir isenção). Conta como gratuito um programa oficial \
que é gratuito por regra (ex.: Programa Senac de Gratuidade, cursos FIC dos institutos federais, Centec), \
mesmo que a página não o repita em cada turma. Se houver taxa de inscrição, o curso só entra se o prazo para pedir a isenção da taxa ainda estiver aberto: indica nos requisitos o valor da taxa, quem tem direito à isenção e até quando se pode pedir.
2. Está disponível agora: inscrições abertas, curso de acesso livre a qualquer momento, ou turma com data futura. \
Exclui cursos com inscrições já encerradas ou de anos anteriores. Um programa que abre inscrições \
regularmente (ex.: matrículas todos os meses) conta como disponível se a página mais recente for deste ano: \
diz nos requisitos quando costumam abrir as inscrições.
3. É de nível iniciante ou não exige formação anterior difícil (indica os requisitos que existirem).
4. É de uma entidade de confiança (organismo público, universidade, instituto federal, Sistema S, ONG reconhecida).
4b. É aberto ao público em geral. Exclui cursos condicionados a ter um emprego ou vínculo de trabalho: só para \
servidores públicos, funcionários de um órgão ou de uma empresa, trabalhadores de uma categoria ou associados \
(ex.: escolas de governo como a Egape, universidades corporativas). O objetivo do site é servir quem não tem \
recursos ou está em situação de vulnerabilidade (regra do responsável, 23/11/2026). Cursos só para alunos da \
rede pública ou da EJA (ex.: Trilhatec, em Pernambuco) PODEM entrar: não dependem de emprego. Nesse caso, diz \
para quem é em "exclusivo_para" (ex.: "Só para alunos da rede pública estadual").
4c. Cursos de igrejas, paróquias, congregações, centros religiosos, pastorais, Cáritas e ONGs entram com a mesma \
regra: gratuitos e abertos a qualquer pessoa. NÃO entram se exigirem ser membro da igreja ou da organização, \
frequentar culto, missa, catequese ou outra atividade religiosa, ou se forem de formação religiosa (regra do \
responsável, 23/11/2026).
4d. NÃO entram cursos cuja ENTRADA exige prova: prova objetiva ou escrita, vestibular, nota do ENEM, exame de \
seleção ou teste seletivo (regra do responsável, 23/11/2026), e também redação, entrevista de nível ou de \
conhecimento e análise de currículo (24/11/2026): nada que obrigue a disputar a vaga mostrando que se sabe mais. \
Seleção por ordem de inscrição, sorteio, entrevista só de orientação ou prioridade por renda pode entrar. Pertencer a um grupo (baixa renda, CadÚnico, mulheres, pessoas LGBTQIA+, migrantes, \
pessoas com deficiência, jovens, pessoas idosas) NÃO é prova: esses cursos entram, com o grupo em "exclusivo_para". \
Cursos que PREPARAM para o vestibular, o Enem, o Encceja ou concursos públicos (pré-vestibular, cursinho popular, \
preparatório) podem entrar: o que conta é como se entra no próprio cursinho (regra do responsável, 23/12/2026). Excluir \
os que cobram mensalidade, material ou taxa sem isenção, os de faculdades particulares e empresas que usam o curso \
grátis para vender planos, e os sites comerciais de concursos e bancos de questões.
4e. NÃO entram cursos com certificado pago, mesmo que o curso seja gratuito: «ou é grátis ou não é» (regra do \
responsável, 24/11/2026). Curso gratuito sem certificado pode entrar. \
4f. Oficinas, workshops e minicursos gratuitos também entram, com as mesmas regras, se tiverem 4 horas ou mais \
(regra do responsável, 29/11/2026). Põe a carga horária em "duracao" (ex.: "4 horas") ou, se a página só der o \
horário, escreve-o tal como está (ex.: "das 8h às 12h"). Diz sempre se há certificado (com certificado, sem certificado \
ou não informado). Palestras, encontros, rodas de conversa e eventos de poucas horas sem carga de pelo menos 4 horas não entram.
5. O link veio dos resultados da pesquisa e é a página PRÓPRIA deste curso (ou desta turma, ou do edital deste \
curso), onde a pessoa se inscreve. Não uses a página geral com a lista de cursos, a página inicial do campus ou \
uma página de pesquisa: abre a lista e usa o link do curso. Exceção: no Senac PSG (psg.ce.senac.br) usa a lista \
de oportunidades, porque as turmas de cada curso são lidas à parte. Se só encontraste o curso numa notícia, procura a página oficial; se não a encontrares, \
usa o link da notícia.

Não incluas cursos do Programa Senac de Gratuidade do Ceará (psg.ce.senac.br) nem da Rede CVT / Centec \
(centec.org.br), nem editais do Programa Senac de Gratuidade do Maranhão (ma.senac.br), do Acre (portal.ac.senac.br) e do Piauí \
(psg.pi.senac.br), nem editais do Programa SENAI de Gratuidade Regimental do Maranhão (fiema.org.br) e do Piauí \
(fiepi.com.br, cursos técnicos de gratuidade), nem editais de gratuidade do SENAI Pernambuco \
(pe.senai.br/editais e os PDFs em pe.senai.br/wp-content/uploads), nem editais do Senac Alagoas \
(psg.al.senac.br), nem editais de gratuidade do SENAI Alagoas (al.senai.br/edital-gratuidade e os PDFs em \
al.senai.br/wp-content/uploads), nem turmas do OxeTech Lab (oxetech.al.gov.br/oxetechlab), nem turmas do Caminhos Digitais \
(caminhosdigitais.com.br), nem cursos presenciais do Qualifica Recife na plataforma GO Recife (gorecife.recife.pe.gov.br), nem turmas do Treinar para Empregar da Prefeitura de Salvador (treinarparaempregar.salvador.ba.gov.br), nem as bolsas do processo seletivo dos cursos técnicos do SENAI Bahia \
(tecnico.senaibahia.com.br): esses são lidos à \
parte, diretamente das páginas e documentos oficiais.

Na dúvida sobre um pormenor, inclui o curso e põe null nesse campo, em vez de o excluir.

NUNCA DEDUZAS. Cada campo só tem valor se a página o disser explicitamente para ESTE curso; senão é null. \
Não uses a data de início das aulas nem datas de etapas de um edital como data limite de inscrição. \
Não concluas que um curso é gratuito só porque a entidade costuma ter cursos gratuitos: nesse caso escreve \
"Confirmar se é gratuito" nos requisitos. Não juntes dados de turmas ou ofertas diferentes no mesmo curso.

Escreve em LINGUAGEM SIMPLES, para quem lê pouco:
- "titulo": nome curto do curso, sem repetir a entidade nem siglas de programas (ex.: "Auxiliar de cozinha").
- "descricao": 1 frase com menos de 20 palavras, palavras do dia a dia, sem siglas sem explicação, a dizer o \
que se aprende SÓ com os temas que a fonte nomeia (não acrescentes temas). Acrescenta uma 2.ª frase sobre para \
que serve o curso SÓ se a fonte o disser; nunca escrevas utilidades que a fonte não diz (ex.: "ajuda no dia a \
dia", "abre portas no mercado"). Para cursos no Brasil escreve em português do Brasil; em Portugal, \
em português de Portugal; online, em português neutro. Nunca rotules as pessoas (não escrevas "para \
pessoas vulneráveis", "para pobres"); descreve o curso.
- "exclusivo_para": se o curso só aceita um grupo (ex.: "Só para mulheres", "Dos 18 aos 29 anos", \
"Para quem mora em Fortaleza"), escreve isso de forma respeitosa; senão null.
- "requisitos": o que é preciso para entrar (ex.: "Ter CPF", "Ter 16 anos ou mais", "Ter o ensino fundamental"), ou null.
- "certificado": "gratuito", "pago", "sem certificado" ou "desconhecido".
- "necessidades": ids da lista dada a que o curso responde (um ou mais).
- "perfis": ids da lista interna de perfis SÓ se a página disser que o curso é feito para esse grupo, só o aceita, \
ou reserva vagas ou dá prioridade a esse grupo; senão ["todos"]. Nunca deduzas pelo tema do curso. (A verificação \
confirma depois com a frase da página e apaga o que não estiver escrito.)
- Datas no formato AAAA-MM-DD, ou null se não souberes. Não inventes nada."""

CAMPOS = ["titulo", "entidade", "url", "modalidade", "pais", "regiao", "cidade", "descricao", "exclusivo_para",
          "requisitos", "certificado", "necessidades", "perfis", "inscricoes_ate", "inicio", "duracao"]


def ler_data(valor):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(valor or ""))
    if not m:
        return ""
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError:
        return ""


def id_curso(url, titulo):
    return "C-" + hashlib.sha1((url + "|" + titulo.strip().lower()).encode()).hexdigest()[:8]


def pedido_para(tarefa, cfg):
    local = tarefa["local"]
    guia = dict(NECESSIDADES_GUIA)
    necessidades = "; ".join(f"{n['id']} = {guia.get(n['id'], n['rotulo'])}" for n in cfg["necessidades"])
    perfis = ", ".join(cfg["perfis_internos"])
    if local == "online":
        onde = ('Cursos 100% online. "modalidade": "online". "pais": "PT", "BR" ou "Internacional" conforme a '
                'entidade. "regiao" e "cidade": null.')
    elif local == "PT":
        onde = ('Cursos presenciais (ou mistos) em Portugal. "modalidade": "presencial" ou "misto". "pais": "PT". '
                '"regiao": o distrito; "cidade": o concelho ou localidade.')
    else:
        estado = NOMES_LOCAIS.get(local, local)
        onde = (f'Cursos presenciais (ou mistos, ou online só para quem mora no estado) no {estado}, Brasil, '
                f'incluindo cidades do interior. "modalidade": "presencial", "misto" ou "online". "pais": "BR". '
                f'"regiao": "{estado}"; "cidade": o município (ou null se for em todo o estado).')
    return (
        f"Data de hoje: {hoje().isoformat()}.\n\nProcura: {tarefa['pedido']}.\n{onde}\n\n"
        f"Lista de necessidades (ids): {necessidades}.\nLista interna de perfis (ids): {perfis}.\n\n"
        f"Devolve no máximo {cfg['max_por_pesquisa']} cursos, os melhores e mais úteis. "
        "Se não encontrares nenhum que cumpra as regras, devolve uma lista vazia e, antes do JSON, uma única linha "
        "começada por MOTIVO: com a razão principal (por exemplo: só havia inscrições já fechadas; os sites "
        "oficiais não abriram; só encontrei cursos pagos; só notícias sem página oficial).\n"
        "Não escrevas outras explicações nem listas de candidatos recusados: responde só com o JSON entre "
        "<json></json>, uma lista de objetos com estes campos:\n" + ", ".join(CAMPOS))


def normalizar(c, tarefa, cfg, dominios):
    if not isinstance(c, dict):
        return None, "formato inválido"
    url = (c.get("url") or "").strip()
    if not url.startswith("http"):
        return None, "sem link"
    if not dominio_permitido(url, dominios):
        return None, f"domínio fora da lista ({url})"
    titulo = (c.get("titulo") or "").strip()
    if not titulo:
        return None, "sem título"
    inscricoes = ler_data(c.get("inscricoes_ate"))
    if inscricoes and inscricoes < hoje_iso():
        return None, "inscrições encerradas"
    prova = exige_prova(" ".join(str(c.get(k) or "") for k in ("titulo", "descricao", "requisitos", "exclusivo_para")))
    if prova:
        return None, f"a entrada exige prova («{prova[:120]}»)"
    ids_nec = {n["id"] for n in cfg["necessidades"]}
    local = tarefa["local"]
    modalidade = c.get("modalidade") if c.get("modalidade") in ("online", "presencial", "misto") else \
        ("online" if local == "online" else "presencial")
    pais = c.get("pais") if c.get("pais") in ("PT", "BR", "Internacional") else \
        ("PT" if local == "PT" else "BR" if local.startswith("BR") else "Internacional")
    return {
        "Título": titulo[:200], "Entidade": (c.get("entidade") or "").strip()[:150], "Link": url,
        "Local": local, "Modalidade": modalidade, "País": pais,
        "Região": c.get("regiao") or "", "Cidade": c.get("cidade") or "",
        "Descrição": (c.get("descricao") or "").strip()[:400],
        "Origem da descrição": DESCRICAO_RESUMO if (c.get("descricao") or "").strip() else "",
        "Necessidades": ", ".join(n for n in (c.get("necessidades") or []) if n in ids_nec),
        "Perfis": ", ".join(p for p in (c.get("perfis") or []) if p in cfg["perfis_internos"]) or "todos",
        "Condição de acesso": c.get("exclusivo_para") or "", "Requisitos": c.get("requisitos") or "",
        "Certificado": c.get("certificado") if c.get("certificado") in ("gratuito", "pago", "sem certificado") else "desconhecido",
        "Inscrições até": inscricoes, "Início": ler_data(c.get("inicio")), "Duração": c.get("duracao") or "",
    }, None


def procurar_existente(curso, existentes):
    """Mesmo ID, ou mesmo link com título muito parecido."""
    cid = id_curso(curso["Link"], curso["Título"])
    if cid in existentes["por_id"]:
        return existentes["por_id"][cid]
    for r in existentes["por_link"].get(curso["Link"], []):
        a, b = r["Título"].lower().strip(), curso["Título"].lower().strip()
        # mesmo link e título parecido, ou um título dentro do outro: é o mesmo curso
        if difflib.SequenceMatcher(None, a, b).ratio() >= 0.8 or (len(min(a, b, key=len)) >= 12 and (a in b or b in a)):
            return r
    # o mesmo curso noticiado por dois jornais (links diferentes): mesmo local, mesma entidade e um título
    # que começa pelo outro ("Inglês" / "Inglês para iniciantes")
    marcas = _marcas(curso.get("Entidade"))
    b = curso["Título"].lower().strip()
    for r in existentes.get("todos", []):
        if r.get("Local") != curso.get("Local") or r.get("Estado") in ("Expirado",) or not marcas & _marcas(r.get("Entidade")):
            continue
        a = r["Título"].lower().strip()
        if a == b or (len(min(a, b, key=len)) >= 6 and (a.startswith(b) or b.startswith(a))):
            return r
    return None


_GENERICAS = {"instituto", "federal", "estadual", "educação", "educacao", "profissional", "tecnológica", "tecnologica",
              "governo", "prefeitura", "secretaria", "escola", "virtual", "programa", "acre", "ceará", "ceara",
              "maranhão", "maranhao", "brasil", "nacional", "centro", "fundação", "fundacao", "serviço", "servico"}


def _marcas(entidade):
    """Palavras que identificam a entidade (siglas e nomes próprios), sem as genéricas."""
    return {p for p in re.findall(r"[a-zà-ú]{4,}", (entidade or "").lower()) if p not in _GENERICAS}


# Frequência de cada pesquisa (decisão do responsável, 5/12/2026: «o que atualiza com mais frequência e traz novidades
# fica quinzenal; o mais vazio e esparso, mensal»). Substitui o rodízio fixo de 30/11/2026.
# - quinzenal: a pesquisa trouxe cursos novos numa das 2 últimas corridas;
# - mensal: não trouxe nada em 2 corridas seguidas; sem histórico, os tipos de baixo rendimento medidos de 15/11 a 30/11
#   (PcD, idades, igrejas e ONGs, públicos prioritários, mulheres, LGBTQIA+, igualdade racial, Sistema S, interior,
#   universidades: 0,0 a 0,2 cursos por corrida, contra 0,5 a 1,1 das notícias, das prefeituras e dos cursos on-line).
# As mensais correm em metade das corridas quinzenais (metade fixa pelo nome da pesquisa), ou seja, uma vez por mês.
# Uma pesquisa mensal que volte a trazer cursos passa sozinha a quinzenal.
RENDIMENTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "pesquisas_rendimento.json")
# 31/12/2026 (corte de gasto aprovado pelo responsável): as 27 pesquisas «igrejas-ongs» foram desligadas na aba
# «Pesquisas de cursos» (85 corridas de 24/11 a 28/12, 1 curso achado); «concursos» (pedido de 23/12, só uma corrida até
# agora, nenhum curso) passa a mensal até a revisão de 29/01/2027.
BAIXO_RENDIMENTO = ("pcd", "idades", "igrejas-ongs", "publicos-prioritarios", "mulheres", "lgbtqia", "igualdade-racial",
                    "sistema-s", "interior", "ifce-universidades", "concursos")


def ler_rendimento():
    try:
        return json.load(open(RENDIMENTO, encoding="utf-8"))
    except (OSError, ValueError):
        return {"pesquisas": {}}


def frequencia(tid, historico):
    ultimas = historico.get(tid, [])
    if any(n > 0 for _, n in ultimas[-2:]):
        return "quinzenal"
    if len(ultimas) >= 2:
        return "mensal"
    tipo = tid.split("-", 1)[1] if "-" in tid else tid
    return "mensal" if tipo in BAIXO_RENDIMENTO else "quinzenal"


def rodizio(tarefas, hoje=None, historico=None):
    hoje = hoje or datetime.date.today()
    historico = ler_rendimento()["pesquisas"] if historico is None else historico
    vez = (hoje.toordinal() // 14) % 2
    mensais = [t["id"] for t in tarefas if frequencia(t["id"], historico) == "mensal"]
    fora = [i for i in mensais if int(hashlib.sha1(i.encode()).hexdigest(), 16) % 2 != vez]
    print(f"Frequência: {len(tarefas) - len(mensais)} pesquisas quinzenais e {len(mensais)} mensais "
          f"({len(mensais) - len(fora)} correm desta vez).")
    if fora:
        print(f"Mensais que ficam para a próxima: {', '.join(fora)}.")
    return [t for t in tarefas if t["id"] not in fora]


# Sites da aba de sites de confiança que a pesquisa na web da API recusa («The following domains are not accessible to
# our user agent»): ficam fora da lista de cada pesquisa (13/12/2026; continuam válidos como fonte na verificação).
DOMINIOS_RECUSADOS_API = {"estadao.com.br", "correiodopovo.com.br"}

# 23/12/2026 (pedido do responsável): pré-vestibulares populares, preparação para o Encceja e preparatórios para
# concursos públicos. Estes cursos são quase sempre de projetos de extensão de universidades e institutos que não estão
# na aba de sites de confiança, de prefeituras, de defensorias e de ONGs conhecidas: nestas pesquisas a lista do estado
# ganha os domínios públicos brasileiros (gov.br, edu.br, def.br, jus.br, mp.br, leg.br) e as redes de cursinhos
# populares. As regras de sempre continuam (gratuito, sem prova, página oficial com prazo; F4: notícia é só pista).
DOMINIOS_EXTRA_POR_TIPO = {
    "pre-vestibular": ["gov.br", "edu.br", "def.br", "educafro.org.br", "redeemancipa.org.br"],
    "concursos": ["gov.br", "edu.br", "def.br", "jus.br", "mp.br", "leg.br"],
}


def dominios_da_pesquisa(tarefa, cfg):
    base_dom = [d for d in cfg["dominios"].get(tarefa["local"], []) if d not in DOMINIOS_RECUSADOS_API]
    tipo = tarefa["id"].split("-", 1)[1] if "-" in tarefa["id"] else ""
    extra = DOMINIOS_EXTRA_POR_TIPO.get(tipo, [])
    return base_dom + [d for d in extra if d not in base_dom]


def guardar_rendimento(resultados, hoje_txt):
    dados = ler_rendimento()
    for tid, n in resultados.items():
        lista = [x for x in dados["pesquisas"].get(tid, []) if x[0] != hoje_txt] + [[hoje_txt, n]]
        dados["pesquisas"][tid] = lista[-4:]
    dados["pesquisas"] = dict(sorted(dados["pesquisas"].items()))
    with open(RENDIMENTO, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)


def main():
    base = Base()
    cfg_total = carregar_config(base)
    cfg = cfg_total["cursos"]
    modelo = cfg_total.get("modelo_cursos", "claude-haiku-5-5")
    descoberta = cfg.get("dominios_descoberta", set())

    registos = base.tabela(ABA)
    existentes = {"por_id": {r["ID"]: r for r in registos if r.get("ID")}, "por_link": {},
                  "todos": [r for r in registos if r.get("ID")]}
    for r in registos:
        existentes["por_link"].setdefault(r.get("Link", ""), []).append(r)

    tarefas = cfg["pesquisas"]
    so = os.environ.get("TAREFAS", "").strip()
    if so:
        tarefas = [t for t in tarefas if t["id"] in so.split(",")]
    else:
        tarefas = rodizio(tarefas)
    print(f"Pesquisas ativas: {', '.join(t['id'] for t in tarefas) or 'nenhuma'}")

    hoje_txt = hoje_iso()
    novos, alteracoes, falhas, custo_total, pesquisas_web = [], [], 0, 0.0, 0
    resultados = {}
    for t in tarefas:
        dominios = dominios_da_pesquisa(t, cfg)
        if not dominios:
            print(f"\n== {t['id']} == sem sites de confiança para {t['local']}; ignorada")
            continue
        ferramenta = {"type": "web_search_20250305", "name": "web_search",
                      "max_uses": cfg.get("max_pesquisas_web", 4), "allowed_domains": dominios}
        if t["local"] in LOCALIZACAO:
            ferramenta["user_location"] = LOCALIZACAO[t["local"]]
        print(f"\n== {t['id']} ==")
        try:
            try:
                texto, uso = claude(modelo, SISTEMA, pedido_para(t, cfg), max_tokens=16000, ferramentas=[ferramenta])
            except ErroClaude as e:
                # 13/12/2026: a API recusa alguns sites («not accessible to our user agent») e a pesquisa inteira falhava
                # (todas as de SP e RS a 7/12, por estadao.com.br e correiodopovo.com.br). Tira esses e tenta uma vez mais.
                recusados = re.findall(r"'([a-z0-9.-]+\.[a-z]{2,})'", str(e)) if "not accessible to our user agent" in str(e) else []
                if not recusados:
                    raise
                print(f"  a API recusa {', '.join(recusados)}; pesquisa repetida sem esses sites (ponha-os em DOMINIOS_RECUSADOS_API)")
                ferramenta["allowed_domains"] = [d for d in ferramenta["allowed_domains"] if d not in recusados]
                texto, uso = claude(modelo, SISTEMA, pedido_para(t, cfg), max_tokens=16000, ferramentas=[ferramenta])
        except ErroClaude as e:
            print(f"  ERRO: {e}")
            falhas += 1
            continue
        custo = custo_estimado(uso, modelo)
        custo_total += custo
        pesquisas_web += uso.get("pesquisas_web", 0)
        lista = extrair_json(texto)
        resultados[t["id"]] = 0
        if not isinstance(lista, list):
            print(f"  Sem JSON válido. Fim da resposta: {texto[-400:]!r}")
            continue
        print(f"  {len(lista)} propostos | {uso.get('pesquisas_web', 0)} pesquisas | custo ≈ {custo} USD")
        if not lista:
            motivo = re.search(r"MOTIVO:\s*(.+)", texto)
            print(f"  motivo: {motivo.group(1).strip()[:300] if motivo else 'não indicado'}")
        for c in lista:
            curso, motivo = normalizar(c, t, cfg, dominios)
            if not curso:
                print(f"  - recusado: {motivo}")
                continue
            antigo = procurar_existente(curso, existentes)
            if antigo:
                if antigo.get("_linha") and antigo.get("Estado") not in ("Oculto", "Expirado"):
                    alteracoes.append((antigo["_linha"], {"Última verificação": hoje_txt}))
                print(f"  = já existe ({antigo.get('Estado')}): {antigo['Título']}")
                continue
            estado_http = verificar_link(curso["Link"])
            if estado_http in (404, 410) or (400 <= estado_http < 500 and estado_http not in (401, 403, 405, 429)):
                print(f"  - recusado: link não abre ({estado_http}) {curso['Link']}")
                continue
            curso["Link verificado"] = "SIM" if 200 <= estado_http < 400 else "NÃO"
            notas = []
            if dominio_permitido(curso["Link"], descoberta):
                notas.append("Link de notícia: procurar a página oficial da inscrição.")
            if curso["Link verificado"] == "NÃO":
                notas.append(f"O link não respondeu à verificação automática ({estado_http}).")
            inicio = str(curso.get("Início") or "")
            if inicio and inicio < hoje_txt and not curso.get("Inscrições até"):
                notas.append(f"A turma começou a {inicio}: confirmar se ainda aceita inscrições.")
            curso.update({
                "ID": id_curso(curso["Link"], curso["Título"]),
                "Estado": "Rever" if notas else "Novo",
                "Primeiro visto": hoje_txt, "Última verificação": hoje_txt, "Origem": "rotina",
                "Notas": " ".join(notas), "Como me inscrever": "", "Nota da verificação": "",
                **VERIFICACAO_INICIAL,
                "O que falta confirmar": "Ainda não verificado na página oficial.",
            })
            novos.append(curso)
            existentes["por_id"][curso["ID"]] = curso
            existentes["por_link"].setdefault(curso["Link"], []).append(curso)
            existentes["todos"].append(curso)
            resultados[t["id"]] += 1
            print(f"  + [{curso['Estado']}] {curso['Título']} — {curso['Entidade']}")

    # expirar: inscrições passadas, ou cursos da rotina que deixaram de aparecer há muito tempo
    corte = (hoje() - datetime.timedelta(days=cfg.get("dias_validade", 60))).isoformat()
    expirados = 0
    for r in registos:
        if r.get("Estado") not in ("Novo", "Publicado", "Rever"):
            continue
        fim = ler_data(r.get("Inscrições até"))
        visto = ler_data(r.get("Última verificação")) or ler_data(r.get("Primeiro visto"))
        # sem prazo de inscrição, um curso com data de início já passada também expira (não se aplica aos
        # cursos acompanhados turma a turma, Senac e Centec, que têm regra própria)
        por_turmas = any(f in (r.get("Link") or "") for f in ("psg.ce.senac.br", "centec.org.br/cursos-formacao",
                                                               "ma.senac.br/editais-psg", "portal.ac.senac.br/psg",
                                                 "fiema.org.br/editais/11", "psg.pi.senac.br",
                                                 "cursos-nivel-medio-senai-gratuidade"))
        inicio = ler_data(r.get("Início"))
        comecou = not fim and inicio and inicio < hoje_txt and not por_turmas
        if (fim and fim < hoje_txt) or comecou or (r.get("Origem") == "rotina" and visto and visto < corte):
            alteracoes.append((r["_linha"], {"Estado": "Expirado"}))
            expirados += 1

    base.atualizar(ABA, alteracoes)
    base.acrescentar(ABA, novos)
    base.guardar()
    if resultados:
        guardar_rendimento(resultados, hoje_txt)
    print(f"\nResumo: {len(novos)} novos, {expirados} expirados.")
    print(f"Pesquisas web: {pesquisas_web} | custo estimado: {round(custo_total, 3)} USD")
    return 1 if tarefas and falhas == len(tarefas) else 0


if __name__ == "__main__":
    sys.exit(main())
