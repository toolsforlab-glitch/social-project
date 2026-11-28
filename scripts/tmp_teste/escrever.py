"""Temporário (28/11/2026): cursos do PMQER da Prefeitura de Belo Horizonte (Informativo 11, novembro/2026) com inscrições até 29/01/2027, na Obra Pavoniana/BH."""
import subprocess, sys, tempfile, urllib.request
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, texto_de_html
from comum import baixar
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}
PDF = "https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/assistencia-social-e-direitos-humanos/pmqer-novembro.pdf"
PAG = "https://prefeitura.pbh.gov.br/assistencia-social/programa-municipal-de-qualificacao-profissional"
d = urllib.request.urlopen(urllib.request.Request(PDF, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
    f.write(d); f.flush()
    T_PDF = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
T_PAG = texto_de_html(baixar(PAG, timeout=60))
FP = {"gratuito": "oferece cursos gratuitos de qualificação profissional por meio do Programa Municipal de Qualificação, Emprego e Renda (PMQER)",
      "público": "Ou procurar diretamente a instituição parceira (OSC) que realiza o curso, dentro do período de inscrições",
      "documentos": "Comprovante de escolaridade (se o curso exigir)"}
FD = {"data": "Período: 03/11/2026 a 29/01/2027", "idade": "Idade mínima: 16 anos", "local": "Rua Dias de Tôledo"}
falta = [k for k, v in FP.items() if not citacao_valida(v, T_PAG)] + [k for k, v in FD.items() if not citacao_valida(v, T_PDF)]
if falta:
    sys.exit(f"frases não encontradas: {falta}")
ev = ([f"{k}: «{x}» ({PAG}; conferida por código)" for k, x in FP.items()]
      + [f"{k}: «{x}» ({PDF}; Informativo 11, novembro/2026; conferida por código (pdftotext))" for k, x in FD.items()])
CURSOS = [  # nome, vagas, horário, turno, início, fim, requisitos (texto do informativo)
    ("Trancista", 20, "8h às 11h30", "manhã", "2027-02-15", "06/04/2027",
     "1) Idade mínima: 16 anos\n2) Escolaridade mínima: Ensino Fundamental Incompleto (6º ano Completo)\n3) Residr em Belo Horizonte"),
    ("Barbeiro", 20, "13h30 às 17h", "tarde", "2027-02-15", "06/04/2027",
     "1) Idade mínima: 16 anos\n2) Escolaridade mínima: Ensino Fundamental Incompleto (6º ano Completo)\n3) Local de residência: Belo Horizonte"),
    ("Design Gráfico", 15, "", "", "2027-02-15", "17/03/2027",
     "1) Idade mínima: 16 anos\n2) Escolaridade mínima: Ensino Fundamental Incompleto (6º ano Completo)\n3) Necessário: Informática Básica\n4) Local de residência: Belo Horizonte"),
    ("Inteligência Artificial", 15, "18h às 21h30", "noite", "2027-02-15", "17/03/2027",
     "1) Idade mínima: 16 anos\n2) Escolaridade mínima: Ensino Fundamental Incompleto (6º ano Completo)\n3) Necessário: Informática Básica\n4) Local de residência: Belo Horizonte"),
]
novos = []
for nome, vagas, horario, turno, inicio, fim, req in CURSOS:
    T = f"{nome} – Programa Municipal de Qualificação (PMQER) da Prefeitura de Belo Horizonte, na Obra Pavoniana"
    i = id_curso(PDF + "#" + nome, T)
    if i in ids:
        continue
    hor = f", das {horario}" if horario else ""
    novos.append({"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Prefeitura de Belo Horizonte (Assistência Social, PMQER) – curso na Associação das Obras Pavonianas de Assistência (Obra Pavoniana/BH)",
        "Link": PDF, "Página do curso": PDF, "Destino do link": f"pdf | procurar: «{nome.upper()}»", "Local": "BR-MG", "Modalidade": "presencial",
        "País": "BR", "Região": "Minas Gerais", "Cidade": "Belo Horizonte",
        "Descrição": (f"Curso gratuito de {nome} da Prefeitura de Belo Horizonte, na Obra Pavoniana (bairro Vila Paris), {vagas} vagas{hor}, "
                      f"de 15/02/2027 a {fim}. É para quem mora em Belo Horizonte, tem 16 anos ou mais e pelo menos o 6.º ano completo. "
                      "A inscrição é presencial, na própria Obra Pavoniana, até 29 de janeiro de 2027."),
        "Origem da descrição": "Resumo", "Necessidades": "profissao, digital" if nome in ("Design Gráfico", "Inteligência Artificial") else "profissao",
        "Perfis": "todos", "Condição de acesso": "", "Requisitos": req,
        "Idade mínima": "16", "Escolaridade mínima": "Ensino Fundamental Incompleto (6º ano Completo)", "Turno": turno,
        "Documentos pedidos": "Original e cópia: documento de identidade (RG), CPF, comprovante de endereço, comprovante de escolaridade (se o curso exigir), carteira de trabalho (se tiver), número do NIS (se tiver).",
        "Certificado": "desconhecido", "Inscrições até": "2027-01-29", "Início": inicio,
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Não",
        "Notas": (f"{hoje}: criado à mão pelo Claude a partir do Informativo 11 (novembro/2026) do PMQER, na página oficial da PBH. "
                  "OSC executora (Associação das Obras Pavonianas de Assistência, CNPJ 62.382.395/0008-68) conferida pelos critérios F2: "
                  "utilidade pública federal desde 1968; parcerias com a PBH desde 2013 (Portal das Parcerias), incluindo qualificação "
                  "profissional; sem sanções no Portal da Transparência (CEIS/CNEP/CEPIM/CEAF, consulta de 28/11/2026); sem notícias negativas encontradas."),
        "Como me inscrever": ("1. Até 29/01/2027, vá à Obra Pavoniana/BH: Rua Dias de Tôledo, 99, Bairro Vila Paris, de segunda a sexta, das 8h às 17h. Telefone e WhatsApp: (31) 99253-7778.\n"
                              "2. Leve original e cópia do RG, CPF, comprovante de endereço em Belo Horizonte e comprovante de escolaridade.\n"
                              "3. Também pode pedir orientação no CRAS mais perto de casa."),
        "Nota da verificação": f"{hoje}: informativo e página do PMQER lidos pelo Claude; frases conferidas por código.", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "data, gratuito, idade, documentos, público", "Mudança a rever": "FALSE",
        "O que falta confirmar": "A página não diz como as vagas são preenchidas." + (" O informativo não mostra a hora de início das aulas." if not horario else "")})
base.acrescentar("Cursos", novos)
base.guardar()
print("+", len(novos), "cursos do PMQER (Belo Horizonte)")
