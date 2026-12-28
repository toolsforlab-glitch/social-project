"""Vigia páginas oficiais que ainda não têm leitor próprio porque, quando foram vistas, não havia nada aberto.

Para cada página, guarda-se a frase que ela mostra quando está FECHADA. Se a página abrir e a frase sumir, a rotina
abre uma pendência para o responsável (e para o Claude montar o leitor próprio a partir da página aberta).
Não muda cursos nem turmas.
"""
import urllib.parse
import json
import re
import sys

from base import Base, carregar_config, registar_pendencia
from comum import baixar

VIGIAS = [
    {"nome": "Senac Pernambuco (Programa Senac de Gratuidade)",
     "url": "https://intranet.pe.senac.br/dr/nova/psgnet/",
     "fechado": "não existe processo de inscrição aberto",
     "verificar": "O Senac PE abriu inscrições: peça ao Claude para montar o leitor próprio a partir da página "
                  "(enquanto está aberta). A pendência de 23/11 sobre o Senac PE pode ser fechada depois disso."},
    # SENAI Bahia (cursos técnicos com bolsa): saiu em 23/11/2026, porque a entrada exige nota do ENEM (regra: cursos
    # com prova ficam fora); o vigia foi retirado.
    # Senac Paraíba: o catálogo de matrículas tem o tipo de formação «Seleção PSG» (código 5); em 23/11/2026 estava
    # vazio. A resposta deste endereço traz também campos internos de pagamento do Senac PB: só se conta o número
    # de turmas, nada mais é lido nem guardado.
    {"nome": "Senac Paraíba (Seleção PSG no catálogo de matrículas)",
     "url": "https://pb.senac.br/matriculas/matricula/cursos-tecnicos/get-turmas.php?json="
            "%7B%22search%22%3A%22%22%2C%22nivel%22%3A%5B%5D%2C%22area%22%3A%22%22%2C%22cidade%22%3A%22%22%2C"
            "%22unidade%22%3A%22%22%2C%22tpFormacao%22%3A%5B%225%22%5D%2C%22turnos%22%3A%5B%5D%2C"
            "%22dataInicial%22%3A%22%22%2C%22dataFinal%22%3A%22%22%7D",
     # 15/12/2026: a resposta é {"turmas": [...], "avisos": [...]} e o filtro «tpFormacao» não é aplicado (vêm todas
     # as 179 turmas, todas com vagas «Comercial», pagas); contava-se as 2 chaves e dava «apareceram 2 turmas» todo dia.
     # Agora contam-se só as turmas da lista cujo tipo de formação ou tipo de vaga diz PSG ou gratuidade.
     "contar_json": True, "caminho": ["turmas"], "filtro_json": r"PSG|gratuid",
     "link": "https://pb.senac.br/matriculas/matricula/cursos-tecnicos/index.php",
     "verificar": "Apareceram turmas «Seleção PSG» (gratuitas) no catálogo do Senac PB: peça ao Claude para montar o "
                  "leitor próprio enquanto estão abertas (filtro «Tipo de formação: Seleção PSG»)."},
    # Senac Sergipe: o portal do PSG (psg.se.senac.br/cursos) lê a lista pública /api/course/filter; em 23/11/2026 tinha
    # 0 cursos. Conta-se meta.totalItems.
    # Senac Sergipe (PSG): o vigia achou as primeiras 22 turmas a 9/12/2026; desde então a lista é lida todos os dias
    # pelo leitor próprio senac_se.py (psg.se.senac.br/api/course/filter).
    # Qualifica Paraná (SENAI PR, Escolas Móveis): desde 15/12/2026 tem leitor próprio (qualifica_pr.py), já não é vigiado.
    # SENAI PR, cursos técnicos gratuitos (Programa de Gratuidade do Sistema Fiep): o edital 001/2027 teve inscrições de
    # 16/10 a 15/11/2026 (já fechadas em 28/11/2026). Quando a página mostrar outro período, há edital novo.
    {"nome": "SENAI Paraná (cursos técnicos gratuitos, Programa de Gratuidade)",
     "url": "https://www.sistemafiep.org.br/gratuidade/cursostecnicos/",
     # 15/12/2026: a página já não mostra «16/10 a 15/11/2026» (só o passo a passo com as datas soltas) e está nas
     # chamadas para matrícula do edital 2027; enquanto houver a lista de convocados, não há edital novo.
     "fechado": "Baixar lista de convocados",
     "verificar": "A página dos cursos técnicos gratuitos do SENAI PR mudou o período de inscrições: veja se há edital "
                  "novo aberto e peça ao Claude para o ler."},
    # Programa Vencer (Governo de Rondônia, SEAS; cursos do SENAI e do Senac para quem está no CadÚnico, com auxílio):
    # a 3ª edição de 2026 está no site (C-09b3246d, inscrições até 30/11/2026). A página tem as datas da edição; quando
    # a frase das datas mudar, abriu outra edição ou reabertura (27/11/2026).
    {"nome": "Programa Vencer (Governo de Rondônia, SEAS)",
     "url": "https://rondoniasocial.ro.gov.br/vencer/",
     # 15/12/2026: desde 01/12 a página diz «INSCRIÇÕES ENCERRADAS» (3.ª edição fechada); quando sair, abriu outra.
     # 27/12/2026 (revisão das vigias): «ENCERRADAS» aparece 4 vezes e continuaria na página se abrisse uma edição
     # nova ao lado da 3.ª; agora a vigia também dispara se aparecer «INSCRIÇÕES ABERTAS».
     "fechado": "INSCRIÇÕES ENCERRADAS", "fechado_re": r"\A(?![\s\S]*INSCRI\S{1,20}ES\s+ABERTAS)[\s\S]*ENCERRADAS",
     "verificar": "A página do Programa Vencer mudou as datas (nova edição ou reabertura): leia o edital novo e atualize "
                  "ou crie o curso (Edital nº 6/2026/SEAS-CODS era o da 3ª edição)."},
    # SENAI Rio Grande do Norte: desde 26/11/2026 tem leitor próprio (senai_rn.py), já não é vigiado.
    # Senac Rio Grande do Norte: a página do Programa de Bolsas mostra o último edital; em 23/11/2026 só tinha o
    # resultado do edital 006/2026 (fechado). Quando o texto mudar, saiu edital novo.
    {"nome": "Senac Rio Grande do Norte (Programa de Bolsas / PSG)",
     "url": "https://lp.rn.senac.br/programa-de-bolsa",
     "fechado": "RESULTADO EDITAL Nº 006_2026",
     "verificar": "O Senac RN mudou a página do Programa de Bolsas (provavelmente edital novo): peça ao Claude para ler o "
                  "edital e montar o leitor próprio."},
    # SENAI Amazonas: as páginas da FIEAM não abrem a partir do GitHub (Cloudflare); o leitor (senac_ma.py, fonte «Senai
    # AM») procura os PDFs da chamada seguinte pelos nomes habituais. Reserva: se o Google Notícias tiver notícias
    # recentes da abertura e o leitor ainda não tiver achado a chamada, abre-se uma pendência.
    {"nome": "SENAI Amazonas (Chamada Pública de gratuidade)",
     "rss": "https://news.google.com/rss/search?q=%22Senai%22+Amazonas+vagas+gratuitas&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"senai[\s-]*(?:amazonas|am)\b.*(?:vagas|inscri)|(?:vagas|inscri).*senai[\s-]*(?:amazonas|am)\b",
     "dias": 10, "estado_leitor": "estado/senai_am_chamadas.json",
     "link": "https://fieam.org.br/senai/chamada-publica/",
     "verificar": "Há notícias de uma Chamada Pública nova do SENAI AM e o leitor não achou o PDF (nome novo): peça ao "
                  "Claude para abrir fieam.org.br/senai/chamada-publica/ no navegador e juntar os links da chamada e da "
                  "programação ao estado (estado/senai_am_chamadas.json)."},
    # SENAI Bahia: cada processo seletivo de curso gratuito (parcerias com empresas, programas como o CIMATEC Plural)
    # ganha uma página própria no WordPress do site, com formato diferente de processo para processo, e as inscrições
    # duram uma ou duas semanas. A lista pública de páginas (/wp-json/wp/v2/pages) é lida com as palavras abaixo; uma
    # página nova (que não estava na leitura anterior) abre uma pendência para se criar o curso a partir da página e do
    # edital. Os cursos técnicos com bolsa ficam fora (a bolsa exige nota do ENEM; regra: cursos com prova ficam fora).
    {"nome": "SENAI Bahia (processos seletivos de cursos gratuitos)",
     # 27/12/2026 (revisão das vigias): o site foi refeito em meados de dezembro; os processos seletivos passaram a
     # ser um tipo próprio (/wp-json/wp/v2/processo_seletivo, páginas em /parceria-com-empresas/…) e a busca antiga
     # nas páginas devolvia uma lista vazia (no GitHub, erro), sem aviso. A página antiga do link dá 404.
     # Ensaio de 27/12: mesmo no endereço novo, o site recusa o GitHub (HTTPError); no Chrome abre. Enquanto for
     # assim, esta vigia não lê nada. Decisão do responsável (27/12/2026): a lista passa a ser lida também na tarefa
     # semanal do Chrome (passo 3c), que compara com estado/senai_ba_paginas.json e avisa das páginas novas.
     "wp": ["https://www.senaibahia.com.br/wp-json/wp/v2/processo_seletivo?orderby=modified"
            "&per_page=30&_fields=link,title,modified"],
     "estado": "estado/senai_ba_paginas.json", "dias": 30,
     "link": "https://www.senaibahia.com.br/curso/cursos-gratuitos/",
     "verificar": "O SENAI Bahia publicou a página de um processo seletivo novo. Abra a página e o edital: entra se o "
                  "curso for gratuito (escrito), a seleção não tiver prova (ordem de inscrição, sorteio ou análise de "
                  "documentos) e as inscrições estiverem abertas. Peça ao Claude para criar o curso."},
    # Secretaria da Educação da Bahia (SEC): cursos técnicos subsequentes ao ensino médio (Prosub), gratuitos, com vagas
    # por sorteio eletrônico (sorteio pode entrar; o site avisa). As inscrições abrem duas vezes por ano (em 2026: 09/01 e
    # junho/julho) e duram poucas semanas. Quando sair notícia de inscrições abertas, abre-se uma pendência para se criar
    # o curso a partir do edital oficial (www.ba.gov.br/educacao).
    {"nome": "SEC Bahia (cursos técnicos subsequentes por sorteio)",
     "rss": "https://news.google.com/rss/search?q=%22sorteio+eletr%C3%B4nico%22+%22cursos+t%C3%A9cnicos%22+Bahia&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"^(?=.*(inscri|abre|abertas))(?=.*(cursos? t[ée]cnicos?|sorteio))", "dias": 10,
     "link": "https://www.ba.gov.br/educacao/noticias",
     "resumo": "notícias recentes de inscrições para o sorteio dos cursos técnicos",
     "verificar": "A SEC Bahia abriu inscrições para o sorteio de vagas nos cursos técnicos subsequentes (gratuitos, para "
                  "quem terminou o ensino médio). Abra o edital oficial em www.ba.gov.br/educacao e peça ao Claude para "
                  "criar o curso com o período de inscrição, os requisitos e o aviso de que as vagas são por sorteio."},
    # Piauí: desde 19/11/2026 o certificado de psg.pi.senac.br está expirado (confirmado em 25/11: Let's Encrypt, válido
    # até 19/11/2026) e o leitor do Senac PI não abre a lista; a verificação de segurança não é desligada. O site
    # principal (www.pi.senac.br) só liga para o portal do PSG. Enquanto isso, as notícias avisam quando abrem vagas.
    # A Seduc PI (Mais Formação, Mais Renda) recusa ligações do GitHub: também por notícias.
    {"nome": "Senac Piauí (PSG; portal com certificado expirado)",
     "rss": "https://news.google.com/rss/search?q=%22Senac%22+Piau%C3%AD+vagas+gratuitas&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"^(?=.*senac)(?=.*(piau[íi]|teresina|parna[íi]ba|picos|floriano))(?=.*(vagas|inscri|gratuit))", "dias": 10,
     "link": "https://news.google.com/search?q=Senac+Piau%C3%AD+vagas+gratuitas&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de vagas gratuitas",
     "verificar": "O portal do PSG do Senac Piauí (psg.pi.senac.br) está com o certificado de segurança expirado e o "
                  "leitor automático não o abre. Abra a notícia e o portal no seu navegador; se o edital estiver "
                  "aberto, peça ao Claude para criar o curso a partir do PDF do edital (pode anexá-lo)."},
    {"nome": "Seduc Piauí (Mais Formação, Mais Renda)",
     "rss": "https://news.google.com/rss/search?q=%22Mais+Forma%C3%A7%C3%A3o%22+Piau%C3%AD+inscri%C3%A7%C3%B5es&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"inscri|vagas|cursos?", "dias": 10,
     "link": "https://news.google.com/search?q=%22Mais+Forma%C3%A7%C3%A3o%22+Piau%C3%AD+inscri%C3%A7%C3%B5es&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de inscrições",
     "verificar": "O site da Seduc PI não abre a partir do GitHub. Abra a notícia e procure a página oficial (pi.gov.br) "
                  "com as datas de inscrição e a gratuidade; peça ao Claude para criar o curso."},
    # Senac Tocantins: o site (www.to.senac.br) só mostra turmas pagas (formas de pagamento na própria lista); em
    # 25/11/2026 não havia página nem lista pública do PSG. As notícias avisam quando abrem vagas gratuitas.
    {"nome": "Senac Tocantins (PSG; sem lista pública)",
     "rss": "https://news.google.com/rss/search?q=%22Senac%22+Tocantins+vagas+gratuitas&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"^(?=.*senac)(?=.*(tocantins|palmas|aragua[íi]na|gurupi|\bTO\b))(?=.*(vagas|inscri|gratuit))", "dias": 10,
     "link": "https://news.google.com/search?q=%22Senac%22+Tocantins+vagas+gratuitas&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de vagas gratuitas",
     "verificar": "O Senac Tocantins não tem lista pública das turmas do PSG. Abra a notícia e procure o edital ou a "
                  "página oficial com as datas de inscrição; peça ao Claude para criar o curso (pode anexar o PDF)."},
    # Institutos federais (cursos FIC, técnicos subsequentes e EJA, gratuitos; entram os que não têm prova): as páginas
    # que listam os editais são lidas e cada edital NOVO de seleção de alunos abre uma pendência, para se criar o curso
    # a partir do edital (prova, sorteio ou ordem de inscrição conferidos no PDF). Tipo «itens»: na primeira leitura só
    # se guardam os editais que já lá estão.
    # Prefeitura de Belo Horizonte, Programa Municipal de Qualificação, Emprego e Renda (PMQER): a página publica um
    # «Informativo» em PDF por mês com os cursos (OSC, vagas, requisitos, período de inscrição). Informativo novo =
    # cursos novos para criar (28/11/2026: Informativo 11, quatro cursos na Obra Pavoniana até 29/01/2027).
    {"nome": "Prefeitura de Belo Horizonte – PMQER (informativos mensais de cursos)",
     "itens": ["https://prefeitura.pbh.gov.br/assistencia-social/programa-municipal-de-qualificacao-profissional"],
     "estado": "estado/pmqer_bh.json",
     "item": r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>',
     "incluir": r"Informativo|Programa[çc][ãa]o de Cursos", "excluir": r"(?!x)x",
     "link": "https://prefeitura.pbh.gov.br/assistencia-social/programa-municipal-de-qualificacao-profissional",
     "verificar": "Saiu um informativo novo do PMQER de Belo Horizonte (cursos gratuitos de qualificação nas OSCs parceiras). "
                  "Ler o PDF e criar os cursos com inscrições abertas (requisitos copiados do informativo; OSC pelos critérios F2)."},
    {"nome": "IFRN (portal de processos seletivos)",
     "itens": ["https://processoseletivo.ifrn.edu.br/"], "estado": "estado/ifrn_editais.json",
     # 27/12/2026 (revisão das vigias): o portal mudou de desenho e o título deixou de ter link (o padrão antigo,
     # <h3><a href='…'>, não lia nada desde pelo menos 24/12: «nenhum edital lido»). O link e o título vêm agora
     # do botão «Ver edital». Conferido: os editais de FIC, EJA e subsequente do portal já estavam todos no estado.
     "item": r'<a href="(/edital/visualizar/\d+/)" class="public-edital-acao" aria-label="Ver edital ([^"]+)"',
     "incluir": r"\bFIC\b|Forma[çc][ãa]o Inicial|Subsequente|\bEJA\b|Proeja|Qualifica",
     "excluir": r"P[óo]s-Gradua|Mestrado|Doutorado|Especializa|Licenciatura|Superior|Gradua[çc][ãa]o|BOLSISTA|ESTAGI|servidores|funcion[áa]rios|privação de liberdade|PROFESSOR|COORDENA|TUTOR|ASSISTENTE|CADASTRO RESERVA|DOCENTE|HETEROIDENTIFICA|RELATOS",
     "link": "https://processoseletivo.ifrn.edu.br/",
     "verificar": "Edital novo de cursos para a comunidade no IFRN. Abra o edital: entra se for gratuito, sem prova "
                  "(sorteio, ordem de inscrição ou análise de documentos) e com inscrições abertas. Peça ao Claude para "
                  "criar o curso."},
    {"nome": "IFRO (cursos FIC dos campi)",
     "itens": ["https://selecao.ifro.edu.br/extensao-ariquemes", "https://selecao.ifro.edu.br/extensao-buritis", "https://selecao.ifro.edu.br/extensao-cacoal", "https://selecao.ifro.edu.br/extensao-colorado", "https://selecao.ifro.edu.br/extensao-guajara-mirim", "https://selecao.ifro.edu.br/extensao-jaru", "https://selecao.ifro.edu.br/extensao-jiparana", "https://selecao.ifro.edu.br/extensao-calama", "https://selecao.ifro.edu.br/extensao-zona-norte", "https://selecao.ifro.edu.br/extensao-saomiguel", "https://selecao.ifro.edu.br/extensao-vilhena", "https://selecao.ifro.edu.br/reitoria"],
     "estado": "estado/ifro_fic.json",
     "item": r'<h2 class="tileHeadline">\s*<a href="([^"]+)">([^<]+)</a>',
     "incluir": r"sele[çc][ãa]o de (alunos|cursistas|estudantes|interessados|candidatas)|\bcursos?\b|\bFIC\b|forma[çc][ãa]o inicial",
     "excluir": r"professor|bolsista|profissiona|mediador|docente|servidor|ONU|coral|audi[çc]",
     "link": "https://selecao.ifro.edu.br/cursos-fic",
     "verificar": "Edital novo de curso FIC (curta duração, gratuito) num campus do IFRO. Abra o edital: entra se não "
                  "tiver prova (sorteio, ordem de inscrição ou análise de documentos) e as inscrições estiverem abertas. "
                  "Peça ao Claude para criar o curso."},
    {"nome": "IFCE (processos seletivos em andamento)",
     "itens": ["https://ifce.edu.br/"], "estado": "estado/ifce_editais.json",
     "item": r'data-tab="estude-no-ifce">\s*<a href="([^"]+)" class="card-ps-header">\s*<p class="hat">[^<]*</p>\s*<h3 class="title">([^<]+)</h3>',
     "incluir": r"\bFIC\b|Forma[çc][ãa]o Inicial|Subsequente|\bEJA\b|Proeja|Mulheres Mil|qualifica|\bcursos?\b",
     "excluir": r"P[óo]s-Gradua|Mestrado|Doutorado|Especializa|Licenciatura|Bacharelado|Superior|Gradua|Transferid|Diplomad|professor|educador|docente|servidor|bolsista|tutor|coordena|estagi|aux[íi]lio|afastamento|incuba|mentor|monitor|substitut",
     "link": "https://ifce.edu.br/processos-seletivos/buscar/",
     "verificar": "Processo seletivo novo de curso para a comunidade no IFCE. Abra a página e o edital: entra se for "
                  "gratuito, sem prova (sorteio, ordem de inscrição ou análise de documentos) e com inscrições abertas. "
                  "Peça ao Claude para criar o curso."},
    # IFPB. 28/12/2026 (revisão das vigias): a página ifpb.edu.br/editais só lista editais de servidores e professores
    # (20 lidos, 0 passavam no filtro) e nunca avisaria de um curso. A vigia passa a olhar as edições dos processos
    # seletivos de estudantes no Portal do Estudante: EJA-EPT/PROEJA (processo 7) e Ensino Profissional Marítimo
    # (processo 12). PSCT (notas), SiSU, PSE, pós-graduação e bolsistas ficam fora. Estado novo: a primeira leitura só
    # guarda as edições que já existem (as de EJA 2027.1 fecharam em novembro de 2026).
    {"nome": "IFPB (processos seletivos de estudantes: EJA-EPT e Ensino Profissional Marítimo)",
     "itens": ["https://estudante.ifpb.edu.br/processoseletivo/processo/7/",
               "https://estudante.ifpb.edu.br/processoseletivo/processo/12/"],
     "estado": "estado/ifpb_selecoes.json",
     "item": r'<a href="(/processoseletivo/processo/(?:7|12)/edicao/\d+/)">([^<]+)</a>',
     "incluir": r"EJA|PROEJA|EPM|Mar[íi]timo", "excluir": r"P[óo]s-Gradua|Especializa|Bolsista",
     "link": "https://estudante.ifpb.edu.br/processoseletivo/",
     "verificar": "Edição nova de processo seletivo de estudantes no IFPB (EJA-EPT ou Ensino Profissional Marítimo). "
                  "Abra a edição e o edital: entra se for gratuito, sem prova nem notas (sorteio, ordem de inscrição "
                  "ou análise de documentos) e com inscrições abertas. Peça ao Claude para criar o curso."},
    # IF Baiano: as aberturas de cursos FIC (muitas do Mulheres Mil, com bolsa) saem como notícias no WordPress do
    # portal, com inscrições de dois ou três dias (ex.: Ruy Barbosa, Operadora de Computador, 17 a 19/11/2026, ordem de
    # inscrição). Lê-se a lista pública de notícias com as palavras abaixo.
    {"nome": "IF Baiano (notícias de cursos FIC e inscrições)",
     "wp": ["https://ifbaiano.edu.br/portal/wp-json/wp/v2/posts?search=FIC&orderby=date&per_page=30&_fields=link,title,modified",
            "https://ifbaiano.edu.br/portal/wp-json/wp/v2/posts?search=inscri%C3%A7%C3%B5es&orderby=date&per_page=30&_fields=link,title,modified"],
     "estado": "estado/ifbaiano_noticias.json", "dias": 10,
     "excluir": r"mestrado|doutorado|p[óo]s-gradua|especializa[çc][ãa]o|cursos? superiores?|gradua[çc][ãa]o|"
                r"interc[âa]mbio|jaif|jogos|esportiv|bananicultura|cient[íi]fic|aprova[çc][ãa]o na primeira chamada",
     "link": "https://ifbaiano.edu.br/portal/",
     "verificar": "Notícia nova do IF Baiano sobre inscrições. Se for curso para a comunidade (FIC, Mulheres Mil, "
                  "subsequente, EJA), abra o edital: entra se for gratuito, sem prova e com inscrições abertas (costumam "
                  "durar dois ou três dias). Peça ao Claude para criar o curso."},
    # OSCs aprovadas pelos critérios de histórico (regra do responsável, 25/11/2026; ver HISTORICO.md). Não publicam as turmas
    # num site: a inscrição é feita no município, pela própria OSC. Se o Google Notícias tiver notícias recentes de cursos
    # ou inscrições com o nome delas, abre-se uma pendência (uma por mês e por OSC). Os cursos só entram com página
    # oficial da turma (datas e gratuidade).
    {"nome": "Fundação Esperança – FÉ (Barreiras, BA)",
     "rss": "https://news.google.com/rss/search?q=%22Funda%C3%A7%C3%A3o+Esperan%C3%A7a%22+Barreiras&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"curso|inscri|qualifica|capacita|vagas|forma[çc][ãa]o", "dias": 14,
     "link": "https://news.google.com/search?q=%22Funda%C3%A7%C3%A3o+Esperan%C3%A7a%22+Barreiras&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de cursos ou inscrições",
     "verificar": "OSC aprovada pelos critérios de histórico (HISTORICO.md). Abra as notícias, procure a página oficial da "
                  "turma (datas de inscrição e gratuidade explícita) e peça ao Claude para criar o curso. Sem página "
                  "oficial, o curso não entra."},
    {"nome": "Associação Central de Cidadania (Serrinha, BA)",
     "rss": "https://news.google.com/rss/search?q=%22Associa%C3%A7%C3%A3o+Central+de+Cidadania%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"curso|inscri|qualifica|capacita|vagas|forma[çc][ãa]o", "dias": 14,
     "link": "https://news.google.com/search?q=%22Associa%C3%A7%C3%A3o+Central+de+Cidadania%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de cursos ou inscrições",
     "verificar": "OSC aprovada pelos critérios de histórico (HISTORICO.md). Abra as notícias, procure a página oficial da "
                  "turma (datas de inscrição e gratuidade explícita) e peça ao Claude para criar o curso. Sem página "
                  "oficial, o curso não entra."},
    {"nome": "Instituto Casa da Cidadania (Vitória da Conquista, BA)",
     "rss": "https://news.google.com/rss/search?q=%22Casa+da+Cidadania%22+%22Vit%C3%B3ria+da+Conquista%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"curso|inscri|qualifica|capacita|vagas|forma[çc][ãa]o", "dias": 14,
     "link": "https://news.google.com/search?q=%22Casa+da+Cidadania%22+%22Vit%C3%B3ria+da+Conquista%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de cursos ou inscrições",
     "verificar": "OSC aprovada pelos critérios de histórico (HISTORICO.md). Abra as notícias, procure a página oficial da "
                  "turma (datas de inscrição e gratuidade explícita) e peça ao Claude para criar o curso. Sem página "
                  "oficial, o curso não entra."},
    {"nome": "MOC – Movimento de Organização Comunitária (Feira de Santana, BA)",
     "rss": "https://news.google.com/rss/search?q=%22Movimento+de+Organiza%C3%A7%C3%A3o+Comunit%C3%A1ria%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"curso|inscri|qualifica|capacita|vagas|forma[çc][ãa]o", "dias": 14,
     "link": "https://news.google.com/search?q=%22Movimento+de+Organiza%C3%A7%C3%A3o+Comunit%C3%A1ria%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de cursos ou inscrições",
     "verificar": "OSC aprovada pelos critérios de histórico (HISTORICO.md). Abra as notícias, procure a página oficial da "
                  "turma (datas de inscrição e gratuidade explícita) e peça ao Claude para criar o curso. Sem página "
                  "oficial, o curso não entra."},
    {"nome": "OELA – Oficina Escola de Lutheria da Amazônia (AM/AP)",
     "rss": "https://news.google.com/rss/search?q=%22Lutheria+da+Amaz%C3%B4nia%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"curso|inscri|qualifica|capacita|vagas|forma[çc][ãa]o", "dias": 14,
     "link": "https://news.google.com/search?q=%22Lutheria+da+Amaz%C3%B4nia%22&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "resumo": "notícias recentes de cursos ou inscrições",
     "verificar": "OSC aprovada pelos critérios de histórico (HISTORICO.md). Abra as notícias, procure a página oficial da "
                  "turma (datas de inscrição e gratuidade explícita) e peça ao Claude para criar o curso. Sem página "
                  "oficial, o curso não entra."},
    # Senac Minas (Programa Senac de Gratuidade): a busca de cursos (mg.senac.br/web/guest/buscar-cursos) lê uma API pública
    # que só responde por unidade; a 2/12/2026 nenhuma das 37 unidades tinha cursos PSG (o Senac+ ficou fora pela E14).
    # Conta os cursos PSG de todas as unidades; quando houver, abre uma pendência para montar o leitor (agenda de 7/01/2027).
    # Senac Amapá (5/12/2026): o site lê a agenda de cursos de https://cms.ap.senac.br/api/v1/courses-sig (JSON, abre a
    # partir do GitHub). Cada turma traz «recursosFinanceiros» com «tipoDeRecursoNome» («Comercial» ou «Gratuito») e
    # «vagasDisponiveis». A 5/12 havia 3 turmas «Gratuito», todas sem vagas e já passadas. Quando aparecer uma turma
    # gratuita com vagas e matrícula liberada, abre-se pendência para montar o leitor próprio.
    {"nome": "Senac Amapá (turmas gratuitas na agenda de cursos)", "senac_ap": True,
     "url": "https://cms.ap.senac.br/api/v1/courses-sig", "link": "https://www.ap.senac.br/cursos",
     "verificar": "Apareceram turmas gratuitas (PSG) com vagas na agenda do Senac AP: peça ao Claude para montar o leitor "
                  "próprio a partir do JSON (cms.ap.senac.br/api/v1/courses-sig), em vez da leitura com Claude."},
    # Escolas do Futuro de Goiás (Secti/CETT-UFG, 5/12/2026): catálogo com 364 cursos, todos «Inscrições Indisponíveis»
    # (os técnicos de 2026/1 abriram em janeiro, até 27/01). Vigia ao contrário: quando aparecer «Inscrições Abertas»
    # num cartão, abre-se pendência para montar o leitor a partir da página aberta.
    {"nome": "Escolas do Futuro de Goiás (catálogo de cursos)", "aberto": "Inscrições Abertas",
     "urls": [f"https://efg.org.br/cursos?per_page=48&pagina={n}" for n in range(1, 10)],
     "link": "https://efg.org.br/cursos",
     "verificar": "As Escolas do Futuro de Goiás abriram inscrições (Goiânia, Aparecida, Anápolis e interior): peça ao "
                  "Claude para montar o leitor a partir do catálogo (cartões com «Inscrições Abertas», página "
                  "/detalhes-turma?codigo=…), enquanto está aberto."},
    # Ifac (seleções em andamento): não abre a partir do GitHub (URLError, 9/12/2026); passou para as fontes do navegador
    # (fontes_navegador.json), lidas na tarefa diária no Chrome.
    # Faetec (RJ), cursos FIC presenciais por sorteio (27/12/2026, plano de cobertura): a página «Educação
    # Profissionalizante» fala do edital em vigor («cursos FIC presencial 2026.2», já encerrado). Quando sair o edital
    # de 2027.1 (em 2026 saiu a 8 de janeiro), a frase muda: é a altura de ler o quadro de vagas (Anexo IV, PDF) e
    # criar um curso por linha e por unidade. A oferta vista em novembro tinha entrevista (ficou fora); o FIC por
    # sorteio público, sem taxa, entra com aviso do sorteio. O Processo Seletivo 2027 dos técnicos tem taxa e prova: fora.
    {"nome": "Faetec (RJ), cursos FIC presenciais por sorteio",
     "url": "https://www.faetec.rj.gov.br/inicial-faetec/educacao-profissionalizante/",
     "fechado": "FIC presencial 2026.2",
     "verificar": "A Faetec trocou o edital dos cursos FIC na página «Educação Profissionalizante»: abrir a página do edital "
                  "novo (em 2026 era /edital-fic-2026-2/), conferir que é por sorteio e sem taxa, e pedir ao Claude o leitor "
                  "do quadro de vagas (Anexo IV), um curso por linha e por unidade. Ver também o edital dos cursos a "
                  "distância (ead.faetec.rj.gov.br), que em 2026 foi por ordem de pré-inscrição e aberto a todo o Brasil."},
    {"nome": "Senac Minas (Programa Senac de Gratuidade)", "senac_mg": True,
     "link": "https://mg.senac.br/web/guest/buscar-cursos#/?tipoDeGratuidade=2",
     "verificar": "Apareceram cursos do Programa Senac de Gratuidade no Senac Minas: abrir a busca com o filtro PSG no Chrome, "
                  "ver as turmas («Veja Turmas Disponíveis») e pedir ao Claude o leitor senac_mg.py (API anotada em fontes_navegador.json)."},
    # Varredura do que nunca tinha sido visto (27/12/2026, pedido do responsável; ver PLANO_COBERTURA.md). Páginas
    # abertas no Chrome nesse dia; nenhuma tinha inscrições abertas. Cada vigia avisa quando a página mudar.
    # SEST SENAT, educação a distância: «Cursos a distância para trabalhadores do transporte, suas famílias e a
    # comunidade.»; o ambiente de cursos estava em manutenção (plataforma nova), só com certificados.
    {"nome": "SEST SENAT (cursos a distância)",
     "url": "https://ead.sestsenat.org.br/",
     "fechado": "O ambiente de cursos está temporariamente em manutenção",
     "verificar": "O EaD do SEST SENAT já não diz que o ambiente de cursos está em manutenção: abrir a página, ver se os "
                  "cursos são gratuitos e abertos à comunidade (frase explícita) e se o cadastro aceita quem não é do "
                  "transporte; se sim, peça ao Claude para montar o leitor."},
    # Instituto PROA, Plataforma PROA (curso on-line gratuito de 100 horas, 17 a 22 anos, escola pública, 12 estados).
    # As inscrições de 2026 estavam encerradas (só lista de interesse para 2027). A página diz que é preciso «ter sido
    # aprovado no processo seletivo da Plataforma PROA»: falta saber se há prova (E3). O PROPROFISSÃO (Grande São Paulo)
    # fica fora: tem banca de seleção e desafio em vídeo (E3).
    {"nome": "Instituto PROA (Plataforma PROA, curso on-line para jovens)",
     "url": "https://conteudo.proa.org.br/plataforma-2027-pre-inscricao",
     "fechado": "AS INSCRIÇÕES DA PLATAFORMA PROA 2026 ESTÃO ENCERRADAS",
     "verificar": "A página de inscrição da Plataforma PROA mudou (provavelmente abriu a turma de 2027): abrir "
                  "proa.org.br/plataformaproa/ e ver o que é o «processo seletivo». Entra se não tiver prova, redação "
                  "nem entrevista (E3); requisitos: 17 a 22 anos, escola pública, morar num dos 12 estados."},
    # Senar Amapá: a página inicial tem a «Agenda de <mês>» (atividade/curso, município, início/fim), vazia a 27/12.
    {"nome": "Senar Amapá (agenda de cursos do mês)",
     "url": "https://www.senar-ap.org.br/",
     "fechado": "agenda de cursos vazia", "fechado_re": r'class="agenda_cursos_content">\s*</div>',
     "verificar": "A agenda do mês do Senar AP tem cursos: peça ao Claude para ler a agenda (curso, município, datas) "
                  "e montar o leitor, pela regra I10 (cursos para quem trabalha no campo)."},
    # Senar Rio: a agenda (senar-rio.com.br/evento-agendado/) tem município, datas, local e sindicato por turma, mas a
    # 27/12/2026 só mostrava turmas de fevereiro de 2026 (a primeira, 02/02/26). Quando essa data sair, foi atualizada.
    {"nome": "Senar Rio (agenda de treinamentos)",
     "url": "https://www.senar-rio.com.br/evento-agendado/",
     "fechado": "02/02/26",
     "verificar": "A agenda do Senar Rio foi atualizada (já não começa em 02/02/26): peça ao Claude para montar o leitor "
                  "das turmas (município, datas, local, sindicato), pela regra I10."},
    # IFNMG, UTFPR e Cefet (MG e RJ): não têm uma lista única de cursos para a comunidade (editais por campus; no
    # IFNMG, páginas por ano). Ficam por notícias: são só pistas (F4); o curso só entra com a página oficial.
    {"nome": "IFNMG (cursos FIC e de extensão para a comunidade)",
     "rss": "https://news.google.com/rss/search?q=%22IFNMG%22+cursos+gratuitos+inscri%C3%A7%C3%B5es&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"^(?!.*(?:gradua|especializa|mestrado|doutorado|vestibular|concurso|professor|sisu)).*(?:ifnmg.*(?:curso|vagas|inscri)|(?:curso|vagas|inscri).*ifnmg)", "dias": 10,
     "link": "https://www.ifnmg.edu.br/editais-ifnmg",
     "resumo": "notícias recentes de cursos ou inscrições",
     "verificar": "Há notícia de curso ou inscrições no IFNMG. Procure o edital oficial (ifnmg.edu.br, editais do campus "
                  "ou do CEAD): entra se for gratuito, sem prova nem notas e com inscrições abertas. Peça ao Claude "
                  "para criar o curso."},
    {"nome": "UTFPR (cursos gratuitos para a comunidade)",
     "rss": "https://news.google.com/rss/search?q=%22UTFPR%22+curso+gratuito+inscri%C3%A7%C3%B5es&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"^(?!.*(?:gradua|especializa|mestrado|doutorado|vestibular|concurso|professor|sisu)).*(?:utfpr.*(?:curso|vagas|oficina).*(?:gratuit|comunidade)|(?:curso|vagas|oficina).*gratuit.*utfpr)", "dias": 10,
     "link": "https://www.utfpr.edu.br/extensao/editais",
     "resumo": "notícias recentes de cursos gratuitos",
     "verificar": "Há notícia de curso gratuito na UTFPR. Procure a página oficial (utfpr.edu.br): entra se for "
                  "gratuito, aberto à comunidade, sem prova e com inscrições abertas. Graduação e pós ficam fora (E11)."},
    {"nome": "Cefet (MG e RJ, cursos gratuitos para a comunidade)",
     "rss": "https://news.google.com/rss/search?q=%22Cefet%22+curso+gratuito+inscri%C3%A7%C3%B5es&hl=pt-BR&gl=BR&ceid=BR:pt-419",
     "titulo": r"^(?!.*(?:gradua|especializa|mestrado|doutorado|vestibular|concurso|professor|sisu)).*(?:cefet.*(?:curso|vagas|oficina).*(?:gratuit|comunidade)|(?:curso|vagas|oficina).*gratuit.*cefet)", "dias": 10,
     "link": "https://www.cefetmg.br/",
     "resumo": "notícias recentes de cursos gratuitos",
     "verificar": "Há notícia de curso gratuito no Cefet-MG ou no Cefet/RJ. Procure a página oficial: entra se for "
                  "gratuito, aberto à comunidade, sem prova e com inscrições abertas. Técnicos por prova, graduação e "
                  "pós ficam fora (E3, E11)."},
]

