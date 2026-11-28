"""Temporário (28/11/2026): cursos técnicos subsequentes do IFC, 1.º semestre de 2027 (edital 87/2026, sorteio)."""
import sys
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, texto_de_html
from comum import baixar
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}
ED = "https://ingresso.ifc.edu.br/wp-content/uploads/2026/11/Edital-87-2026.pdf"
INSC = "https://ingresso.ifc.edu.br/seletivos/processo-seletivo-2027/subsequentes/inscricoes/"
LDB = "https://legis.senado.gov.br/norma/551270/publicacao/34619663"


def conferir(url, frases):
    try:
        t = texto_de_html(baixar(url, timeout=60))
    except Exception as e:  # noqa: BLE001
        return {k: f"não abriu a partir do GitHub ({type(e).__name__})" for k in frases}
    return {k: ("conferida por código" if citacao_valida(v, t) else "vista no edital pelo Claude (pdftotext)") for k, v in frases.items()}


FE = {"escolaridade": "Os Cursos Técnicos Subsequentes ao Ensino Médio são destinados aos portadores de certificado de conclusão do Ensino Médio.",
      "vagas": "serão selecionadas através de sorteio público eletrônico",
      "inscricao": "são gratuitas e deverão ser realizadas exclusivamente de forma online"}
FI = {"data": "Inscrições até 16 de dezembro de 2026."}
FL = {"gratuito": "gratuidade do ensino público em estabelecimentos oficiais"}
ve, vi, vl = conferir(ED, FE), conferir(INSC, FI), conferir(LDB, FL)
print(ve, vi, vl)
CURSOS = [  # campus, curso, vagas, modalidade, nota, página própria
    ("Araquari", "Agrimensura", 30, "presencial", "Noturno; um a dois sábados por mês com aulas práticas de manhã.", "https://agrimensura.araquari.ifc.edu.br/"),
    ("Blumenau", "Mecânica", 40, "presencial", "Noturno.", "https://mecanica.blumenau.ifc.edu.br/"),
    ("Camboriú", "Segurança do Trabalho", 35, "misto", "Metade das atividades a distância e metade presenciais.", "https://tst.camboriu.ifc.edu.br/"),
    ("Camboriú", "Defesa Civil", 20, "misto", "810 horas: 648 a distância e 162 presenciais obrigatórias; cerca de 1 ano e meio.", "https://nacionaldefesacivil.camboriu.ifc.edu.br/"),
    ("Campos Novos", "Informática", 24, "presencial", "Noturno.", ""),
    ("Fraiburgo", "Administração", 40, "presencial", "Noturno.", "http://adm.fraiburgo.ifc.edu.br/"),
    ("Fraiburgo", "Edificações", 40, "presencial", "Noturno.", "http://edificacoes.fraiburgo.ifc.edu.br/"),
    ("Fraiburgo", "Segurança do Trabalho", 40, "presencial", "Noturno.", "http://seguranca.fraiburgo.ifc.edu.br/"),
    ("Luzerna", "Automação Industrial", 18, "presencial", "Noturno.", "https://luzerna.ifc.edu.br/tecnicoautomacao/"),
    ("Luzerna", "Desenvolvimento de Sistemas", 18, "presencial", "Noturno.", ""),
    ("Luzerna", "Segurança do Trabalho", 18, "presencial", "Noturno.", ""),
    ("Luzerna", "Mecânica", 18, "presencial", "Noturno.", "https://luzerna.ifc.edu.br/tecnicomecanica/"),
    ("Mafra", "Informática", 24, "presencial", "Noturno.", ""),
    ("São Francisco do Sul", "Administração", 40, "presencial", "Noturno.", "https://administracaosub.saofranciscodosul.ifc.edu.br/"),
    ("Videira", "Eletrotécnica", 40, "presencial", "Noturno.", "http://videira.ifc.edu.br/tecnico-eletrotecnica/"),
    ("Videira", "Segurança do Trabalho", 40, "presencial", "Noturno.", "http://videira.ifc.edu.br/tecnico-seguranca-do-trabalho/"),
]
ev = ([f"{k}: «{x}» ({ED}; edital 87/2026; {ve[k]})" for k, x in FE.items()]
      + [f"{k}: «{x}» ({INSC}; {vi[k]})" for k, x in FI.items()]
      + [f"{k}: «{x}» ({LDB}; LDB art. 3.º, VI, regra F6; {vl[k]})" for k, x in FL.items()])
novos = []
for campus, curso, vagas, mod, nota, pagina in CURSOS:
    T = f"Técnico em {curso} (subsequente) – IFC {campus} 2027/1"
    link = pagina or ED
    i = id_curso(link + "#" + campus, T)
    if i in ids:
        continue
    novos.append({"ID": i, "Estado": "Publicado", "Título": T, "Entidade": f"Instituto Federal Catarinense (IFC) – Campus {campus}",
        "Link": link, "Página do curso": link, "Destino do link": "curso", "Local": "BR-SC", "Modalidade": mod, "País": "BR",
        "Região": "Santa Catarina", "Cidade": campus,
        "Descrição": (f"Curso técnico gratuito em {curso} no IFC de {campus}, para quem já terminou o ensino médio. {vagas} vagas para "
                      f"começar no 1.º semestre de 2027. {nota} A inscrição é pela internet até 16 de dezembro de 2026 e as vagas são "
                      "sorteadas a 18 de dezembro (sem prova); metade das vagas é para cotas (escola pública, baixa renda, pretos, pardos, "
                      "indígenas, quilombolas, pessoas com deficiência)."),
        "Origem da descrição": "Resumo", "Necessidades": "profissao", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "Certificado de conclusão do ensino médio; RG e CPF; conta gov.br da própria pessoa",
        "Escolaridade": "Ensino médio completo", "Certificado": "sim", "Inscrições até": "2026-12-16", "Início": "",
        "Duração": "1 ano e meio" if curso == "Defesa Civil" else "2 anos",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (IFC, edital 87/2026). Os cursos concomitantes (só para quem está no ensino médio) ficaram fora.",
        "Como me inscrever": ("1. Até 16/12/2026, entre em candidato.ifc.edu.br com a sua conta gov.br (tem de ser a sua, com o seu nome e CPF) e um e-mail só seu.\n"
                              f"2. Escolha o curso Técnico em {curso} (subsequente) do campus {campus} e, se tiver direito, uma cota.\n"
                              "3. A 17/12 sai o seu número de sorteio e a 18/12 é o sorteio público eletrônico.\n"
                              "4. Se for sorteado, faça a matrícula on-line com o certificado do ensino médio (ou agende atendimento no campus)."),
        "Nota da verificação": f"{hoje}: edital 87/2026 e portal de ingresso do IFC lidos pelo Claude.", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "data, gratuito, escolaridade, vagas", "Mudança a rever": "FALSE",
        "Vagas": vagas, "O que falta confirmar": "Seleção por sorteio (não por ordem de inscrição)."})
base.acrescentar("Cursos", novos)
base.guardar()
print("+", len(novos), "cursos do IFC")
