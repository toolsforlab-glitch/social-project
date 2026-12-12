"""Passo temporário (T8, 12/12/2026, auditoria 8 do ChatGPT conferida na página oficial e dois defeitos). Apagar logo a seguir.
(1) Camaçari: 3 cursos rápidos Sedec + Senac que ainda não começaram (página da Prefeitura, 26/11/2026).
(2) Fundação Bradesco: o cadastro não garante a vaga; se convocado, comprovar dados e apresentar documentos; menores de
    18 anos com autorização do responsável (página «Cadastro de candidato», conferida a 12/12/2026).
(3) Centec: o cartão com título «-» e carga «h/aula» (C-9d91c8f6) fica Oculto."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
from cursos import id_curso
from turmas import necessidades

HOJE = "2026-12-12"
URL = "https://www.camacari.ba.gov.br/sedec-e-senac-inscrevem-para-cursos-rapidos-em-dezembro/"
ENT = "Senac Bahia (parceria com a Prefeitura de Camaçari – Sedec)"
LOCAL = "Senac da Casa do Trabalho (Rua Vera Lúcia Pestana Frois, antiga Rua do Migrante, s/n, Centro)"
DOCS = ("RG, CPF, comprovante de endereço atualizado, histórico escolar, atestado de conclusão e/ou matrícula (caso ainda "
        "esteja estudando); menor de idade leva também RG e CPF do responsável.")
GRAT = f"gratuito: «As formações são gratuitas» ({URL})"
SIT = f"situação: «as inscrições já estão abertas, até o preenchimento das vagas ou o início das aulas» ({URL})"
CURSOS = [  # título, datas e dias, horário, turno, carga, requisito, idade, início
    ("Flash-Grammar Gramática Rápida do Inglês", "14/12 a 17/12, de segunda a quinta", "8h às 11h", "Manhã", "12 horas",
     "A partir do Ensino Fundamental Incompleto (6º ao 9º). A partir de 15 anos.", "15", "2026-12-14"),
    ("Criando Gráficos Criativos no Excel", "15/12 e 17/12, terça e quinta", "13h às 17h", "Tarde", "8 horas",
     "A partir do Ensino Fundamental Incompleto 6° ano. A partir de 15 anos.", "15", "2026-12-15"),
    ("Noções Básicas das Rotinas Administrativas", "15/12 a 21/12, de segunda a sexta", "8h às 12h", "Manhã", "20 horas",
     "A partir do Ensino Fundamental Completo. A partir de 16 anos.", "16", "2026-12-15"),
]
base = Base()
existentes = {r.get("ID") for r in base.tabela("Cursos")}
novas = []
for tit, datas, hora, turno, carga, req, idade, ini in CURSOS:
    titulo = f"{tit} em Camaçari (curso rápido Sedec e Senac)"
    cid = id_curso(URL, titulo)
    if cid in existentes:
        print("já existe:", cid, titulo); continue
    d = ini[8:10] + "/" + ini[5:7]
    novas.append({
        "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENT, "Link": URL, "Local": "BR-BA",
        "Modalidade": "presencial", "País": "BR", "Região": "Bahia", "Cidade": "Camaçari",
        "Descrição": f"Curso rápido e gratuito de {carga}, presencial, no {LOCAL}: {datas}, das {hora}. Parceria da Prefeitura de Camaçari (Sedec) com o Senac.",
        "Necessidades": necessidades("", tit), "Perfis": "todos", "Condição de acesso": "", "Requisitos": req,
        "Certificado": "desconhecido", "Inscrições até": ini, "Início": ini, "Duração": carga, "Link verificado": "SIM",
        "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "página oficial",
        "Notas": f"{HOJE}: criado à mão pelo Claude a partir da auditoria 8 do ChatGPT (B3), conferido na notícia oficial da Prefeitura de Camaçari de 26/11/2026. Verificação automática desligada: é uma notícia, não uma página de inscrição.",
        "Como me inscrever": (f"1. Vá ao {LOCAL}, de segunda a sexta das 8h às 21h ou sábado das 8h às 12h, até {d} (ou antes, se as vagas acabarem).\n"
                              f"2. Leve: {DOCS}\n3. Dúvidas: WhatsApp (71) 3186-4000."),
        "Nota da verificação": f"{HOJE}: conferido na notícia oficial «Sedec e Senac inscrevem para cursos rápidos em dezembro».",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
        "Evidência": " | ".join([GRAT, SIT, f"local: «na unidade do Senac, que está localizada dentro da Casa do Trabalho» ({URL})",
                                 f"idade: «{req}» ({URL})"]),
        "Campos comprovados": "situação, gratuito, local, idade", "Revisto por pessoa": "", "Mudança a rever": "FALSE",
        "O que falta confirmar": "A notícia não diz quantas vagas há nem se o curso dá certificado. As vagas vão para quem se matricula primeiro: as inscrições ficam abertas até as vagas acabarem ou as aulas começarem.",
        "Onde se inscrever": URL, "Idade mínima": idade, "Turno": turno, "Precisa de internet": "Não",
        "Documentos pedidos": DOCS, "Página do curso": URL, "Destino do link": "curso", "Origem da descrição": "resumo",
    })
if novas:
    base.acrescentar("Cursos", novas)
for n in novas: print("novo:", n["ID"], n["Título"])

COMO4 = "4. Aguarde ser convocado pela escola quando a turma for formada."
COMO4_NOVO = ("4. Aguarde ser convocado pela escola quando a turma for formada. O cadastro não garante a vaga: se for convocado, "
              "terá de comprovar os dados do cadastro e apresentar os documentos. Quem tem menos de 18 anos precisa da autorização do responsável.")
EVID_FB = ("documentos: «se convocado pela Fundação Bradesco, comprovarei os dados declarados e apresentarei os respectivos documentos» "
           "(https://fundacao.bradesco/fic/CadastroCandidato?MTYzNA=%3D&MjQ=&Mjc4=&NjI0NDg=)")
alt = []
for r in base.tabela("Cursos"):
    ent = r.get("Entidade") or ""
    if ent.startswith("Fundação Bradesco (cursos FIC") and COMO4 in (r.get("Como me inscrever") or "") and COMO4_NOVO not in r["Como me inscrever"]:
        alt.append((r["_linha"], {"Como me inscrever": r["Como me inscrever"].replace(COMO4, COMO4_NOVO),
                                  "Evidência": ((r.get("Evidência") or "") + " | " + EVID_FB).strip(" |"),
                                  "Notas": (r.get("Notas") or "") + f" {HOJE}: auditoria 8 (conferida na página de cadastro): o cadastro não garante a vaga; documentos se convocado; menores com autorização do responsável."}))
    elif r.get("ID") == "C-9d91c8f6" and r.get("Estado") != "Oculto":
        alt.append((r["_linha"], {"Estado": "Oculto", "Notas": (r.get("Notas") or "") + f" {HOJE}: oculto à mão: cartão do Centec sem nome de curso (título «-», carga «h/aula»); o leitor passa a ignorar cartões assim."}))
        print("Centec oculto:", r["ID"])
base.atualizar("Cursos", alt)
base.guardar()
print(len(novas), "novos;", len(alt), "linhas acertadas")
