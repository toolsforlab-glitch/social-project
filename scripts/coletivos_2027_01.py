"""Cursos achados na varredura de coletivos e entidades de apoio (01/01/2027): Instituto Aliança (3 cursos, 4 linhas),
Missão Paz (português para migrantes) e TransEmpregos (TRANS-formAção).

Entram pela F3 e F12, com a checagem de reputação F13 feita a 01/01/2027 (resultado nas Notas de cada curso) e o OK do
responsável («Pode publicar todos, não temos sinais negativos»). Páginas lidas a 01/01/2027 a partir do computador do
responsável, sem enviar nada. A Escola Social do Varejo tem uma linha por cidade (Salvador e Recife; M8). O botão abre a
página de cada curso (M34). As páginas do Instituto Aliança não dizem o prazo de inscrição.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
ALIANCA = "Instituto Aliança"
F13_ALIANCA = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ 04.863.094/0001-83 ativo desde "
               "04/01/2002; sem sanções na página da organização no Portal da Transparência; sem página no Reclame Aqui; "
               "buscas de notícias sem resultados de problema.")
F13_MISSAO = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ 62.806.682/0004-24 (filial da Pia "
              "Sociedade dos Missionários de São Carlos), ativo desde 10/12/2002; matriz sem sanções na página do Portal da "
              "Transparência; sem página no Reclame Aqui; buscas de notícias sem resultados de problema.")
F13_TRANS = ("Checagem de reputação (F13) a 01/01/2027: sem sinais de problema no Reclame Aqui (a única menção é uma queixa "
             "contra a Wix por o site ter ficado fora do ar) nem nas buscas de notícias; o CNPJ não foi achado, por isso não "
             "houve consulta à Receita nem ao Portal da Transparência. Publicado por decisão do responsável (01/01/2027).")
COMUM = {"País": "BR", "Perfis": "todos", "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE,
         "Origem": "coletivos_2027_01", "Inscrições até": "", "Início": "", "Destino do link": "pagina"}


def linha(chave, **campos):
    cid = "C-" + hashlib.sha1(f"coletivos|{chave}".encode("utf-8")).hexdigest()[:8]
    base = {"ID": cid, "Estado": "Publicado", **COMUM, **VERIFICACAO_INICIAL,
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
            "Origem da descrição": DESCRICAO_RESUMO}
    base.update(campos)
    base["Página do curso"] = base["Link"]
    return base


def montar():
    linhas = []
    # --- Instituto Aliança: AWS re/Start ---
    u = "https://institutoalianca.org.br/restart/"
    linhas.append(linha(
        "alianca-restart", Título="Computação em Nuvem (AWS re/Start)", Entidade=ALIANCA, Link=u, Local="BR-PE",
        Modalidade="online", Região="Pernambuco", Cidade="Recife",
        Descrição=("Curso gratuito de computação em nuvem da Amazon Web Services em parceria com o Instituto Aliança, "
                   "para jovens com ou sem experiência em tecnologia. Dura 4 meses, com aulas on-line à noite, de segunda "
                   "a quinta, das 18h30 às 22h. Temas: fundamentos da computação em nuvem, programação em Python, banco de "
                   "dados e habilidades para o mundo do trabalho. Prepara para a certificação AWS Cloud Practitioner e tem "
                   "mentoria individual e em grupo."),
        Necessidades="tecnologia, profissao", **{"Condição de acesso": "Morar em Recife (PE) e região metropolitana"},
        Requisitos=("Morar em Recife (PE) e região metropolitana.\nTer entre 18 e 29 anos.\nTer concluído o ensino médio em "
                    "escola pública, ou em escola privada com bolsa (com comprovação).\nTer certificado de reservista (para "
                    "rapazes).\nTer computador ou notebook com acesso à internet: não dá para participar com tablet ou "
                    "celular."),
        Certificado="desconhecido", Duração="4 meses", Turno="Noite",
        **{"Idade mínima": "18", "Idade máxima": "29", "Escolaridade mínima": "Ensino médio completo"},
        **{"Como me inscrever": ("1. O botão abre a página do curso no site do Instituto Aliança.\n"
                                 "2. Clique em «Inscreva-se agora» e preencha a inscrição.\n"
                                 "3. Aguarde o contato do Instituto Aliança. A página não diz o prazo de inscrição nem "
                                 "como é a escolha dos alunos.")},
        Notas=f"{HOJE}: criado pelo passo coletivos_2027_01.py a partir de {u}. {F13_ALIANCA}",
        **{"Nota da verificação": f"{HOJE}: lida a página do curso no site do Instituto Aliança."},
        Evidência=(f"gratuito: «Curso 100% gratuito» ({u}; lido a {HOJE}) | idade: «Ter entre 18 e 29 anos» ({u}) | "
                   f"escolaridade: «Ter concluído o ensino médio em escola pública ou privada com bolsa (apresentar "
                   f"comprovação)» ({u}) | turno: «Noturno, de Segunda a Quinta das 18h30 às 22h» ({u}) | duração: "
                   f"«Duração do Curso – 4 meses» ({u})"),
        **{"Campos comprovados": "gratuito, idade, escolaridade, turno, duração",
           "O que falta confirmar": "A página não diz o prazo de inscrição, quando começa a turma nem como é a seleção."}))
    # --- Instituto Aliança: Com.Domínio Digital 4.0 ---
    u = "https://institutoalianca.org.br/cdd/"
    linhas.append(linha(
        "alianca-cdd", Título="Desenvolvimento de Software (Com.Domínio Digital 4.0)", Entidade=ALIANCA, Link=u,
        Local="BR-PE", Modalidade="presencial", Região="Pernambuco", Cidade="Recife",
        Descrição=("Curso presencial e gratuito de desenvolvimento de software back-end em Recife, para jovens que querem "
                   "trabalhar com tecnologia. Dura 5 meses, de manhã ou à tarde, de segunda a sexta. Temas: lógica de "
                   "programação, Python, Java e banco de dados, além de habilidades para o trabalho. Dá certificado de 330 "
                   "horas, como curso de extensão da Universidade Estadual do Ceará (UECE). Tem lanche nos dias de aula e "
                   "passagens de ida e volta."),
        Necessidades="tecnologia, profissao", **{"Condição de acesso": "Morar em Recife (PE) e região metropolitana"},
        Requisitos=("Morar em Recife e região metropolitana.\nTer entre 18 e 29 anos.\nTer concluído o ensino médio em "
                    "escola pública, ou em escola privada com bolsa (com comprovação).\nTer certificado de reservista (para "
                    "rapazes).\nRenda familiar de até 3 salários mínimos.\nQuerer trabalhar na área de tecnologia."),
        Certificado="gratuito", Duração="5 meses", Turno="Manhã, Tarde",
        **{"Idade mínima": "18", "Idade máxima": "29", "Escolaridade mínima": "Ensino médio completo"},
        **{"Como me inscrever": ("1. O botão abre a página do curso no site do Instituto Aliança.\n"
                                 "2. Clique em «Inscreva-se agora» e preencha a inscrição.\n"
                                 "3. Aguarde o contato do Instituto Aliança. A página não diz o prazo de inscrição, o "
                                 "endereço das aulas nem como é a escolha dos alunos.")},
        Notas=f"{HOJE}: criado pelo passo coletivos_2027_01.py a partir de {u}. {F13_ALIANCA}",
        **{"Nota da verificação": f"{HOJE}: lida a página do curso no site do Instituto Aliança."},
        Evidência=(f"gratuito: «Curso 100% gratuito» ({u}; lido a {HOJE}) | certificado: «Certificado de 330 horas, como "
                   f"curso de extensão universitária, emitido pela Universidade Estadual do Ceará.» ({u}) | idade: «Ter "
                   f"entre 18 e 29 anos» ({u}) | escolaridade: «Ter concluído o ensino médio em escola pública ou privada "
                   f"com bolsa (apresentar comprovação)» ({u}) | turno: «Manhã ou tarde (Segunda à Sexta)» ({u}) | duração: "
                   f"«Duração do Curso – 5 meses» ({u}) | ajuda: «Lanche nos dias de aula»; «Passagens: Ida e volta do "
                   f"Anel A» ({u})"),
        **{"Campos comprovados": "gratuito, certificado, idade, escolaridade, turno, duração",
           "O que falta confirmar": ("A página não diz o prazo de inscrição, quando começa a turma, o endereço das aulas "
                                     "nem como é a seleção.")}))
    # --- Instituto Aliança: Escola Social do Varejo (uma linha por cidade) ---
    u = "https://institutoalianca.org.br/esv/"
    for cidade, uf, regiao in (("Salvador", "BA", "Bahia"), ("Recife", "PE", "Pernambuco")):
        linhas.append(linha(
            f"alianca-esv-{cidade.lower()}", Título=f"Escola Social do Varejo – {cidade}", Entidade=ALIANCA, Link=u,
            Local=f"BR-{uf}", Modalidade="misto", Região=regiao, Cidade=cidade,
            Descrição=("Curso gratuito do Instituto Aliança com o Instituto Carrefour que prepara para o primeiro emprego "
                       "no varejo. Dura 6 semanas, de manhã ou à tarde, com 2 encontros ao vivo de 2 horas por semana, "
                       "on-line, e 2 encontros presenciais. Trata de competências socioemocionais e digitais, do trabalho "
                       "no varejo e da preparação para processos seletivos. Dá certificado de 150 horas, como curso de "
                       "extensão da Universidade Estadual do Ceará (UECE), e empresta tablet com internet durante o curso."),
            Necessidades="profissao, mudar", **{"Condição de acesso": f"Morar em {cidade} ({uf}) e região"},
            Requisitos=(f"Morar em {cidade} e região.\nTer entre 17 e 29 anos ou entre 50 e 65 anos.\nEstar no 3.º ano ou "
                        f"já ter concluído o ensino médio em escola pública.\nTer certificado de reservista (para rapazes)."
                        f"\nRenda familiar de até 3 salários mínimos."),
            Certificado="gratuito", Duração="6 semanas", Turno="Manhã, Tarde",
            **{"Idade mínima": "17", "Escolaridade mínima": "Ensino médio incompleto"},
            **{"Como me inscrever": ("1. O botão abre a página do curso no site do Instituto Aliança.\n"
                                     "2. Clique em «Inscreva-se agora» e preencha a inscrição.\n"
                                     "3. Aguarde o contato do Instituto Aliança. A página não diz o prazo de inscrição nem "
                                     "o lugar dos encontros presenciais.")},
            Notas=(f"{HOJE}: criado pelo passo coletivos_2027_01.py a partir de {u}. Uma linha por cidade (M8). "
                   f"{F13_ALIANCA}"),
            **{"Nota da verificação": f"{HOJE}: lida a página do curso no site do Instituto Aliança."},
            Evidência=(f"gratuito: «Curso 100% gratuito» ({u}; lido a {HOJE}) | certificado: «Certificado de 150 horas, "
                       f"como curso de extensão universitária, emitido pela Universidade Estadual do Ceará.» ({u}) | idade: "
                       f"«Ter entre 17 e 29 anos ou entre 50 e 65 anos» ({u}) | escolaridade: «Estar cursando o 3° ano ou "
                       f"já ter concluído o ensino médio em escola pública» ({u}) | onde: «Morar em Salvador e região "
                       f"(Bahia) ou Recife e região (Pernambuco)»; «100% gratuito e Online (Com 2 encontros presenciais)» "
                       f"({u}) | duração: «6 semanas» ({u})"),
            **{"Campos comprovados": "gratuito, certificado, idade, escolaridade, duração",
               "O que falta confirmar": ("A página não diz o prazo de inscrição, quando começa a turma, o lugar dos "
                                         "encontros presenciais nem como é a seleção.")}))
    # --- Missão Paz: português para migrantes ---
    u = "https://missaonspaz.org/cursos-de-portugues/"
    linhas.append(linha(
        "missaopaz-portugues", Título="Português para migrantes e refugiados (Básico 1 e Básico 2)",
        Entidade="Missão Paz", Link=u, Local="BR-SP", Modalidade="presencial", Região="São Paulo", Cidade="São Paulo",
        Descrição=("Curso gratuito de português para migrantes, solicitantes de refúgio e refugiados, nos níveis Básico 1 e "
                   "Básico 2, com professores voluntários. Há aulas presenciais na sede da Missão Paz, no centro de São "
                   "Paulo, e também on-line. As aulas são de segunda a quinta, das 9h às 11h45. Pessoas de outras cidades, "
                   "estados e países podem pedir a inscrição; o pedido é avaliado conforme a disponibilidade de "
                   "professores."),
        Necessidades="portugues", **{"Condição de acesso": "Migrantes, solicitantes de refúgio e refugiados"},
        Requisitos="Ser migrante, solicitante de refúgio ou refugiado.", Certificado="desconhecido", Duração="",
        Turno="Manhã",
        **{"Como me inscrever": ("1. Mande uma mensagem de WhatsApp para 11 3340-6953, ou vá à sede da Missão Paz: Rua do "
                                 "Glicério, 225, Liberdade, centro de São Paulo.\n"
                                 "2. O atendimento do setor é às segundas, terças e quartas, das 9h às 11h30 e das 13h30 "
                                 "às 16h30.\n"
                                 "3. O botão abre a página do curso, que também tem um formulário de pedido de "
                                 "inscrição.")},
        Notas=f"{HOJE}: criado pelo passo coletivos_2027_01.py a partir de {u}. {F13_MISSAO}",
        **{"Nota da verificação": f"{HOJE}: lida a página dos cursos de português no site da Missão Paz."},
        Evidência=(f"gratuito: «O curso é gratuito e as solicitações de inscrição podem ser feitas através do formulário "
                   f"abaixo ou diretamente na sede da Missão Paz.» ({u}; lido a {HOJE}) | turno: «Aulas: segunda até "
                   f"quinta-feira 9h às 11h45» ({u}) | onde: «oferece aulas para o aprendizado da Língua Portuguesa na "
                   f"modalidade presencial e online»; «Rua do Glicério, nº225, no Bairro da Liberdade» ({u}) | inscrição: "
                   f"«você pode mandar uma mensagem por Whatsapp para 11 3340-6953 ou vir até a sede da Missão Paz» ({u})"),
        **{"Campos comprovados": "gratuito, turno",
           "O que falta confirmar": "A página não diz a duração, as datas das turmas nem se há certificado."}))
    # --- TransEmpregos: TRANS-formAção ---
    u = "https://www.transempregos.com.br/transformacao"
    linhas.append(linha(
        "transempregos-transformacao", Título="TRANS-formAção: preparação para o mercado de trabalho",
        Entidade="TransEmpregos", Link=u, Local="online", Modalidade="online", Região="", Cidade="",
        Descrição=("Curso on-line gratuito para pessoas trans que querem se preparar para entrar no mercado de trabalho, "
                   "feito pela TransEmpregos com o Mães pela Diversidade e apoio do Google.org. Tem quatro módulos: "
                   "habilidades subjetivas (liderança e comunicação profissional), identidade profissional (currículo, "
                   "entrevista e busca de emprego), conhecimentos jurídicos (formas de contratação, direitos e deveres) e "
                   "habilidades digitais (ferramentas do Google). Ao terminar os quatro módulos há uma prova e um "
                   "certificado do programa. Os conteúdos são acessíveis para pessoas com deficiência auditiva."),
        Necessidades="mudar, digital", **{"Condição de acesso": "Pessoas trans"},
        Requisitos="Ser pessoa trans.", Certificado="sim", Duração="",
        **{"Como me inscrever": ("1. O botão abre a página do curso no site da TransEmpregos.\n"
                                 "2. Clique em «Faça seu cadastro» e preencha o cadastro gratuito.\n"
                                 "3. Estude os quatro módulos no seu ritmo.\n"
                                 "4. Ao terminar, faça a prova para receber o certificado do programa.")},
        Notas=f"{HOJE}: criado pelo passo coletivos_2027_01.py a partir de {u}. {F13_TRANS}",
        **{"Nota da verificação": f"{HOJE}: lida a página do curso no site da TransEmpregos."},
        Evidência=(f"gratuito: «Faça seu cadastro gratuito e comece seu curso hoje mesmo.» ({u}; lido a {HOJE}) | "
                   f"certificado: «Ao completar os 4 (quatro) módulos, você terá acesso a uma prova para testar os novos "
                   f"conhecimentos adquiridos e a um certificado exclusivo do programa.» ({u}) | situação: «comece seu "
                   f"curso hoje mesmo» ({u})"),
        **{"Campos comprovados": "gratuito, certificado, situação",
           "O que falta confirmar": ("A página não diz a carga horária nem se o certificado tem algum custo (diz só "
                                     "«certificado exclusivo do programa»).")}))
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
        print(" ", c["ID"], c["Título"], "|", c["Entidade"], "|", c["Cidade"])
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Evidência") if (r.get(k) or "") != c[k]}
            if mud:
                alteracoes.append((r["_linha"], mud))
    print(f"Linhas já gravadas a atualizar: {len(alteracoes)}.")
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Coletivos 01/2027", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
