"""Temporário (28/11/2026): cursos do Programa Autonomia e Renda Petrobras no Sul (IFSul edital 169/2026; Firjan SESI/SENAI RS 043.2026 e PR 042.2026)."""
import re, subprocess, sys, tempfile, urllib.request
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}


def pdf_texto(url):
    d = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(d); f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout


def conferir(url, frases):
    try:
        t = pdf_texto(url)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"não abriu {url}: {e}")
    falta = [k for k, v in frases.items() if not citacao_valida(v, t)]
    if falta:
        sys.exit(f"frases não encontradas em {url}: {falta}")
    return {k: "conferida por código (pdftotext)" for k in frases}


def evid(url, frases, v):
    return [f"{k}: «{x}» ({url}; {v[k]})" for k, x in frases.items()]


novos = []
# ---------- IFSul Sapucaia do Sul, edital FAIFSul 169/2026 ----------
ED = "https://www.faifsul.org/manager/uploads/editaisfiles/edital-faifsul-n-169-2026-a-r-767.pdf"
INSC = "https://ifs.estudante.autonomiaerenda.com.br/edital/74"
F = {"gratuito": "O Programa Autonomia e Renda Petrobras oferecerá, gratuitamente, Cursos de Qualificação Profissional",
     "data": "no período de 12/11 até às 23h59min do dia 09/12/2026",
     "vagas": "A seleção dos candidatos será realizada por meio de Sorteio Público Eletrônico.",
     "escolaridade": "o candidato deve possuir, no mínimo, Ensino Fundamental I (1º ao 5º ano) completo",
     "idade": "o candidato deve ter 18 (dezoito) anos ou mais de idade",
     "público": "pessoas sem vínculo formal de emprego ou de baixa renda",
     "ajuda": "Os estudantes receberão auxílio para a permanência no valor de R$ 660,00 (seiscentos e sessenta reais) mensais, durante todo o curso."}
v = conferir(ED, F)
T = "Caldeireiro – IFSul Sapucaia do Sul (Programa Autonomia e Renda Petrobras)"
i = id_curso(ED + "#caldeireiro", T)
if i not in ids:
    novos.append({"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Instituto Federal Sul-rio-grandense (IFSul) – Câmpus Sapucaia do Sul, com a FAIFSul e a Petrobras",
        "Link": ED, "Página do curso": ED, "Destino do link": "pdf", "Local": "BR-RS", "Modalidade": "presencial", "País": "BR",
        "Região": "Rio Grande do Sul", "Cidade": "Sapucaia do Sul",
        "Descrição": ("Curso gratuito de Caldeireiro (512 horas, cerca de 9 meses) no IFSul de Sapucaia do Sul, com duas turmas de 35 vagas: "
                      "uma de manhã e outra à tarde. Quem estuda recebe bolsa de R$ 660 por mês (R$ 858 para mães de filhos até 11 anos) "
                      "e auxílio-alimentação de até R$ 300 por mês, com frequência mínima. As vagas são sorteadas, sem prova. A prioridade é "
                      "para moradores de Canoas, Esteio e Sapucaia do Sul com renda familiar de até meio salário mínimo por pessoa; quem não se "
                      "enquadra fica no cadastro de reserva. As aulas começam a 9 de março de 2027."),
        "Origem da descrição": "Resumo", "Necessidades": "profissao, emprego", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": ("ter 18 (dezoito) anos ou mais de idade\n"
                       "possuir, no mínimo, Ensino Fundamental I (1º ao 5º ano) completo e ser morador da área de abrangência das operações da Petrobras, conforme Quadro III (Canoas, Esteio, Sapucaia do Sul)"),
        "Idade mínima": "18", "Escolaridade mínima": "Ensino Fundamental I (1º ao 5º ano) completo",
        "Renda máxima": "meio salário mínimo per capita (prioridade)", "Turno": "manhã ou tarde",
        "Ajuda de custo ou transporte": "Bolsa de R$ 660,00 por mês (R$ 858,00 para mulheres com filhos até 11 anos e 11 meses) e auxílio-alimentação de até R$ 300,00 por mês, com frequência mínima.",
        "Documentos pedidos": "Na matrícula: documento de identidade com foto, CPF, comprovante de residência, comprovante de escolaridade, foto 3x4, comprovante de conta bancária no próprio CPF, comprovação de renda (Anexo I) e cadastro no gov.br.",
        "Certificado": "desconhecido", "Inscrições até": "2026-12-09", "Início": "2027-03-09", "Duração": "9 meses (512 horas)",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (edital FAIFSul 169/2026, lido na lista de editais de autonomiaerenda.com.br).",
        "Como me inscrever": ("1. Até 09/12/2026, às 23h59, inscreva-se pela internet no Portal Autonomia e Renda: autonomiaerenda.com.br/editais → «Edital FAIFSul nº 169/2026/A&R - IFSul (Sapucaia do Sul)» → «Inscreva-se». Escolha a turma da manhã ou da tarde (só pode escolher uma).\n"
                              "2. A 15/12 sai a lista de inscritos, com o seu número de sorteio, em faifsul.org/estudantes. O sorteio é a 17/12, transmitido no YouTube da FAIFSUL.\n"
                              "3. O resultado sai a 21/12. Se for chamado, faça a matrícula no câmpus (Av. Copacabana, 100, Bairro Piratini, Sapucaia do Sul) entre 18 e 26/01/2027, com os documentos do edital."),
        "Nota da verificação": f"{hoje}: edital lido pelo Claude; frases conferidas por código (pdftotext).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(evid(ED, F, v))[:1800], "Campos comprovados": ", ".join(F), "Mudança a rever": "FALSE",
        "O que falta confirmar": "Seleção por sorteio; prioridade para moradores de Canoas, Esteio e Sapucaia do Sul com renda de até meio salário mínimo por pessoa."})