# EJA (Educação de Jovens e Adultos) na varredura dos estados (pedido do responsável, 25/11/2026). A matrícula na
# rede pública abre em períodos (em geral de novembro a fevereiro, e alguns estados no meio do ano); estas vigias
# avisam quando sai notícia de matrícula aberta, para se criar o curso em «Terminar a escola» a partir da página
# oficial da secretaria de educação.
# 28/11/2026: o título tem de nomear o estado, a capital ou a sigla (uma notícia de Bertioga, SP, apareceu como
# «EJA – Sergipe»); passam a ser vigiados todos os estados das regiões abertas.
ESTADOS_EJA = {"Acre": "Rio Branco|AC", "Alagoas": "Macei[óo]|AL", "Amapá": "Macap[áa]|AP", "Amazonas": "Manaus|AM",
               "Bahia": "Salvador|BA", "Ceará": "Fortaleza|CE", "Maranhão": "S[ãa]o Lu[íi]s|MA", "Pará": "Bel[ée]m|PA",
               "Paraíba": "Jo[ãa]o Pessoa|PB", "Pernambuco": "Recife|PE", "Piauí": "Teresina|PI",
               "Rio Grande do Norte": "Natal|RN", "Rondônia": "Porto Velho|RO", "Roraima": "Boa Vista|RR",
               "Sergipe": "Aracaju|SE", "Tocantins": "Palmas|TO", "Goiás": "Goi[âa]nia|GO", "Mato Grosso": "Cuiab[áa]|MT",
               "Mato Grosso do Sul": "Campo Grande|MS", "Distrito Federal": "Bras[íi]lia|DF",
               "São Paulo": "SP", "Rio de Janeiro": "RJ", "Minas Gerais": "Belo Horizonte|MG",
               "Espírito Santo": "Vit[óo]ria|ES", "Paraná": "Curitiba|PR",
               "Santa Catarina": "Florian[óo]polis|SC", "Rio Grande do Sul": "Porto Alegre|RS"}
