"""Passo temporário (T8, 13/12/2026): cursos FIC de idiomas EaD semipresencial do IFMS (Edital 080/2026, 1.º semestre
de 2027), um curso por cidade (M8, M28). Página oficial lida no Chrome sem VPN (T10); o Anexo II da página já traz a
retificação 080.1/2026 (Dourados, Inglês Básico II à noite). Os cursos Básico II ficam fora: pedem o Básico I no IFMS
ou prova de nivelamento (E3). Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
from cursos import id_curso

HOJE = "2026-12-13"
URL = ("https://selecao.ifms.edu.br/perfil/estudantes/"
       "edital-no-080-2026-cursos-de-formacao-inicial-e-continuada-de-idiomas-ead-semipresencial-2027-semestres-1-e-2")
EV = [f"gratuito: «Tanto a inscrição quanto os cursos são gratuitos.» ({URL})",
      f"data: «Período de inscrições 23/11 a 16/12/2026» ({URL})",
      f"vagas: «A seleção é feita por sorteio eletrônico, se o número de inscritos for maior que o total de vagas.» ({URL})",
      f"início: «Início das aulas para os cursos de idiomas 22 a 26/02/2027» ({URL})",
      f"duração: «Todos os cursos ofertados neste edital possuem duração de 5 (cinco) meses.» ({URL})",
      f"certificado: «O certificado de conclusão dos cursos é emitido pelo IFMS e tem validade em todo o território nacional.» ({URL})",
      f"internet: «As atividades online são realizadas no Ambiente Virtual de Aprendizagem (AVA)» ({URL})"]
REQ = {"Inglês": "Estar cursando ou ter concluído o Ensino Médio",
       "Espanhol": "Ensino Fundamental I (1º a 5º) - Completo"}
# local de atendimento de cada polo (Anexo III da página)
ATEND = {
    "Amambai": "Secretaria de Desenvolvimento Econômico, Rua Marechal Deodoro, nº 711, Centro (segunda a sexta, das 7h às 13h)",
    "Ribas do Rio Pardo": "Biblioteca do SESI, Avenida Nelson Lírio, nº 3042, Centro (segunda a sexta, das 7h às 11h e das 13h às 17h)",
    "Sidrolândia": "Escola Municipal Pedro Aleixo, Rua Santa Catarina, nº 890, Centro (segunda a sexta, das 8h às 11h30 e das 14h às 17h)",
    "São Gabriel do Oeste": "Universidade Aberta do Brasil – UAB (antiga Escola Agrícola), MS 430 (segunda, das 7h às 11h30 e das 13h às 21h30; quarta, das 7h às 11h)",
    "Nova Andradina": "Universidade Federal de Mato Grosso do Sul (UFMS), Av. Rosilene Lima Oliveira, nº 64, Bairro Universitário (segunda a sexta, das 7h às 12h e das 13h às 15h30)",
    "Naviraí": "Rua Hilda, 203, Bairro Boa Vista",
    "Paranaíba": "Av. Durval Rodrigues Lopes, 500, Centro, Paranaíba (segunda a sexta, das 7h às 11h e das 13h às 17h)",
    "Ponta Porã": "IFMS Campus Ponta Porã, Rodovia BR-463, km 14 (segunda a sexta, das 7h às 22h45)",
    "Antônio João": "Secretaria Municipal de Educação e Cultura, Rua Vitório Penzo, nº 347, Centro (segunda a sexta, das 7h às 11h e das 13h às 17h)",
    "Costa Rica": "Escola Municipal Prof. Adenocre Alexandre de Morais, Rua José da Silva Calazans, nº 172, Centro (segunda a sexta, das 7h30 às 10h30 e das 13h às 16h)",
}
for c in ("Cassilândia", "Inocência", "Paraíso das Águas"):
    ATEND[c] = ATEND["Paranaíba"]
# (curso, cidade, encontros, turno do quadro, turno no site, vagas)
CURSOS = [
    ("Inglês Básico I", "Amambai", "às segundas-feiras, à noite", "Noturno", "Noite", "25"),
    ("Espanhol Básico I", "Ribas do Rio Pardo", "às terças-feiras, à noite", "Noturno", "Noite", "30"),
    ("Inglês Básico I", "Ribas do Rio Pardo", "às segundas-feiras, à noite", "Noturno", "Noite", "30"),
    ("Espanhol Básico I", "Sidrolândia", "às terças-feiras, à noite", "Noturno", "Noite", "20"),
    ("Inglês Básico I", "Sidrolândia", "às segundas-feiras, à noite", "Noturno", "Noite", "20"),
    ("Espanhol Básico I", "São Gabriel do Oeste", "às quintas-feiras, à noite", "Noturno", "Noite", "40"),
    ("Inglês Básico I", "São Gabriel do Oeste", "às terças-feiras, à noite", "Noturno", "Noite", "40"),
    ("Inglês Básico I", "Nova Andradina", "às terças-feiras, à noite", "Noturno", "Noite", "25"),
    ("Espanhol Básico I", "Naviraí", "às quartas-feiras, à tarde", "Vespertino", "Tarde", "40"),
    ("Inglês Básico I", "Naviraí", "às terças e quintas-feiras, à tarde", "Vespertino", "Tarde", "40"),
    ("Espanhol Básico I", "Paranaíba", "às quintas-feiras, à noite", "Noturno", "Noite", "25"),
    ("Espanhol Básico I", "Paraíso das Águas", "às terças-feiras, à noite", "Noturno", "Noite", "25"),
    ("Inglês Básico I", "Paranaíba", "às quartas-feiras, à noite", "Noturno", "Noite", "25"),
    ("Inglês Básico I", "Cassilândia", "às terças-feiras, à noite", "Noturno", "Noite", "25"),
    ("Inglês Básico I", "Inocência", "às terças-feiras, à noite", "Noturno", "Noite", "30"),
    ("Espanhol Básico I", "Ponta Porã", "às quartas-feiras, à noite", "Noturno", "Noite", "25"),
    ("Inglês Básico I", "Ponta Porã", "às terças-feiras de manhã (25 vagas) ou às quintas-feiras à noite (25 vagas)", "Matutino", "Manhã, Noite", "50"),
    ("Inglês Básico I", "Antônio João", "às quintas-feiras, à noite", "Noturno", "Noite", "25"),
    ("Espanhol Básico I", "Costa Rica", "às quintas-feiras, à noite", "Noturno", "Noite", "30"),
    ("Inglês Básico I", "Costa Rica", "às terças-feiras, à noite", "Noturno", "Noite", "30"),
]
base = Base()
existentes = {r.get("ID") for r in base.tabela("Cursos")}
novas = []
for curso, cidade, encontros, turno_q, turno, vagas in CURSOS:
    lingua = curso.split()[0]
    titulo = f"{curso} (semipresencial) – IFMS em {cidade}"
    cid = id_curso(URL, titulo)
    if cid in existentes:
        print("já existe:", cid, titulo); continue
    nome = "inglês" if lingua == "Inglês" else "espanhol"
    ev = EV + [f"turno: «{turno_q}» ({URL})"]
    novas.append({
        "ID": cid, "Estado": "Publicado", "Título": titulo,
        "Entidade": "Instituto Federal de Mato Grosso do Sul (IFMS)", "Link": URL, "Local": "BR-MS",
        "Modalidade": "misto", "País": "BR", "Região": "Mato Grosso do Sul", "Cidade": cidade,
        "Descrição": (f"Curso gratuito de {nome} para iniciantes, do IFMS. As aulas são on-line, com um encontro presencial "
                      f"obrigatório {encontros}, no polo de {cidade}. Dura 5 meses e começa em fevereiro de 2027. "
                      f"São {vagas} vagas; se houver mais inscritos do que vagas, há sorteio."),
        "Necessidades": "linguas", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": REQ[lingua],
        "Certificado": "gratuito", "Inscrições até": "2026-12-16", "Início": "2027-02-22", "Duração": "5 meses",
        "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "edital",
        "Notas": (f"{HOJE}: criado à mão pelo Claude (Edital 080/2026 do IFMS, cursos FIC de idiomas EaD semipresencial; "
                  "página lida no Chrome sem VPN, regra T10; o quadro da página já traz a retificação 080.1/2026). "
                  "Os cursos Básico II ficaram fora: pedem o Básico I no IFMS ou prova de nivelamento (E3)."),
        "Como me inscrever": ("1. Até 16/12/2026, inscreva-se na Central de Seleção do IFMS (selecao.ifms.edu.br, «Página do candidato»: "
                              f"faça o cadastro, depois «Inscrições Abertas», Edital 080/2026, e escolha o polo de {cidade}, o curso e o turno). "
                              f"Sem internet, peça ajuda no polo: {ATEND[cidade]}.\n"
                              "2. Se houver mais inscritos do que vagas, há sorteio eletrônico em 05/01/2027; a primeira chamada sai em 11/01/2027.\n"
                              "3. A matrícula da primeira chamada é de 19 a 24/01/2027, pela internet (matricula.ifms.edu.br) ou no polo, com documento "
                              "com foto, CPF e comprovante da escolaridade. As aulas começam entre 22 e 26/02/2027."),
        "Nota da verificação": f"{HOJE}: conferido na página oficial do Edital 080/2026 (Central de Seleção do IFMS), no Chrome.",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
        "Evidência": " | ".join(ev), "Campos comprovados": "gratuito, data, vagas, início, duração, certificado, internet, turno",
        "Revisto por pessoa": "", "Mudança a rever": "FALSE",
        "O que falta confirmar": "",
        "Turno": turno, "Precisa de internet": "Sim",
        "Documentos pedidos": "Na matrícula: documento oficial com foto, CPF (se não estiver no documento) e comprovante da escolaridade mínima.",
        "Página do curso": URL, "Destino do link": "curso", "Origem da descrição": "resumo",
        "Matrícula (como o edital diz)": "Inscrições de 23/11 a 16/12/2026; sorteio em 05/01/2027, se preciso; matrícula da primeira chamada de 19 a 24/01/2027.",
    })
if novas:
    base.acrescentar("Cursos", novas)
    base.guardar()
for n in novas: print("novo:", n["ID"], n["Título"])
print(len(novas), "novos")
