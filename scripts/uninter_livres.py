"""Uninter: cursos livres gratuitos on-line (uninter.com/extensao/gratuitos/).

Achado na varredura F14 e publicado com o OK do responsável («Sim pode publicar», 02/01/2027). A página descreve 17
cursos, mas o formulário de inscrição só oferece sete: entram só esses, uma linha por curso (M8). O botão abre a página
dos cursos livres, que tem o formulário (M34). Página lida a 02/01/2027 (hora de Lisboa) a partir do computador do
responsável. Universidade grande: sem checagem F13. ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-02"
ENTIDADE = "Centro Universitário Internacional Uninter"
PAG = "https://www.uninter.com/extensao/gratuitos/"
F_GRATIS = "Cursos Livres 100% on-line e gratuitos!"
F_CERT = "Certificado: Após concluir o curso seu certificado ficará disponível online."
# título, horas, necessidades, para quem (da página), resumo
CURSOS = [
    ("Jogos e brincadeiras na alfabetização", 40, "profissao",
     "profissionais e estudantes interessados em aprimoramento e atualização profissional",
     "Jogos e brincadeiras como recurso de aprendizagem na alfabetização."),
    ("Literatura infanto-juvenil e contação de histórias", 50, "profissao",
     "profissionais da educação, estudantes de Pedagogia e licenciaturas e outros interessados na contação de histórias",
     "A literatura infanto-juvenil e a contação de histórias na formação dos alunos."),
    ("Conflitos Internacionais", 60, "profissao",
     "alunos da Uninter e demais interessados no tema",
     "Elementos para compreender os conflitos armados internacionais de hoje, a partir dos Estudos da Paz."),
    ("Manufatura Enxuta", 40, "profissao",
     "alunos de cursos de Engenharia e correlatos e pessoas interessadas no tema",
     "Conceitos básicos para diferenciar os sistemas produtivos convencionais dos sistemas produtivos enxutos."),
    ("Metrologia", 40, "profissao",
     "alunos de cursos de Engenharia e correlatos e pessoas interessadas no tema",
     "Medições usadas pelas organizações para controlar a qualidade de produtos e serviços."),
    ("Eletricidade", 40, "profissao",
     "alunos de cursos de Engenharia e correlatos e pessoas interessadas no tema",
     "Noções de eletricidade e do uso da energia elétrica."),
    ("Gestão do conhecimento e mapeamento de competências", 60, "profissao",
     "profissionais, gestores, estudantes de administração e jovens em busca do primeiro emprego",
     "Gestão do conhecimento e mapeamento de competências nas organizações."),
]


def montar():
    linhas = []
    for titulo, horas, nec, quem, resumo in CURSOS:
        cid = "C-" + hashlib.sha1(f"uninter-livre|{titulo}".lower().encode("utf-8")).hexdigest()[:8]
        desc = (f"Curso livre on-line e gratuito da Uninter, com {horas} horas e certificado. {resumo} "
                f"A página indica o curso para {quem}.")
        como = ("1. O botão abre a página dos cursos livres gratuitos da Uninter.\n"
                "2. Desça até o «Formulário de Inscrição» e preencha nome, e-mail, celular, CPF, formação, estado, "
                "cidade e polo.\n"
                f"3. Na lista de cursos, marque «{titulo}» e clique em «Realizar Inscrição».\n"
                "4. A página não diz prazo de inscrição nem data de início.")
        evid = " | ".join([
            f"gratuito: «{F_GRATIS}» ({PAG}; lido a {HOJE})",
            f"gratuito: «Investimento: Gratuito» ({PAG})",
            f"duração: «Carga horária: {horas} horas» ({PAG})",
            f"certificado: «{F_CERT}» ({PAG})",
        ])
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": f"{titulo} – Uninter", "Entidade": ENTIDADE,
            "Link": PAG, "Local": "online", "Modalidade": "online", "País": "BR", "Região": "", "Cidade": "",
            "Descrição": desc, "Origem da descrição": DESCRICAO_RESUMO, "Necessidades": nec, "Perfis": "todos",
            "Condição de acesso": "", "Requisitos": "", "Certificado": "sim", "Inscrições até": "", "Início": "",
            "Duração": f"{horas} horas", "Turno": "",
            "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "uninter_livres",
            "Notas": (f"{HOJE}: criado pelo passo uninter_livres.py a partir da página dos cursos livres da Uninter "
                      f"({PAG}). A página descreve 17 cursos; só entram os 7 que estão no formulário de inscrição. "
                      "As opções de formação do formulário começam em «Ensino médio incompleto»."),
            "Como me inscrever": como,
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{HOJE}: lida a página dos cursos livres gratuitos da Uninter.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": evid,
            "Campos comprovados": "gratuito, duração, certificado",
            "O que falta confirmar": ("A página não diz prazo de inscrição nem data de início. O formulário pede CPF e "
                                      "a escolha de um polo."),
            "Página do curso": PAG, "Destino do link": "pagina",
        })
    return linhas


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    tabela = base.tabela("Cursos")
    ids = {r.get("ID") for r in tabela}
    feitos = montar()
    novos = [c for c in feitos if c["ID"] not in ids]
    print(f"Cursos: {len(feitos)}. Novos: {len(novos)}.")
    for c in novos:
        print(" ", c["ID"], c["Título"], "|", c["Duração"])
    if ensaio:
        print(feitos[0]["Descrição"])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Uninter", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