for _uf, _locais in ESTADOS_EJA.items():
    _q = urllib.parse.quote_plus(f'EJA matrícula "{_uf}"')
    VIGIAS.append({
        "nome": f"EJA – {_uf}",
        "rss": f"https://news.google.com/rss/search?q={_q}&hl=pt-BR&gl=BR&ceid=BR:pt-419",
        "titulo": r"^(?!.*(fraude|suspeit|investig|\blei\b|den[úu]ncia))(?=.*(\bEJA\b|jovens e adultos))"
                   r"(?=.*(matr[íi]cul|vagas|inscri))"
                   rf"(?=.*(?:{_uf}|{'|'.join(rf'(?-i:\b{x}\b)' if x.isupper() else x for x in _locais.split('|'))}))", "dias": 14,
        "link": f"https://news.google.com/search?q={_q}&hl=pt-BR&gl=BR&ceid=BR:pt-419",
        "resumo": "notícias recentes de matrícula na EJA",
        "verificar": "Matrícula na EJA da rede pública (estado ou prefeitura). Abra a notícia e procure a página "
                     "oficial da secretaria de educação com o período de matrícula, onde e como se matricular e os "
                     "documentos. Peça ao Claude para criar o curso em «Terminar a escola». Sem página oficial com o "
                     "período, não entra. Para quem não acha escola: CadEJA do MEC (cadeja.mec.gov.br)."})


