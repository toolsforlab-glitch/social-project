"""Passo temporário (T8, 12/12/2026, rodada das capitais): Programa Trajetórias 2027, da Prefeitura de Porto Alegre com o
Senac-RS e o SENAI-RS (prefeitura.poa.br/trajetorias, conferida no Chrome a 12/12/2026). Dois cartões gerais (um por
instituição, cada uma com o seu formulário), «Por abrir» até 4/01/2027. Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
from cursos import id_curso

HOJE = "2026-12-12"
URL = "https://prefeitura.poa.br/trajetorias"
EV = [f"gratuito: «São cursos gratuitos, oferecidos pela Prefeitura de Porto Alegre» ({URL})",
      f"abertura: «As inscrições acontecem de 4 a 25 de janeiro de 2027» ({URL})",
      f"data: «As inscrições acontecem de 4 a 25 de janeiro de 2027» ({URL})",
      f"ajuda: «recebe bolsa auxílio e vale-transporte» ({URL})",
      f"idade: «Moradores de Porto Alegre a partir de 16 anos. Alguns cursos exigem 18 anos.» ({URL})"]
GRUPOS = [
    ("Senac-RS", "18 cursos, 379 vagas", "https://forms.cloud.microsoft/r/gRjqb1pchb",
     "Assistente de Marketing e Vendas (25 vagas), Auxiliar de Cozinha (16), Barbeiro (15), Corte e Costura, Ajustes e Reformas do "
     "Vestuário (20), Cuidador de Idoso (25 por turno, manhã e tarde), Depilador (15), Informática Fundamental: Office Mobile (16), "
     "Libras Básico, Intermediário e Avançado (20 cada), Manicure/Pedicure (15), Panificação, Técnicas e Bases (16), Portaria e "
     "Zeladoria (25), Produção de Conteúdos para Redes Sociais (15), Serviços Administrativos (25), Técnica para Serviços Domésticos (25), "
     "Técnicas Básicas de Confeitaria (16) e Técnicas de Serviços de Recepção Hoteleira (25)", "comercio, beleza, cozinha, digital"),
    ("SENAI-RS", "7 cursos, 200 vagas", "https://forms.gle/Y4WdKfeY7988BEnj9",
     "Costura Industrial (25 vagas), Eletricista de Automóveis (25), Instalação e Manutenção de Ar Split (25), Instalações Elétricas (25), "
     "Instalações Hidráulicas Prediais (25), Mecânica de Revisão Veicular (25) e Pintura de Obras (25 por turno, tarde e noite)", "construcao, industria"),
]
base = Base()
existentes = {r.get("ID") for r in base.tabela("Cursos")}
novas = []
for inst, resumo, form, lista, nec in GRUPOS:
    titulo = f"Programa Trajetórias 2027 em Porto Alegre: {resumo} do {inst}, com bolsa-auxílio e vale-transporte"
    cid = id_curso(URL, titulo)
    if cid in existentes:
        print("já existe:", cid); continue
    novas.append({
        "ID": cid, "Estado": "Publicado", "Título": titulo,
        "Entidade": f"Prefeitura de Porto Alegre (Programa Trajetórias, com o {inst})", "Link": URL, "Local": "BR-RS",
        "Modalidade": "presencial", "País": "BR", "Região": "Rio Grande do Sul", "Cidade": "Porto Alegre",
        "Descrição": f"Cursos gratuitos de qualificação do Programa Trajetórias, da Prefeitura de Porto Alegre, dados pelo {inst}: {lista}. Quem participa recebe bolsa-auxílio e vale-transporte.",
        "Necessidades": "profissao, emprego, " + nec, "Perfis": "todos", "Condição de acesso": "Morar em Porto Alegre",
        "Requisitos": "Morar em Porto Alegre\nTer 16 anos ou mais (alguns cursos exigem 18)\nEscolaridade a partir do ensino fundamental incompleto, conforme o curso",
        "Certificado": "desconhecido", "Inscrições até": "2027-01-25", "Início": "", "Duração": "", "Link verificado": "SIM",
        "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "página oficial",
        "Notas": f"{HOJE}: criado à mão pelo Claude (rodada das capitais, pedido do responsável) a partir da página do Programa Trajetórias. Cartão geral por instituição: cada uma tem o seu formulário; a página não dá carga horária, local nem horário de cada curso.",
        "Como me inscrever": (f"1. De 4 a 25 de janeiro de 2027, preencha o formulário do {inst}: {form}\n"
                              "2. Quem precisar de ajuda pode ir a um Espaço de Oportunidades do SINE (Rua Uruguai, 83, Centro Histórico; ou Av. Dr. Carlos Barbosa, 618, Azenha) ou à subprefeitura da sua região.\n"
                              "3. Acompanhe o resultado na página do programa. Se for selecionado, leve na matrícula documento com foto, CPF e comprovante de residência."),
        "Nota da verificação": f"{HOJE}: conferido na página oficial do Programa Trajetórias (Prefeitura de Porto Alegre).",
        "Situação das inscrições": "Por abrir", "Inscrições abrem em": "2027-01-04", "Verificar automaticamente": "FALSE",
        "Falhas seguidas do link": "0", "Evidência": " | ".join(EV), "Campos comprovados": "situação, gratuito, abertura, data, idade, ajuda",
        "Revisto por pessoa": "", "Mudança a rever": "FALSE",
        "O que falta confirmar": "A página não diz como os selecionados são escolhidos (só que têm prioridade os inscritos no CadÚnico, mulheres, jovens de 15 a 29 anos, pessoas com mais de 50 anos e outros grupos do edital), nem o valor da bolsa-auxílio, a carga horária, o local e o horário de cada curso.",
        "Onde se inscrever": form, "Idade mínima": "16", "Prioridade CadÚnico": "Sim", "Precisa de internet": "Não",
        "Ajuda de custo ou transporte": "Bolsa-auxílio e vale-transporte (a página não diz os valores)",
        "Documentos pedidos": "Na matrícula, se for selecionado: documento com foto, CPF e comprovante de residência.",
        "Página do curso": URL, "Destino do link": "curso", "Origem da descrição": "resumo",
        "Matrícula (como o edital diz)": "Inscrições de 4 a 25 de janeiro de 2027; depois, resultado na página do programa e matrícula dos selecionados.",
    })
if novas:
    base.acrescentar("Cursos", novas)
    base.guardar()
for n in novas: print("novo:", n["ID"], n["Título"])
print(len(novas), "novos")
