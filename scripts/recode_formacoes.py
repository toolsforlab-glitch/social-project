"""Formações gratuitas on-line da Recode (recode.org.br/formacoes): 34 cursos para estudar no próprio ritmo, com certificado.

A Recode é uma organização da sociedade civil sem fins lucrativos (nasceu em 1995 no Rio de Janeiro como CDI, Comitê para
Democratização da Informática; CNPJ no rodapé do site). Entra pela F3 e pela F12 (decisão do responsável, 01/01/2027: coletivos
e entidades de apoio entram se cumprirem as regras). Lido a 01/01/2027, a partir do computador do responsável, sem enviar nada:
a página das formações, a página do cadastro e a página de uma formação (Marketing Digital). A página lista 36 formações; as
duas «Para educadores» ficam de fora (são formação de educadores da rede da Recode). Um curso por linha (M8). O botão abre a
página da formação, quando existe, ou a lista de formações (M34); a inscrição é o cadastro gratuito na plataforma.
Checagem de reputação (F13) feita a 01/01/2027, sem sinais de problema: resultado nas Notas de cada curso.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
ENTIDADE = "Recode"
LISTA = "https://recode.org.br/formacoes/"
CADASTRO = "https://cadastro.trilhas.recode.org.br/"
MARKETING = "https://recode.org.br/marketing-digital/"
FRASE_GRATIS = "Todas são gratuitas, on-line e construídas sobre os 4 passos da metodologia Recode."
FRASE_RITMO = "Escolha a sua, estude no seu ritmo e receba certificado."
FRASE_CERT = "Na Recode, você aprende na prática com metodologia ativa, mentoria e certificação gratuita."
FRASE_CERT2 = "Ao concluir, você emite gratuitamente o seu certificado e fortalece o seu currículo."
FRASE_ONDE = ("A formação é totalmente on-line e pode ser feita em qualquer computador ou dispositivo com acesso à internet, "
              "como smartphones e tablets.")
# título, área na página, horas (0 = a página não diz), nível ("" = a página não diz), resumo, necessidades, página própria
CURSOS = [
    ("Gestão de Projetos e Aplicativos de Impacto (GPAI)", "Inteligência artificial", 20, "Intermediário",
     "Planejar, fazer o protótipo e apresentar um aplicativo que resolve um problema social.", "tecnologia", ""),
    ("Escola de Prompts", "Inteligência artificial", 20, "",
     "Escrever pedidos claros, lógicos e criativos para ferramentas de inteligência artificial.", "tecnologia, digital", ""),
    ("Dar Vida (Inteligente) à IA", "Inteligência artificial", 20, "",
     "Fundamentos de inteligência artificial, ética e vieses, com olhar para projetos sociais.", "tecnologia", ""),
    ("Marketing Inteligente com IA", "Inteligência artificial", 20, "Intermediário",
     "Marketing digital com inteligência artificial: conteúdo, busca e redes sociais orientados por dados.",
     "negocio, tecnologia", ""),
    ("Trilha FluêncIA", "Inteligência artificial", 0, "",
     "Porta de entrada para a inteligência artificial: conceitos, ética e produtividade com Bing Chat e Microsoft "
     "Copilot.", "digital, tecnologia", ""),
    ("Tecnologias para o Futuro", "Tecnologia", 40, "",
     "Refletir sobre o desenvolvimento tecnológico de hoje e conhecer as principais tecnologias do futuro.",
     "tecnologia", ""),
    ("Reprogramando o seu Futuro", "Tecnologia", 52, "",
     "Conhecer o mundo digital e como a tecnologia pode ser usada nas atividades do dia a dia.", "digital", ""),
    ("Marketing Digital", "Tecnologia", 46, "",
     "Criar estratégias de comunicação na internet para alcançar clientes, público ou comunidade por e-mail, blog, "
     "mídias sociais e sites. Temas: introdução ao marketing digital, mídias sociais e internet segura.",
     "negocio, digital", MARKETING),
    ("ProgramAção", "Programação", 40, "",
     "Conceitos básicos de programação e uso do App Inventor para criar aplicativos.", "tecnologia", ""),
    ("Introdução à Programação", "Programação", 15, "",
     "Como criar o pensamento lógico e primeiros passos na linguagem de programação C.", "tecnologia", ""),
    ("Introdução ao Java", "Programação", 30, "", "Primeiros passos na linguagem de programação Java.", "tecnologia", ""),
    ("Front End", "Programação", 25, "",
     "Criar interfaces web funcionais, atraentes e fáceis de usar.", "tecnologia", ""),
    ("Back End", "Programação", 25, "",
     "Projetar, desenvolver e manter a parte «back end» de aplicações.", "tecnologia", ""),
    ("Carreiras – Boas práticas em Programação", "Programação", 5, "",
     "Boas práticas de programação e áreas de trabalho em tecnologia.", "tecnologia, mudar", ""),
    ("Desenvolvimento de Sistemas Web Básico", "Programação", 40, "",
     "Competências técnicas para criar aplicações web com tecnologias atuais do mercado.", "tecnologia",
     "https://recode.org.br/desenvolvimento-web-basico/"),
    ("Desenvolvimento de Sistemas Web Intermediário", "Programação", 40, "",
     "Competências técnicas mais avançadas para criar aplicações web.", "tecnologia",
     "https://recode.org.br/desenvolvimento-web-intermediario/"),
    ("Criando infra na Nuvem", "Programação", 40, "", "", "tecnologia", ""),
    ("Desenvolvimento de Games Básico", "Games", 40, "",
     "As áreas envolvidas no desenvolvimento de um jogo digital e como entrar em cada uma delas.", "tecnologia", ""),
    ("Desenvolvimento de Games Intermediário", "Games", 40, "",
     "A plataforma de desenvolvimento de jogos Unity: instalação, configuração e conceitos básicos.", "tecnologia",
     "https://recode.org.br/desenvolvimento-de-games-intermediario/"),
    ("Ferramentas Digitais para o Mercado de Trabalho", "Ferramentas", 56, "",
     "Ferramentas básicas para criar e editar textos e planilhas.", "digital",
     "https://recode.org.br/ferramentas-digitais-para-o-mercado-de-trabalho/"),
    ("Gestão e Empregabilidade", "Ferramentas", 40, "", "", "mudar",
     "https://recode.org.br/gestao-e-empregabilidade/"),
    ("Power Platform", "Ferramentas", 15, "",
     "Automatizar processos, analisar dados e criar chatbots e aplicativos com a Power Platform, da Microsoft.",
     "tecnologia", ""),
    ("Análise de Dados com ferramentas de BI", "Ferramentas", 60, "", "", "tecnologia", ""),
    ("Introdução à Gestão Ágil e ao Scrum", "Ferramentas", 15, "",
     "Conceitos fundamentais da gestão ágil e benefícios do Scrum, para iniciantes.", "tecnologia, mudar", ""),
    ("Língua Portuguesa", "Fundamentos", 10, "",
     "Usar bem a língua portuguesa escrita e falada e ler de forma crítica.", "portugues", ""),
    ("Língua Inglesa", "Fundamentos", 10, "",
     "Conhecimentos básicos sobre a estrutura e o uso da língua inglesa e estratégias de leitura.", "linguas", ""),
    ("Matemática", "Fundamentos", 10, "", "Matemática básica.", "materias", ""),
    ("Comunicação não violenta", "Fundamentos", 5, "",
     "O que é a comunicação não violenta, a sua importância e como aplicá-la nas relações.", "mudar", ""),
    ("Comece do Zero: explorando o universo online", "Fundamentos", 15, "",
     "Usar as funções básicas das ferramentas do Microsoft 365.", "digital", ""),
    ("Office 365", "Fundamentos", 5, "", "", "digital", ""),
    ("Universo dos Dados", "Fundamentos", 15, "",
     "Trabalhar com dados no Microsoft 365: gerenciar, modelar e usar ferramentas.", "digital, tecnologia", ""),
    ("Relações interpessoais", "Fundamentos", 5, "",
     "O que são as relações interpessoais, a sua importância e os impactos no ambiente de trabalho.", "mudar", ""),
    ("Primeiro trampo? Aprenda as habilidades necessárias", "Fundamentos", 15, "",
     "Compreender e usar as ferramentas do Microsoft 365 no contexto de um ambiente de trabalho.", "digital, mudar", ""),
    ("Mundo Digital do Trabalho", "Fundamentos", 15, "",
     "A base para trabalhar em ambientes colaborativos, em grupo e on-line.", "digital, mudar", ""),
]


def montar():
    linhas = []
    for titulo, area, horas, nivel, resumo, nec, pagina in CURSOS:
        url = pagina or LISTA
        cid = "C-" + hashlib.sha1(f"recode|{titulo.lower()}".encode("utf-8")).hexdigest()[:8]
        abre = ("O botão abre a página desta formação." if pagina else
                f"O botão abre a lista de formações da Recode: procure «{titulo}», na área «{area}».")
        como = (f"1. {abre}\n"
                f"2. Clique em «{'Quero começar' if pagina else 'Quero me inscrever'}» e faça o cadastro gratuito na "
                f"plataforma. O cadastro pede dados pessoais, estado e cidade e perguntas de perfil (gênero, raça, "
                f"escolaridade).\n"
                f"3. Entre na plataforma e escolha a formação «{titulo}».\n"
                f"4. Estude no seu ritmo. Ao concluir, o certificado é gratuito.")
        evid = " | ".join([
            f"gratuito: «{FRASE_GRATIS}» ({LISTA}; lido a {HOJE})",
            f"certificado: «{FRASE_CERT}» ({CADASTRO}); «{FRASE_RITMO}» ({LISTA})"
            + (f"; «{FRASE_CERT2}» ({MARKETING})" if pagina == MARKETING else ""),
            f"situação: «Trilhas abertas · gratuitas e on-line» ({LISTA})",
            *([f"duração: «{horas}h» no cartão da formação ({LISTA})"] if horas else []),
            *([f"onde: «{FRASE_ONDE}» ({MARKETING})"] if pagina == MARKETING else []),
        ])
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENTIDADE, "Link": url,
            "Local": "online", "Modalidade": "online", "País": "BR", "Região": "", "Cidade": "",
            "Descrição": resumo, "Origem da descrição": DESCRICAO_RESUMO if resumo else "",
            "Necessidades": nec, "Perfis": "todos", "Condição de acesso": "",
            "Requisitos": f"Nível: {nivel.lower()}." if nivel else "", "Certificado": "gratuito",
            "Inscrições até": "", "Início": "", "Duração": f"{horas} horas" if horas else "",
            "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "recode",
            "Notas": (f"{HOJE}: criado pelo passo recode_formacoes.py a partir da página de formações da Recode ({LISTA}), "
                      f"lida a partir do computador do responsável. Organização da sociedade civil desde 1995 (antigo "
                      f"CDI). Entra pela F3 e F12. Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ ativo "
                      f"desde 04/12/1995; a página da organização no Portal da Transparência não mostra sanções; não aparece "
                      f"no Reclame Aqui; duas buscas de notícias no Bing sem resultados sobre ela."),
            "Como me inscrever": como,
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{HOJE}: lidas a página de formações, a do cadastro e a de uma formação da Recode.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": evid,
            "Campos comprovados": "gratuito, certificado, situação" + (", duração" if horas else ""),
            "O que falta confirmar": ("" if horas else "A página não diz a carga horária. ") +
                                     ("" if resumo else "A página não traz uma descrição própria desta formação."),
            "Página do curso": url, "Destino do link": "pagina",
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
        print(" ", c["ID"], c["Título"], "|", c["Duração"], "|", c["Necessidades"])
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Evidência", "Necessidades")
                   if (r.get(k) or "") != c[k]}
            if mud:
                alteracoes.append((r["_linha"], mud))
    print(f"Linhas já gravadas a atualizar: {len(alteracoes)}.")
    if ensaio:
        print(feitos[0]["Como me inscrever"])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Formações Recode", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