_ULTIMO_GN = 0.0
_GN_BLOQUEADO = False


ESTADO_NOTICIAS = "estado/vigiar_noticias.json"  # notícias já levadas às pendências (15/12/2026)
_PRIMEIRA_RODADA_NOTICIAS = None  # sem o ficheiro, a primeira rodada só marca como vistas (as de hoje já estão nas pendências)


def vigiar_rss(base, v):
    """Notícias recentes (Google Notícias) que o leitor próprio ainda não apanhou."""
    import datetime
    import email.utils
    import re
    from comum import ler_json
    # 27/11/2026: com dezenas de vigias seguidos, o Google Notícias respondeu 429 (demasiados pedidos) a 36 deles.
    # Agora há uma pausa entre pedidos e, num 429, espera-se e tenta-se de novo (até 3 vezes, 30 s, 60 s, 120 s).
    import time
    import urllib.error
    global _ULTIMO_GN, _GN_BLOQUEADO
    if _GN_BLOQUEADO:
        print(f"{v['nome']}: Google Notícias bloqueado nesta rodada (429 repetido); fica para amanhã.")
        return
    xml = None
    for n, espera in enumerate((30, 60, 120, None)):
        falta = 4 - (time.monotonic() - _ULTIMO_GN)
        if falta > 0:
            time.sleep(falta)
        _ULTIMO_GN = time.monotonic()
        try:
            xml = baixar(v["rss"], timeout=40).decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and espera:
                print(f"{v['nome']}: Google Notícias pediu para abrandar (429); nova tentativa em {espera}s")
                time.sleep(espera)
                continue
            if e.code == 429:
                _GN_BLOQUEADO = True
            print(f"{v['nome']}: o Google Notícias não abriu (HTTPError {e.code}); fica para amanhã.")
            return
        except Exception as e:  # noqa: BLE001
            print(f"{v['nome']}: o Google Notícias não abriu ({type(e).__name__}); fica para amanhã.")
            return
    if xml is None:
        return
    import os
    dias = int(os.environ.get("DIAS_ENSAIO") or v["dias"])  # só para ensaios
    hoje = datetime.date.today()
    vista = (ler_json(v["estado_leitor"], {}) or {}).get("vista_em", "") if v.get("estado_leitor") else ""
    recentes = []
    for titulo, data in re.findall(r"<item><title>(.*?)</title>.*?<pubDate>(.*?)</pubDate>", xml, flags=re.S):
        try:
            d = email.utils.parsedate_to_datetime(data).date()
        except (TypeError, ValueError):
            continue
        if (hoje - d).days <= dias and re.search(v["titulo"], titulo, flags=re.I) and (not vista or vista < d.isoformat()):
            recentes.append(f"{d.isoformat()}: {titulo}")
    if not recentes:
        print(f"{v['nome']}: sem notícias novas de abertura.")
        return
    resumo = v.get("resumo", "notícias de abertura e nenhum PDF achado pelo leitor")
    print(f"{v['nome']}: {len(recentes)} {resumo}.")
    for r in recentes[:5]:
        print("   ", r[:200])
    if base is None:  # ensaio (SECO=1)
        return
    # 15/12/2026: a mesma notícia «recente» abria uma pendência nova todos os dias em que continuava na janela de
    # dias (e no mês seguinte, com o link «#AAAA-MM» novo), mesmo depois de tratada e fechada. Agora guarda-se a
    # lista das notícias já levadas às pendências e só uma notícia nova abre (ou reabre) a pendência.
    from comum import gravar_json
    vistas_todas = ler_json(ESTADO_NOTICIAS, {}) or {}
    vistas = set(vistas_todas.get(v["nome"], []))
    global _PRIMEIRA_RODADA_NOTICIAS
    if _PRIMEIRA_RODADA_NOTICIAS is None:
        import os as _os
        from comum import caminho
        _PRIMEIRA_RODADA_NOTICIAS = not _os.path.exists(caminho(ESTADO_NOTICIAS))
    novas = [r for r in recentes if r not in vistas]
    if _PRIMEIRA_RODADA_NOTICIAS:
        vistas_todas[v["nome"]] = sorted(vistas | set(recentes))[-60:]
        gravar_json(ESTADO_NOTICIAS, vistas_todas)
        print(f"{v['nome']}: primeira rodada com a lista de notícias vistas; as {len(recentes)} ficam marcadas.")
        return
    if not novas:
        print(f"{v['nome']}: as {len(recentes)} notícias recentes já foram levadas às pendências antes; nada novo.")
        return
    registar_pendencia(base, f"{v['nome']}: {resumo} ({novas[0][:200]}).",
                       v["verificar"], v["link"] + "#" + hoje.strftime("%Y-%m"), origem="vigiar.py")
    vistas_todas[v["nome"]] = sorted(vistas | set(recentes))[-60:]
    gravar_json(ESTADO_NOTICIAS, vistas_todas)


