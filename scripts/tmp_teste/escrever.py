"""Temporário (28/11/2026): cursos técnicos CONCOMITANTES do IFC 2027/1 (edital 87/2026, sorteio), pela regra I9."""
import subprocess, sys, tempfile, urllib.request
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}
ED = "https://ingresso.ifc.edu.br/wp-content/uploads/2026/11/Edital-87-2026.pdf"
INSC = "https://ingresso.ifc.edu.br/seletivos/processo-seletivo-2027/subsequentes/inscricoes/"
LDB = "https://legis.senado.gov.br/norma/551270/publicacao/34619663"
d = urllib.request.urlopen(urllib.request.Request(ED, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
    f.write(d); f.flush()
    T_ED = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
FE = {"escolaridade": "Os Cursos Técnicos Concomitantes ao Ensino Médio são destinados a estudantes que, no ato da inscrição, estejam matriculados no primeiro ou segundo ano do Ensino Médio em outras instituições educacionais",
      "vagas": "as pessoas candidatas inscritas serão selecionadas através de sorteio público eletrônico",
      "inscricao": "são gratuitas e deverão ser realizadas exclusivamente de forma online",
      "matrícula": "Para o Curso Técnico Concomitante, a efetivação da matrícula estará condicionada à comprovação de matrícula no Ensino Médio regular."}
falta = [k for k, v in FE.items() if not citacao_valida(v, T_ED)]
if falta:
    sys.exit(f"frases não encontradas no edital: {falta}")
ev = [f"{k}: «{x}» ({ED}; edital 87/2026; conferida por código (pdftotext))" for k, x in FE.items()]
ev += [f"data: «Inscrições até 16 de dezembro de 2026.» ({INSC}; vista na criação dos subsequentes a 28/11)",
       f"gratuito: «gratuidade do ensino público em estabelecimentos oficiais» ({LDB}; LDB art. 3.º, VI, regra F6)"]
CURSOS = [  # campus, curso, vagas, página própria
    ("Campos Novos", "Informática", 16, ""),
    ("Luzerna", "Automação Industrial", 12, "https://luzerna.ifc.edu.br/tecnicoautomacao/"),
    ("Luzerna", "Desenvolvimento de Sistemas", 12, ""),
    ("Luzerna", "Segurança do Trabalho", 12, ""),
    ("Luzerna", "Mecânica", 12, "https://luzerna.ifc.edu.br/tecnicomecanica/"),
    ("Mafra", "Informática", 16, ""),
]
novos = []
for campus, curso, vagas, pagina in CURSOS:
    T = f"Técnico em {curso} (concomitante, para quem está no ensino médio) – IFC {campus} 2027/1"
    link = pagina or ED
    i = id_curso(link + "#concomitante#" + campus, T)
    if i in ids:
        continue
    novos.append({"ID": i, "Estado": "Publicado", "Título": T, "Entidade": f"Instituto Federal Catarinense (IFC) – Campus {campus}",
        "Link": link, "Página do curso": link, "Destino do link": "curso" if pagina else "pdf", "Local": "BR-SC", "Modalidade": "presencial",
        "País": "BR", "Região": "Santa Catarina", "Cidade": campus,
        "Descrição": (f"Curso técnico gratuito em {curso} no IFC de {campus}, à noite, para quem está no 1.º ou 2.º ano do ensino médio "
                      f"noutra escola e quer fazer o curso técnico ao mesmo tempo. {vagas} vagas para começar no 1.º semestre de 2027. "
                      "A inscrição é pela internet até 16 de dezembro de 2026 e as vagas são sorteadas a 18 de dezembro (sem prova); "
                      "metade das vagas é para cotas (escola pública, baixa renda, pretos, pardos, indígenas, quilombolas, pessoas com deficiência)."),
        "Origem da descrição": "Resumo", "Necessidades": "profissao", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": ("estejam matriculados no primeiro ou segundo ano do Ensino Médio em outras instituições educacionais\n"
                       "Para o Curso Técnico Concomitante, a efetivação da matrícula estará condicionada à comprovação de matrícula no Ensino Médio regular.\n"
                       "conta gov.br da própria pessoa"),
        "Escolaridade mínima": "Estar matriculado no 1.º ou 2.º ano do ensino médio", "Turno": "noite",
        "Documentos pedidos": "Na matrícula: certificado de conclusão e histórico do ensino fundamental e atestado de matrícula no 2.º ou 3.º ano do ensino médio (entre outros do edital).",
        "Certificado": "desconhecido", "Inscrições até": "2026-12-16", "Início": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (IFC, edital 87/2026), pela regra I9 (concomitantes entram; decisão do responsável a 28/11). O de Abelardo Luz (intercomplementar, só para alunos de escolas parceiras) fica fora (E4).",
        "Como me inscrever": ("1. Até 16/12/2026, entre em candidato.ifc.edu.br com a sua conta gov.br (tem de ser a sua, com o seu nome e CPF) e um e-mail só seu. Quem tem menos de 18 anos pode precisar da ajuda de um responsável.\n"
                              f"2. Escolha o curso Técnico em {curso} (concomitante) do campus {campus} e, se tiver direito, uma cota.\n"
                              "3. A 17/12 sai o seu número de sorteio e a 18/12 é o sorteio público eletrônico.\n"
                              "4. Se for sorteado, faça a matrícula on-line com o atestado de matrícula no ensino médio e os documentos do edital."),
        "Nota da verificação": f"{hoje}: edital 87/2026 lido pelo Claude; frases conferidas por código.", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "data, gratuito, escolaridade, vagas", "Mudança a rever": "FALSE",
        "O que falta confirmar": "Seleção por sorteio (não por ordem de inscrição). Só para quem está matriculado no ensino médio noutra escola."})
base.acrescentar("Cursos", novos)
base.guardar()
print("+", len(novos), "cursos concomitantes do IFC")