# ---------- Firjan SESI / SENAI RS 043.2026 e PR 042.2026 ----------
FIR = "https://firjan.com.br/data/files/"
EDS = {"RS": FIR + "78/56/3B/ED/821B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20%20Extraordinario%2002%20-%20N%20043.2026%20FIC%20%20RIO%20GRANDE%20DO%20SUL.pdf",
       "PR": FIR + "7E/61/3E/99/511B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002-%20N%20042.2026%20FIC%20%20PARANA.pdf"}
FG = {"gratuito": "processo de seleção para os cursos gratuitos, ofertados no âmbito do Programa Autonomia e Renda Petrobras",
      "data": "com início às 15h do dia 09/11/2026 e encerramento às 18h do dia 30/11/2026",
      "vagas": "A seleção dos(as) candidatos(as) será realizada por meio de sorteio eletrônico",
      "idade": "Ser maior de 18 anos",
      "renda": "Ter renda per capita familiar de até meio salário-mínimo",
      "público": "Os(as) candidatos(as) que não fazem parte do público prioritário entrarão para lista de espera",
      "ajuda": "uma bolsa-auxílio de R$ 660,00 (seiscentos e sessenta reais) mensais"}
TURMAS = [  # uf, nº edital, unidade, cidade, curso, turno, término, endereço, localidades
    ("RS", "043.2026", "SENAI Porto Alegre", "Porto Alegre", "Montador de Andaime, Formas e Escoramento", "manhã", "31/05/2027", "Rua dos Maias, 830, Porto Alegre", "Canoas, Esteio e Porto Alegre"),
    ("RS", "043.2026", "SENAI Porto Alegre", "Porto Alegre", "Pintor Industrial", "noite", "29/06/2027", "Rua dos Maias, 830, Porto Alegre", "Canoas, Esteio e Porto Alegre"),
    ("RS", "043.2026", "SENAI Esteio", "Esteio", "Montador de Andaime, Formas e Escoramento", "noite", "28/06/2027", "Av. Pres. Vargas, 3023, Centro, Esteio", "Canoas e Esteio"),
    ("RS", "043.2026", "SENAI Esteio", "Esteio", "Operador de Hidrojato", "noite", "28/06/2027", "Av. Pres. Vargas, 3023, Centro, Esteio", "Canoas e Esteio"),
    ("PR", "042.2026", "SENAI Campus da Indústria", "Curitiba", "Montador de Andaime, Formas e Escoramento", "noite", "04/06/2027", "aulas na Rua Dr. Carvalho Chaves, 426, Parolin, Curitiba (matrícula na Marginal Comendador Franco, 1341, Jardim Botânico)", "Araucária, Curitiba e Campo Largo"),
    ("PR", "042.2026", "SENAI Campus da Indústria", "Curitiba", "Operador de Hidrojato", "manhã", "25/06/2027", "aulas na Rua Dr. Carvalho Chaves, 426, Parolin, Curitiba (matrícula na Marginal Comendador Franco, 1341, Jardim Botânico)", "Araucária, Curitiba e Campo Largo"),
    ("PR", "042.2026", "SENAI CIC", "Curitiba", "Sinaleiro Amarrador", "noite", "04/06/2027", "Rua Senador Accioly Filho, 298, CIC, Curitiba", "Araucária, Curitiba e Campo Largo"),
]
vs = {uf: conferir(u, FG) for uf, u in EDS.items()}
for uf, num, unid, cid, curso, turno, fim, end, locs in TURMAS:
    ED2 = EDS[uf]; nome_uf = "Rio Grande do Sul" if uf == "RS" else "Paraná"
    T = f"{curso} – {unid} ({turno}) – Programa Autonomia e Renda Petrobras"
    i = id_curso(ED2 + "#" + curso + turno + unid, T)
    if i in ids:
        continue
    novos.append({"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": f"{unid} – Programa Autonomia e Renda Petrobras (Firjan SESI e Petrobras)",
        "Link": ED2, "Página do curso": ED2, "Destino do link": "pdf", "Local": f"BR-{uf}", "Modalidade": "presencial", "País": "BR",
        "Região": nome_uf, "Cidade": cid,
        "Descrição": (f"Curso gratuito de {curso} no {unid}, turno da {turno}, 20 vagas, cerca de 4 meses (de 15/02/2027 a {fim}). "
                      "Quem estuda recebe bolsa de R$ 660 por mês (R$ 858 para mães de filhos até 11 anos) e auxílio-alimentação de até "
                      f"R$ 300 por mês, com frequência mínima. As vagas são sorteadas, sem prova. É para pessoas com 18 anos ou mais, com renda "
                      f"familiar de até meio salário mínimo por pessoa, que morem em {locs} ou perto; quem não faz parte do público prioritário "
                      "fica na lista de espera."),
        "Origem da descrição": "Resumo", "Necessidades": "profissao, emprego", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": ("Ser maior de 18 anos;\nEscolaridade mínima do curso que deseja se inscrever;\nTer renda per capita familiar de até meio salário-mínimo;\n"
                       f"Ser morador(a) da localidade de oferta do curso ou de seu entorno; (localidades prioritárias: {locs})"),
        "Idade mínima": "18", "Renda máxima": "meio salário-mínimo per capita", "Turno": turno,
        "Ajuda de custo ou transporte": "Bolsa-auxílio de R$ 660,00 por mês (R$ 858,00 para mulheres com filhos até 11 anos e 11 meses) e auxílio-alimentação de até R$ 300,00 por mês, ligados à frequência.",
        "Documentos pedidos": "Na pré-matrícula: RG e CPF e comprovante de conta bancária. Na matrícula: comprovante de escolaridade, comprovante de moradia e comprovante de renda (CadÚnico/Bolsa Família ou declaração de isento de IR).",
        "Certificado": "desconhecido", "Inscrições até": "2026-11-30", "Início": "2027-02-15", "Duração": "4 meses",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (edital A&R Petrobras Firjan SESI Extraordinário 02 nº {num} FIC – {nome_uf}).",
        "Como me inscrever": (f"1. Até 30/11/2026, às 18h, inscreva-se em autonomiaerenda.com.br/editais → «Edital A&R Petrobras Firjan SESI Extraordinário 02 - Nº {num} FIC - {nome_uf}» → «Inscreva-se». Também pode pedir ajuda para se inscrever na unidade do SENAI ({end}), em dia útil.\n"
                              "2. No fim da inscrição aparece o seu «número de sorteio». A lista com o resultado do sorteio sai a 08/12/2026 no mesmo site.\n"
                              "3. Se for sorteado, volte ao site para fazer a pré-matrícula e depois a matrícula presencial no SENAI, com os documentos."),
        "Nota da verificação": f"{hoje}: edital lido pelo Claude; frases conferidas por código (pdftotext).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(evid(ED2, FG, vs[uf]))[:1800], "Campos comprovados": ", ".join(FG), "Mudança a rever": "FALSE",
        "O que falta confirmar": "Escolaridade mínima de cada curso: o edital remete para a do curso e não a diz. Seleção por sorteio."})
base.acrescentar("Cursos", novos)
base.guardar()
print("+", len(novos), "cursos do Programa Autonomia e Renda Petrobras")