def vigiar_senac_mg(base, v):
    """Conta os cursos PSG abertos em todas as unidades do Senac Minas (API pública da busca de cursos)."""
    api = "https://mg.senac.br/o/curso-aggregator-headless/v1.0/"
    try:
        cidades = json.loads(baixar(api + "cidades-unidades?pageSize=2000", timeout=40).decode("utf-8", "replace"))["items"]
    except Exception as e:  # noqa: BLE001
        print(f"{v['nome']}: a lista de unidades não abriu ({type(e).__name__}); fica para amanhã.")
        return
    unidades = {}
    for c in cidades:
        for u in c.get("unidades") or []:
            if u.get("flgAtiva"):
                unidades[u["chvUnidadeNegocio"]] = u.get("nomUnidadeNegocio", "")
    total, com = 0, []
    for uid, nome in unidades.items():
        try:
            r = json.loads(baixar(f"{api}listar-cursos-inscricoes-abertas-v2?unidade={uid}&tipoDeGratuidade=2&pageSize=50&page=1",
                                  timeout=40).decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            continue
        n = int(r.get("totalCount") or 0)
        if n:
            total += n
            com.append(f"{nome} ({n})")
    if not total:
        print(f"{v['nome']}: continua sem cursos PSG ({len(unidades)} unidades).")
        return
    print(f"{v['nome']}: {total} cursos PSG em {len(com)} unidades: {', '.join(com[:10])}.")
    if base is not None:
        registar_pendencia(base, f"{v['nome']}: apareceram {total} cursos PSG ({', '.join(com[:6])}).", v["verificar"],
                           v["link"], origem="vigiar.py")


def vigiar_wp(base, v):
    """Páginas novas de um site WordPress (lista pública), comparadas com as da leitura anterior."""
    import datetime
    import html as _html
    from comum import gravar_json, ler_json
    paginas = {}
    for url in v["wp"]:
        try:
            for p in json.loads(baixar(url, timeout=40).decode("utf-8", "replace")):
                paginas[p["link"]] = (_html.unescape(p.get("title", {}).get("rendered", "")), p.get("modified", "")[:10])
        except Exception as e:  # noqa: BLE001
            print(f"{v['nome']}: a lista de páginas não abriu ({type(e).__name__}); fica para amanhã.")
            return
    estado = ler_json(v["estado"], None)
    if estado is None:  # primeira leitura: só guarda o que já existe
        gravar_json(v["estado"], {"links": sorted(paginas)})
        print(f"{v['nome']}: primeira leitura, {len(paginas)} páginas guardadas.")
        return
    limite = (datetime.date.today() - datetime.timedelta(days=v["dias"])).isoformat()
    novas = [(l, t, m) for l, (t, m) in paginas.items() if l not in set(estado.get("links", [])) and m >= limite]
    gravar_json(v["estado"], {"links": sorted(set(estado.get("links", [])) | set(paginas))})
    if not novas:
        print(f"{v['nome']}: sem páginas novas.")
        return
    # 15/12/2026: títulos que só falam de graduação, pós-graduação, intercâmbio, desporto ou ciência (E11 e fora do
    # assunto) não abrem pendência; ficam só no registo da rodada
    fora = re.compile(v["excluir"], re.I) if v.get("excluir") else None
    for link, titulo, mod in novas:
        if fora and fora.search(titulo or ""):
            print(f"{v['nome']}: página nova fora do assunto (não abre pendência): {titulo}")
            continue
        print(f"{v['nome']}: página nova: {titulo} ({mod}) {link}")
        if base is not None:
            registar_pendencia(base, f"{v['nome']}: página nova «{titulo or link}» (alterada em {mod}).",
                               v["verificar"], link, origem="vigiar.py")


def vigiar_itens(base, v):
    """Editais novos numa ou mais páginas de listas (comparados com os da leitura anterior)."""
    import html as _html
    import re
    import urllib.parse
    from comum import gravar_json, ler_json
    achados, brutos, falhas = {}, 0, 0
    for url in v["itens"]:
        try:
            pagina = baixar(url, timeout=40).decode("utf-8", "replace")
            falhas = 0
        except Exception as e:  # noqa: BLE001
            print(f"{v['nome']}: {url} não abriu ({type(e).__name__}).")
            # 14/12/2026: com o site do IFRO fora do ar, cada página esperava 40 s e o passo esgotou os 5 minutos
            # (a rotina diária ficou «falhada» e o site do dia não foi publicado). Duas falhas seguidas: fica para amanhã.
            falhas += 1
            if falhas >= 2:
                print(f"{v['nome']}: o site não está a responder; as outras páginas ficam para amanhã.")
                return
            continue
        for m in re.finditer(v["item"], pagina, flags=re.S | re.I):
            brutos += 1
            partes = m.groups()
            titulo = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " — ", partes[-1]))).strip(" —")
            titulo = re.sub(r"(\s—\s)+", " — ", titulo)
            link = urllib.parse.urljoin(url, partes[0]) if len(partes) > 1 else url
            if re.search(v["incluir"], titulo, flags=re.I) and not re.search(v["excluir"], titulo, flags=re.I):
                achados[titulo] = link
    if not brutos:
        print(f"{v['nome']}: nenhum edital lido (a página mudou?).")
        return
    estado = ler_json(v["estado"], None)
    if estado is None:
        gravar_json(v["estado"], {"titulos": sorted(achados)})
        print(f"{v['nome']}: primeira leitura, {len(achados)} editais guardados.")
        return
    novos = [(t, l) for t, l in achados.items() if t not in set(estado.get("titulos", []))]
    gravar_json(v["estado"], {"titulos": sorted(set(estado.get("titulos", [])) | set(achados))})
    if not novos:
        print(f"{v['nome']}: sem editais novos ({len(achados)} na lista).")
        return
    for titulo, link in novos:
        print(f"{v['nome']}: edital novo: {titulo} {link}")
        if base is not None:
            registar_pendencia(base, f"{v['nome']}: edital novo «{titulo[:200]}».", v["verificar"], link,
                               origem="vigiar.py")


