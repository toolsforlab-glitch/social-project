"""Temporário (28/11/2026): Programa Autonomia e Renda Petrobras – Firjan SESI/SENAI MG (045.2026) e SP (044.2026)."""
import subprocess, sys, tempfile, urllib.request
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}
FIR = "https://firjan.com.br/data/files/"
EDS = {"MG": FIR + "E7/E2/2E/FE/131B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002%20-%20N%20045.2026%20FIC%20%20MINAS%20GERAIS.pdf",
       "SP": FIR + "E7/B0/52/1D/C21B1A10633C0C0A19284EA8/Edital%20A_R%20Petrobras%20Firjan%20SESI%20Extraordinario%2002%20-%20N%20044.2026%20FIC%20%20SAO%20PAULO.pdf"}
NUM = {"MG": "045.2026", "SP": "044.2026"}; NOME = {"MG": "Minas Gerais", "SP": "São Paulo"}
FG = {"gratuito": "processo de seleção para os cursos gratuitos, ofertados no âmbito do Programa Autonomia e Renda Petrobras",
      "data": "com início às 15h do dia 09/11/2026 e encerramento às 18h do dia 30/11/2026",
      "vagas": "A seleção dos(as) candidatos(as) será realizada por meio de sorteio eletrônico",
      "idade": "Ser maior de 18 anos",
      "renda": "Ter renda per capita familiar de até meio salário-mínimo",
      "público": "Os(as) candidatos(as) que não fazem parte do público prioritário entrarão para lista de espera",
      "ajuda": "uma bolsa-auxílio de R$ 660,00 (seiscentos e sessenta reais) mensais"}


def conferir(url):
    d = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(d); f.flush()
        t = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
    falta = [k for k, v in FG.items() if not citacao_valida(v, t)]
    if falta:
        sys.exit(f"frases não encontradas em {url}: {falta}")


for u in EDS.values():
    conferir(u)
TURMAS = [  # uf, unidade, cidade, curso, turno, término, localidades
    ("MG", "SENAI Betim", "Betim", "Montador de Andaime, Formas e Escoramento", "manhã", "01/06/2027", "Betim, Ibirité e Sarzedo"),
    ("MG", "SENAI Betim", "Betim", "Sinaleiro Amarrador", "noite", "01/06/2027", "Betim, Ibirité e Sarzedo"),
    ("SP", "SENAI São José dos Campos", "São José dos Campos", "Montador de Andaime, Formas e Escoramento", "manhã", "26/05/2027", "São José dos Campos"),
    ("SP", "SENAI São José dos Campos", "São José dos Campos", "Montador de Andaime, Formas e Escoramento", "noite", "26/05/2027", "São José dos Campos"),
    ("SP", "SENAI São José dos Campos", "São José dos Campos", "Sinaleiro Amarrador", "noite", "26/05/2027", "São José dos Campos"),
]
novos = []
for uf, unid, cid, curso, turno, fim, locs in TURMAS:
    ED2 = EDS[uf]
    T = f"{curso} – {unid} ({turno}) – Programa Autonomia e Renda Petrobras"
    i = id_curso(ED2 + "#" + curso + turno + unid, T)
    if i in ids:
        continue
    ev = [f"{k}: «{x}» ({ED2}; conferida por código (pdftotext))" for k, x in FG.items()]
    novos.append({"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": f"{unid} – Programa Autonomia e Renda Petrobras (Firjan SESI e Petrobras)",
        "Link": ED2, "Página do curso": ED2, "Destino do link": "pdf", "Local": f"BR-{uf}", "Modalidade": "presencial", "País": "BR",
        "Região": NOME[uf], "Cidade": cid,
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
        "Notas": f"{hoje}: criado à mão pelo Claude (edital A&R Petrobras Firjan SESI Extraordinário 02 nº {NUM[uf]} FIC – {NOME[uf]}).",
        "Como me inscrever": (f"1. Até 30/11/2026, às 18h, inscreva-se em autonomiaerenda.com.br/editais → «Edital A&R Petrobras Firjan SESI Extraordinário 02 - Nº {NUM[uf]} FIC - {NOME[uf]}» → «Inscreva-se». Também pode pedir ajuda para se inscrever na unidade do {unid}, em dia útil.\n"
                              "2. No fim da inscrição aparece o seu «número de sorteio». A lista com o resultado sai no mesmo site, na data do cronograma do edital.\n"
                              "3. Se for sorteado, volte ao site para fazer a pré-matrícula e depois a matrícula presencial no SENAI, com os documentos."),
        "Nota da verificação": f"{hoje}: edital lido pelo Claude; frases conferidas por código (pdftotext).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": ", ".join(FG), "Mudança a rever": "FALSE",
        "O que falta confirmar": "Escolaridade mínima de cada curso: o edital remete para a do curso e não a diz. Seleção por sorteio."})
base.acrescentar("Cursos", novos)
base.guardar()
print("+", len(novos), "cursos do Programa Autonomia e Renda Petrobras (MG e SP)")
