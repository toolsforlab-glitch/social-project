"""Cursos achados na varredura dedicada de coletivos e entidades de apoio, estado a estado (01/01/2027).

Fontes públicas (F1, sem F13): IFPA Campus Belém (Português para Refugiados e Imigrantes, vagas remanescentes) e Prefeitura de
Curitiba (Português para Migrantes e Refugiados). Organizações (F3, F12), com a checagem de reputação F13 sem sinais de
problema (resultado nas Notas): Instituto Pe. Vilson Groh (pré-vestibular, I12) e ReforAMAR (Servente de Pedreiro). Decisão do
responsável: «Continua, faz tudo» e «Pode publicar todos, não temos sinais negativos». Páginas lidas a 01/01/2027 a partir
do computador do responsável, sem enviar nada. O Termo Aditivo do IFPA e o edital do pré-vestibular do IVG são PDF e não foram
abertos: as datas vêm das páginas.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
COMUM = {"País": "BR", "Perfis": "todos", "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE,
         "Origem": "coletivos_2027_02", "Destino do link": "pagina"}


def linha(chave, **campos):
    cid = "C-" + hashlib.sha1(f"coletivos|{chave}".encode("utf-8")).hexdigest()[:8]
    base = {"ID": cid, "Estado": "Publicado", **COMUM, **VERIFICACAO_INICIAL, "Situação das inscrições": "Aberto",
            "Verificar automaticamente": "FALSE", "Origem da descrição": DESCRICAO_RESUMO, "Inscrições até": "",
            "Início": ""}
    base.update(campos)
    base["Página do curso"] = base["Link"]
    return base


def montar():
    linhas = []
    # --- IFPA Campus Belém ---
    u = "https://prosel.ifpa.edu.br/portugues-para-refugiados-e-imigrantes-belem-2027"
    f_abre = "Termo Aditivo – 10 vagas remanescentes | Formulário de Inscrição (04 a 06 de janeiro de 2027)"
    linhas.append(linha(
        "ifpa-belem-portugues-refugiados-2027", Título="Português para Refugiados e Imigrantes",
        Entidade="Instituto Federal do Pará (IFPA) – Campus Belém", Link=u, Local="BR-PA", Modalidade="presencial",
        Região="Pará", Cidade="Belém",
        Descrição=("Curso gratuito de português do IFPA para refugiados, solicitantes de refúgio, migrantes e imigrantes que "
                   "moram em Belém ou na região metropolitana e querem se comunicar melhor em língua portuguesa. Tem 40 "
                   "horas, à noite, no Campus Belém, de 26/01 a 27/04/2027. Há 10 vagas remanescentes, com inscrição de 4 a "
                   "6 de janeiro de 2027. A seleção é por ordem de inscrição."),
        Necessidades="portugues",
        **{"Condição de acesso": "Refugiados, solicitantes de refúgio, migrantes e imigrantes de Belém e região"},
        Requisitos=("Ser refugiado, solicitante de refúgio, migrante ou imigrante.\nMorar em Belém ou na região "
                    "metropolitana.\nTer 18 anos ou mais."),
        Certificado="desconhecido", Duração="40 horas", Turno="Noite",
        **{"Inscrições até": "2027-01-06", "Início": "2027-01-26", "Inscrições abrem em": "2027-01-04",
           "Situação das inscrições": "Por abrir", "Idade mínima": "18",
           "Documentos pedidos": ("documento de identificação com foto, comprovante de residência, documento que comprove "
                                  "a condição migratória (quando houver)"),
           "Como me inscrever": ("1. De 4 a 6 de janeiro de 2027, preencha o formulário de inscrição das 10 vagas "
                                 "remanescentes. O botão abre a página do edital, onde está o link do formulário.\n"
                                 "2. A inscrição é gratuita e feita só pela internet.\n"
                                 "3. As vagas são preenchidas por ordem de inscrição.\n"
                                 "4. Acompanhe o resultado e as orientações de matrícula na mesma página.")},
        Notas=(f"{HOJE}: criado pelo passo coletivos_2027_02.py a partir da página do Edital n.º 28/2026 do IFPA Campus "
               f"Belém ({u}), lida a partir do computador do responsável. A primeira inscrição foi de 8 a 10/12/2026 (25 "
               f"vagas); o Termo Aditivo abriu 10 vagas remanescentes (PDF não aberto). Depois de 06/01, fica Encerrado."),
        **{"Nota da verificação": f"{HOJE}: lida a página do edital no site de processos seletivos do IFPA."},
        Evidência=(f"gratuito: «Curso gratuito»; «As inscrições são gratuitas e serão realizadas exclusivamente on-line» "
                   f"({u}; lido a {HOJE}) | abertura: «{f_abre}» ({u}) | data: «{f_abre}» ({u}) | início: «Período de "
                   f"realização: 26/01 a 27/04/2027» ({u}) | idade: «com idade mínima de 18 anos» ({u}) | turno: «Turno: "
                   f"noturno» ({u}) | duração: «Carga horária: 40 horas» ({u}) | vagas: «A seleção será realizada por "
                   f"ordem de inscrição, até o preenchimento das vagas.» ({u}) | documentos: «Documento de identificação "
                   f"com foto; Comprovante de residência; Documento que comprove a condição migratória (quando houver).» "
                   f"({u})"),
        **{"Campos comprovados": "gratuito, abertura, data, início, idade, turno, duração, vagas, documentos",
           "O que falta confirmar": "O Termo Aditivo (PDF) não foi aberto. A página não fala de certificado."}))
    # --- Prefeitura de Curitiba ---
    u = "https://educacao.curitiba.pr.gov.br/conteudo/curso-gratuito-de-portugues-para-migrantes-e-refugiados/12767"
    linhas.append(linha(
        "curitiba-portugues-migrantes", Título="Português para Migrantes e Refugiados",
        Entidade="Prefeitura de Curitiba (Secretaria Municipal da Educação)", Link=u, Local="BR-PR",
        Modalidade="presencial", Região="Paraná", Cidade="Curitiba",
        Descrição=("Curso gratuito de português como língua de acolhimento, da Secretaria Municipal da Educação de "
                   "Curitiba, para migrantes e refugiados. Existe desde 2013 e é dado em escolas municipais: no 1.º "
                   "semestre de 2026 eram 27 escolas. As aulas são duas vezes por semana, às segundas e quartas ou às "
                   "terças e quintas, das 19h às 21h. Para famílias com crianças de 6 meses a 8 anos, as escolas têm salas "
                   "de acolhimento, para os responsáveis poderem estudar."),
        Necessidades="portugues", **{"Condição de acesso": "Migrantes e refugiados"},
        Requisitos="Ser migrante ou refugiado.", Certificado="desconhecido", Duração="", Turno="Noite",
        **{"Como me inscrever": ("1. Ligue para (41) 3350-3019 ou mande mensagem de WhatsApp para (41) 9 8535-0831 (só "
                                 "mensagens), das 8h às 12h e das 13h às 17h, e pergunte pelas matrículas e pela escola "
                                 "mais perto de você.\n"
                                 "2. O botão abre a página do curso, que tem a lista das escolas que oferecem as aulas.\n"
                                 "3. A página ainda mostra as informações de 2026; as matrículas de 2027 ainda não foram "
                                 "anunciadas lá.")},
        Notas=(f"{HOJE}: criado pelo passo coletivos_2027_02.py a partir da página oficial ({u}), lida a partir do "
               f"computador do responsável. A lista de escolas está num arquivo do Google Drive ligado na página (não "
               f"aberto). A página fala do 1.º semestre de 2026 e diz que as matrículas do 2.º semestre seriam divulgadas "
               f"em julho: rever quando sair 2027."),
        **{"Nota da verificação": f"{HOJE}: lida a página do curso no site da Secretaria Municipal da Educação."},
        Evidência=(f"gratuito: «Curso gratuito de Português para Migrantes e Refugiados» ({u}; lido a {HOJE}) | turno: «As "
                   f"aulas acontecem duas vezes por semana, segundas e quartas ou terças e quintas das 19h às 21h.» ({u}) | "
                   f"onde: «é ofertado em 27 escolas municipais da Rede Municipal de Ensino (RME) de Curitiba» ({u}) | "
                   f"inscrição: «Ligue para (41) 3350-3019 / WhatsApp (41) 9 8535-0831 – Somente mensagens. Das 8h às 12h / "
                   f"das 13h às 17h.» ({u})"),
        **{"Campos comprovados": "gratuito, turno",
           "O que falta confirmar": ("A página não tem as datas de matrícula de 2027, a duração nem fala de certificado. A "
                                     "lista de escolas (arquivo ligado na página) não foi aberta.")}))
    # --- Instituto Pe. Vilson Groh: pré-vestibular ---
    u = "https://redeivg.org.br/ivg-anuncia-inscricoes-para-o-pode-crer-e-pre-vestibular-em-2027/"
    f13 = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ 13.188.828/0001-67 ativo desde "
           "21/01/2011; sem sanções na página da organização no Portal da Transparência; busca de notícias no Google só com "
           "resultados favoráveis (repasse de multa pela Justiça do Trabalho, Criança Esperança, visita do Ministério "
           "Público de Santa Catarina).")
    linhas.append(linha(
        "ivg-pre-vestibular-2027", Título="Pré-Vestibular Rede IVG 2027", Entidade="Instituto Pe. Vilson Groh (IVG)",
        Link=u, Local="BR-SC", Modalidade="presencial", Região="Santa Catarina", Cidade="Florianópolis",
        Descrição=("Pré-vestibular gratuito do Instituto Pe. Vilson Groh, em parceria com a UNISUL Florianópolis, com "
                   "professores voluntários. Prepara para o Enem e outros vestibulares. É para jovens de comunidades "
                   "periféricas ou áreas de vulnerabilidade social. A seleção tem análise de documentos e entrevista "
                   "presencial, de 1 a 23 de fevereiro; os aprovados saem em 26 de fevereiro e as aulas começam em 8 de "
                   "março de 2027. Têm prioridade os jovens que participaram de projetos da Rede IVG."),
        Necessidades="materias", **{"Condição de acesso": "Morar em comunidades periféricas ou áreas de vulnerabilidade social"},
        Requisitos=("Renda familiar por pessoa de até 1,5 salário mínimo.\nTer estudado em escola pública, social ou "
                    "particular com bolsa de, no mínimo, 50%.\nTer concluído o ensino médio ou concluí-lo em 2027.\nMorar "
                    "em comunidades periféricas ou áreas de vulnerabilidade social."),
        Certificado="desconhecido", Duração="",
        **{"Inscrições até": "2027-02-12", "Início": "2027-03-08", "Escolaridade mínima": "Ensino médio incompleto",
           "Renda máxima": "Renda familiar por pessoa de até 1,5 salário mínimo",
           "Como me inscrever": ("1. Até 12/02/2027, leia o edital e preencha o formulário de inscrição. O botão abre a "
                                 "página do IVG com os dois links («Acesse o edital de seleção» e «Realize sua "
                                 "inscrição»).\n"
                                 "2. De 1 a 23 de fevereiro há análise dos documentos e entrevista presencial.\n"
                                 "3. Os aprovados saem em 26 de fevereiro.\n"
                                 "4. As aulas começam em 8 de março de 2027.")},
        Notas=(f"{HOJE}: criado pelo passo coletivos_2027_02.py a partir da página do IVG ({u}). Entra pela I12; a seleção "
               f"é por critérios sociais (renda, escola pública, território), com entrevista (I5). O edital em PDF não foi "
               f"aberto. {f13}"),
        **{"Nota da verificação": f"{HOJE}: lida a página do IVG com o calendário de 2027."},
        Evidência=(f"gratuito: «o Pré-Vestibular Rede IVG oferece formação gratuita para jovens que desejam ingressar no "
                   f"ensino superior» ({u}; lido a {HOJE}) | data: «As inscrições para a turma de 2027 seguem até 12 de "
                   f"fevereiro.» ({u}) | início: «o início das aulas ocorrerá em 8 de março» ({u}) | renda: «Possuir renda "
                   f"familiar per capita de até 1,5 salário mínimo» ({u}) | escolaridade: «Ter concluído o Ensino Médio ou "
                   f"concluí-lo em 2027» ({u}) | seleção: «O processo seletivo prevê análise documental e entrevistas "
                   f"presenciais entre 1º e 23 de fevereiro.» ({u})"),
        **{"Campos comprovados": "gratuito, data, início, renda, escolaridade",
           "O que falta confirmar": ("O edital (PDF) não foi aberto: endereço e horário das aulas, número de vagas e "
                                     "documentos pedidos.")}))
    # --- ReforAMAR: Servente de Pedreiro ---
    u = "https://reforamar.org.br/nossos-projetos/capacita/"
    f13 = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ 41.282.105/0001-68 ativo desde "
           "10/03/2021 (organização nova); sem sanções na página do Portal da Transparência, que regista recursos federais "
           "recebidos; busca no Google com notícias favoráveis e nenhuma queixa. Um resultado sobre um processo criminal, "
           "num site de acórdãos, não foi aberto (não parecia tratar da organização).")
    linhas.append(linha(
        "reforamar-servente-pedreiro", Título="Servente de Pedreiro", Entidade="ReforAMAR", Link=u, Local="BR-RN",
        Modalidade="presencial", Região="Rio Grande do Norte", Cidade="Natal",
        Descrição=("Curso gratuito da ONG ReforAMAR, de Natal, que prepara para o primeiro emprego na construção civil. "
                   "Tem 54 horas, com cerca de 70% de prática nas obras sociais da organização. As aulas são aos fins de "
                   "semana, das 8h às 17h, com lanche (o aluno leva o almoço; calçado fechado é obrigatório). Não exige "
                   "escolaridade. É para pessoas em situação de vulnerabilidade social, com prioridade para mulheres, "
                   "jovens em busca do primeiro emprego e pessoas com 50 anos ou mais. Quem conclui recebe certificado."),
        Necessidades="profissao", **{"Condição de acesso": "Pessoas em situação de vulnerabilidade social"},
        Requisitos="Não exige escolaridade.", Certificado="sim", Duração="54 horas", Turno="Manhã, Tarde",
        **{"Como me inscrever": ("1. O botão abre a página do ReforAMAR Capacita.\n"
                                 "2. Clique em «Quero me inscrever» e preencha a ficha de inscrição para entrar na seleção "
                                 "de alunos.\n"
                                 "3. Aguarde o contato da equipe. A página não diz as datas da turma nem o endereço das "
                                 "aulas.")},
        Notas=f"{HOJE}: criado pelo passo coletivos_2027_02.py a partir de {u}. {f13}",
        **{"Nota da verificação": f"{HOJE}: lida a página do ReforAMAR Capacita."},
        Evidência=(f"gratuito: «Os cursos são gratuitos para os alunos.»; «Servente de Pedreiro 54 horas · Presencial · "
                   f"Gratuito» ({u}; lido a {HOJE}) | certificado: «Quem conclui recebe certificado de participação e "
                   f"formação.» ({u}) | situação: «Inscrições abertas Servente de Pedreiro» ({u}) | duração: «54 horas» "
                   f"({u}) | turno: «Aos fins de semana Aulas das 8h às 17h.» ({u}) | escolaridade: «Sem exigência de "
                   f"escolaridade» ({u})"),
        **{"Campos comprovados": "gratuito, certificado, situação, duração, turno",
           "O que falta confirmar": ("A página não diz as datas da turma, o endereço das aulas nem como é a seleção dos "
                                     "alunos.")}))
    # --- Instituto Luciano Barreto Júnior (Aracaju) ---
    u = "https://www.ilbj.org.br/noticias/ilbj-abre-inscricoes-para-650-vagas-no-projeto-conectando-com-a-vida-2027-1/"
    f13 = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ 05.547.777/0001-94 ativo desde "
           "23/01/2003; sem sanções na página da organização no Portal da Transparência; busca no Google sem queixas nem "
           "notícias de problema.")
    linhas.append(linha(
        "ilbj-conectando-com-a-vida-2027-1", Título="Projeto Conectando com a Vida 2027.1",
        Entidade="Instituto Luciano Barreto Júnior (ILBJ)", Link=u, Local="BR-SE", Modalidade="presencial",
        Região="Sergipe", Cidade="Aracaju",
        Descrição=("Formação gratuita de dez meses do Instituto Luciano Barreto Júnior, em Aracaju, para jovens de 14 a 24 "
                   "anos que estudam ou estudaram na rede pública. São 650 vagas. Tem aulas de Português, Matemática, "
                   "Cidadania, Trabalho e Informática, num total de 340 horas, com certificado ao final. Os jovens também "
                   "têm acesso a cursos complementares, como Inglês e Libras."),
        Necessidades="materias, digital, mudar", **{"Condição de acesso": "Estudar ou ter estudado na rede pública de ensino"},
        Requisitos="Ter entre 14 e 24 anos.\nEstudar ou ter estudado na rede pública de ensino.",
        Certificado="sim", Duração="10 meses (340 horas)",
        **{"Inscrições até": "2027-01-29", "Idade mínima": "14", "Idade máxima": "24",
           "Como me inscrever": ("1. Até 29/01/2027, faça a inscrição pela internet, no sistema acadêmico do ILBJ "
                                 "(academico.ilbj.org.br), ou vá à sede do Instituto: Avenida Barão de Maruim, 442, Centro, "
                                 "Aracaju.\n"
                                 "2. O botão abre a notícia do ILBJ com as informações e o caminho para o sistema.\n"
                                 "3. A inscrição faz parte de um processo seletivo. A página do ILBJ não explica como é a "
                                 "seleção: pergunte pelo WhatsApp (79) 3224-2323.")},
        Notas=(f"{HOJE}: criado pelo passo coletivos_2027_02.py a partir da notícia oficial do ILBJ ({u}). A imprensa local "
               f"(Click Sergipe, lida no Chrome) diz que a seleção é por um formulário socioeconômico, sem prova, e que o "
               f"classificado tem 72 horas para ir à sede; por ser notícia, isso não entrou no cartão (F4). {f13}"),
        **{"Nota da verificação": f"{HOJE}: lida a notícia oficial no site do ILBJ."},
        Evidência=(f"gratuito: «São 650 vagas gratuitas destinadas a jovens com idade entre 14 e 24 anos que estudam ou "
                   f"estudaram na rede pública de ensino.» ({u}; lido a {HOJE}) | data: «As inscrições seguem até o dia 29 "
                   f"de janeiro de 2027.» ({u}) | idade: «jovens com idade entre 14 e 24 anos» ({u}) | certificado: "
                   f"«totalizando 340 horas de atividades e com certificação ao final» ({u}) | duração: «Com duração de dez "
                   f"meses» ({u}) | inscrição: «Os interessados podem realizar a inscrição pela internet, por meio do "
                   f"sistema acadêmico do ILBJ, ou presencialmente, na sede do Instituto, localizada na Avenida Barão de "
                   f"Maruim, nº 442, Centro, em Aracaju.» ({u})"),
        **{"Campos comprovados": "gratuito, data, idade, certificado, duração",
           "O que falta confirmar": ("A página oficial não explica como é a seleção, os horários das aulas nem quando "
                                     "começam.")}))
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