def vigiar_senac_ap(base, v):
    """Turmas «Gratuito» com vagas e matrícula liberada na agenda do Senac AP (JSON do CMS)."""
    try:
        dados = json.loads(baixar(v["url"], timeout=60).decode("utf-8", "replace")).get("data") or []
    except Exception as e:  # noqa: BLE001
        print(f"{v['nome']}: a agenda não abriu ({type(e).__name__}); fica para amanhã.")
        return
    achadas = []
    for c in dados:
        for t in c.get("classes") or []:
            for rf in t.get("recursosFinanceiros") or []:
                if (rf.get("tipoDeRecursoNome") or "").lower() != "comercial" and (rf.get("vagasDisponiveis") or 0) > 0 \
                        and "liberado" in (t.get("estadoDescricao") or "").lower():
                    achadas.append(f"{c.get('title', '')} ({t.get('localidade', '')})")
    if not achadas:
        print(f"{v['nome']}: {len(dados)} cursos na agenda, nenhuma turma gratuita com vagas.")
        return
    print(f"{v['nome']}: {len(achadas)} turmas gratuitas com vagas: {'; '.join(achadas[:5])}.")
    if base is not None:
        registar_pendencia(base, f"{v['nome']}: {len(achadas)} turmas gratuitas com vagas ({'; '.join(achadas[:3])}).",
                           v["verificar"], v["link"] + "#psg", origem="vigiar.py")


