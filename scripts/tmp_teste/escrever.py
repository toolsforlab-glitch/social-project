"""Passo temporário (T8, 12/12/2026, M8 revista): os cartões gerais do Programa Trajetórias (Senac-RS e SENAI-RS) e do
Ceprocamp passam a um curso por linha; o site junta-os pela inscrição comum (agrupar, app.js). Os campos comuns
(link, datas, requisitos, passos de inscrição, vagas) são copiados do cartão geral, para o bloco não se partir.
Os cartões gerais ficam Ocultos. A FADEX (Qualifica Piauí) fica como exceção: o edital não diz que curso há em que
cidade. Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
from cursos import id_curso

HOJE = "2026-12-12"
BOLSA = "Quem for selecionado recebe bolsa-auxílio e vale-transporte, que dependem da frequência às aulas."
SENAC = [("Assistente de Marketing e Vendas", "25 vagas", "profissao, emprego, digital"),
         ("Auxiliar de Cozinha", "16 vagas", "profissao, emprego"),
         ("Barbeiro", "15 vagas", "profissao, emprego, negocio"),
         ("Corte e Costura, Ajustes e Reformas do Vestuário", "20 vagas", "profissao, emprego, negocio"),
         ("Cuidador de Idoso", "25 vagas por turno, de manhã e à tarde", "profissao, emprego"),
         ("Depilador", "15 vagas", "profissao, emprego, negocio"),
         ("Informática Fundamental: Office Mobile", "16 vagas", "digital, profissao, emprego"),
         ("Libras Básico", "20 vagas", "linguas, profissao"),
         ("Libras Intermediário", "20 vagas", "linguas, profissao"),
         ("Libras Avançado", "20 vagas", "linguas, profissao"),
         ("Manicure/Pedicure", "15 vagas", "profissao, emprego, negocio"),
         ("Panificação, Técnicas e Bases", "16 vagas", "profissao, emprego, negocio"),
         ("Portaria e Zeladoria", "25 vagas", "profissao, emprego"),
         ("Produção de Conteúdos para Redes Sociais", "15 vagas", "digital, profissao, emprego"),
         ("Serviços Administrativos", "25 vagas", "profissao, emprego"),
         ("Técnica para Serviços Domésticos", "25 vagas", "profissao, emprego"),
         ("Técnicas Básicas de Confeitaria", "16 vagas", "profissao, emprego, negocio"),
         ("Técnicas de Serviços de Recepção Hoteleira", "25 vagas", "profissao, emprego")]
SENAI = [("Costura Industrial", "25 vagas", "profissao, emprego"),
         ("Eletricista de Automóveis", "25 vagas", "profissao, emprego"),
         ("Instalação e Manutenção de Ar Split", "25 vagas", "profissao, emprego"),
         ("Instalações Elétricas", "25 vagas", "profissao, emprego"),
         ("Instalações Hidráulicas Prediais", "25 vagas", "profissao, emprego"),
         ("Mecânica de Revisão Veicular", "25 vagas", "profissao, emprego"),
         ("Pintura de Obras", "25 vagas por turno, à tarde e à noite", "profissao, emprego")]
CEPRO = [("Técnico em Administração", "Campinas", "3 turmas de 30 vagas: à tarde no Centro, à noite no Satélite Íris e de manhã no Campo Grande"),
         ("Técnico em Enfermagem", "Campinas", "30 vagas, de manhã, no Centro; a partir de 18 anos"),
         ("Técnico em Informática", "Campinas", "30 vagas, à noite, no Centro"),
         ("Técnico em Logística", "Campinas", "30 vagas, à noite, no Centro"),
         ("Técnico em Química", "Campinas", "30 vagas, à noite, no Centro"),
         ("Técnico em Segurança do Trabalho", "Campinas", "30 vagas, à noite, no Centro; a partir de 18 anos")]
LIMPAR = ["Turmas abertas (cartão geral)", "Turmas contadas em", "O que se contou", "Impressão da página",
          "Página mudou em", "Próxima verificação", "Revisto por pessoa"]

base = Base()
linhas = {r.get("ID"): r for r in base.tabela("Cursos")}
existentes = set(linhas)
novas, alts = [], []


def filho(pai, titulo, descricao, nec, extra=None):
    d = {k: v for k, v in pai.items() if not k.startswith("_")}
    d.update({"Título": titulo, "Descrição": descricao, "Necessidades": nec, "Primeiro visto": HOJE,
              "Origem da descrição": "resumo",
              "Notas": f"{HOJE}: criado pelo Claude a partir do cartão geral {pai['ID']} (regra M8 revista: um curso por linha; "
                       f"o site junta os cursos da mesma inscrição). Nome e vagas da lista de cursos da mesma fonte."})
    for k in LIMPAR:
        d[k] = ""
    d.update(extra or {})
    d["ID"] = id_curso(d["Link"], titulo)
    return d


for pid, inst, lista in (("C-f25357e6", "Senac-RS", SENAC), ("C-1c01cf9f", "SENAI-RS", SENAI)):
    pai = linhas[pid]
    for nome, vagas, nec in lista:
        t = f"{nome} – Programa Trajetórias 2027 ({inst}), Porto Alegre"
        desc = (f"Curso gratuito de qualificação do Programa Trajetórias, da Prefeitura de Porto Alegre, dado pelo {inst}: "
                f"{nome} ({vagas}). {BOLSA}")
        novas.append(filho(pai, t, desc, nec))
    alts.append((pai["_linha"], {"Estado": "Oculto", "Notas": (pai.get("Notas", "") + f"\n{HOJE}: Oculto; os cursos passaram a uma linha cada (M8 revista), com o mesmo formulário e as mesmas datas.").strip()}))

pai = linhas["C-e0d84aaf"]
for nome, cidade, det in CEPRO:
    t = f"{nome} – Ceprocamp (Prefeitura de Campinas), 1.º semestre de 2027"
    desc = (f"Curso técnico totalmente gratuito da Prefeitura de Campinas (Ceprocamp), com aulas a partir de 4 de fevereiro "
            f"de 2027: {nome}, {det}. A inscrição é pela internet, de 1 a 15 de dezembro de 2026. Não há prova: a "
            f"classificação é por pontos (ter estudado em escola pública, renda da família e idade).")
    novas.append(filho(pai, t, desc, "profissao, emprego"))
alts.append((pai["_linha"], {"Estado": "Oculto", "Notas": (pai.get("Notas", "") + f"\n{HOJE}: Oculto; os 6 cursos técnicos passaram a uma linha cada (M8 revista), com a mesma inscrição.").strip()}))

repetidos = [d["ID"] for d in novas if d["ID"] in existentes]
if repetidos:
    print("já existem:", repetidos)
novas = [d for d in novas if d["ID"] not in existentes]
base.acrescentar("Cursos", novas)
base.atualizar("Cursos", alts)
base.guardar()
print(len(novas), "cursos novos;", len(alts), "cartões gerais ocultos")