def vigiar_aberto(base, v):
    """Conta, em várias páginas, quantas vezes aparece a frase de «aberto» (ex.: «Inscrições Abertas» nos cartões)."""
    n, lidas = 0, 0
    for url in v["urls"]:
        try:
            html = baixar(url, timeout=40).decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"{v['nome']}: {url} não abriu ({type(e).__name__}).")
            continue
        lidas += 1
        n += html.lower().count(v["aberto"].lower())
        if "data-course-url" not in html:  # passou da última página
            break
    if not lidas:
        print(f"{v['nome']}: nenhuma página abriu; fica para amanhã.")
        return
    if not n:
        print(f"{v['nome']}: continua sem «{v['aberto']}» ({lidas} páginas lidas).")
        return
    print(f"{v['nome']}: «{v['aberto']}» aparece {n} vezes.")
    if base is not None:
        registar_pendencia(base, f"{v['nome']}: «{v['aberto']}» aparece {n} vezes no catálogo.", v["verificar"],
                           v["link"] + "#aberto", origem="vigiar.py")


def main():
    import os
    if os.environ.get("SECO"):  # ensaio: só as vigias por notícias, sem planilha
        for v in VIGIAS:
            if v.get("rss"):
                vigiar_rss(None, v)
        return 0
    base = Base()
    carregar_config(base)
    for v in VIGIAS:
        if v.get("rss"):
            vigiar_rss(base, v)
            continue
        if v.get("wp"):
            vigiar_wp(base, v)
            continue
        if v.get("itens"):
            vigiar_itens(base, v)
            continue
        if v.get("senac_mg"):
            vigiar_senac_mg(base, v)
            continue
        if v.get("aberto"):
            vigiar_aberto(base, v)
            continue
        if v.get("senac_ap"):
            vigiar_senac_ap(base, v)
            continue
        try:
            html = baixar(v["url"], timeout=40).decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"{v['nome']}: a página não abriu ({type(e).__name__}); fica para amanhã.")
            continue
        if v.get("contar_json"):
            try:
                dado = json.loads(html)
                for k in v.get("caminho", []):
                    dado = dado[k]
                if v.get("filtro_json") and isinstance(dado, list):
                    # só os campos do tipo de formação e do tipo de vaga (nada de preços nem dados de pagamento)
                    dado = [t for t in dado if isinstance(t, dict) and re.search(
                        v["filtro_json"], " ".join([str(t.get("DESC_TPFORMACAO") or "")]
                                                   + [str(r.get("nome") or "") for r in (t.get("RECURSOS") or [])
                                                      if isinstance(r, dict)]), re.I)]
                n = dado if isinstance(dado, int) else len(dado)
            except (ValueError, KeyError, TypeError):
                print(f"{v['nome']}: a resposta não é a lista esperada; fica para amanhã.")
                continue
            if not n:
                print(f"{v['nome']}: continua sem turmas.")
                continue
            print(f"{v['nome']}: {n} turmas.")
            registar_pendencia(base, f"{v['nome']}: apareceram {n} turmas.", v["verificar"], v["link"] + "#psg",
                               origem="vigiar.py")
            continue
        if (re.search(v["fechado_re"], html, flags=re.S | re.I) if v.get("fechado_re")
                else v["fechado"].lower() in html.lower()):
            print(f"{v['nome']}: continua sem inscrições abertas.")
            continue
        print(f"{v['nome']}: a frase de «fechado» sumiu da página.")
        registar_pendencia(base, f"{v['nome']}: a página oficial mudou e já não diz «{v['fechado']}» "
                                 "(provavelmente abriu inscrições).",
                           v["verificar"], v["url"] + "#mudou", origem="vigiar.py")
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
