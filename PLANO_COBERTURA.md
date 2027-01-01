# Plano de cobertura do Brasil

Criado a 27/12/2026, a pedido do responsável («vamos esgotar o Brasil inteiro primeiro»). Os cursos de fora do Brasil e em língua estrangeira ficam para depois.

## Onde estamos

A matriz estado × tipo de fonte está em `estado/MATRIZ_COBERTURA.md` e é refeita sozinha a cada geração do site. Conta só fichas presenciais com inscrições abertas (as que ainda vão abrir não contam, pela regra dos números do site).

A 27/12/2026: 2.263 fichas presenciais abertas, 1,1 por 100 mil habitantes. A meta de trabalho é 2,2 por 100 mil em cada estado (PR e SC estão perto disso; PA, DF, SE, TO e RR acima); para lá chegar faltam cerca de 2.550 fichas. É uma medida grosseira: serve para ordenar o trabalho, não para prometer números. No fim de dezembro muitas ofertas estão fechadas e reabrem em janeiro e fevereiro.

Das 100 cidades mais populosas, 16 não têm nenhum curso presencial e 26 têm 1 ou 2 (lista em `estado/cobertura.json` e na pendência da cobertura).

## Frentes de trabalho

1. **Matriz sempre à vista** (feita a 27/12/2026). `cobertura.py` refaz a matriz a cada geração do site e guarda uma fotografia por semana, para se ver o que mudou.
2. **Senac, estado a estado.** Para cada estado com poucas fichas: há leitor? Lê turma a turma ou só um cartão geral? O site recusa o GitHub? Está só fechado pela época? Ordem: MG, RJ, BA, PE, GO, MA, CE, RS, SC, e depois os restantes.
3. **SENAI, estado a estado.** Hoje só 9 estados têm fichas do SENAI. Mesma pergunta, mesma ordem. A gratuidade regimental costuma sair em editais: cada edital vira fichas, um curso por linha, como no DF.
4. **Senar.** Só MG, PR, RS, SC e SP têm agenda lida. Ver as administrações regionais dos outros estados, a começar pelos de maior população rural (BA, GO, MT, MS, PA, MA, CE, PE).
5. **Governos estaduais.** Só PA, GO e PI têm programa estadual lido turma a turma. Procurar o programa de qualificação de cada estado (secretarias do trabalho, da educação e de ciência e tecnologia; escolas técnicas estaduais).
6. **Capitais e 100 maiores cidades.** Prefeituras com programa próprio de qualificação, a começar pelas cidades sem nenhum curso.
7. **Institutos federais.** Cursos FIC e de extensão sem disputa pela vaga; hoje quase só SC e PI.

## Como se trabalha cada célula vazia

- Primeiro o diagnóstico, numa linha: «sem leitor», «leitor existe, oferta fechada», «site recusa o GitHub (ler no Chrome)», «não há oferta gratuita comprovável» ou «fora pelas regras».
- Leitor por código sempre que a fonte tem lista estruturada (regra T3); Claude só quando não há outra forma.
- As regras de entrada não mudam: gratuidade com frase explícita, sem disputa pela vaga, link para a página do curso ou da turma.
- Um estado de cada vez, com teste da rotina logo depois e relatório curto ao responsável.

## Ordem proposta

1. Agora (fim de dezembro): matriz automática e diagnóstico das células vazias de MG, RJ, BA e PE, que juntos têm 60 milhões de habitantes e cerca de 300 fichas.
2. Janeiro, quando as ofertas reabrem: leitores novos pela ordem do que falta (coluna final da tabela).
3. Rever esta página ao fim de cada estado.

## Diagnóstico (primeira ronda, 27/12/2026)

Feito por pesquisa na web (notícias de 2026) e pelo que o repositório já registrava. Falta confirmar cada ponto na página oficial antes de escrever um leitor.

| Estado | Fonte | Diagnóstico | Próximo passo |
|---|---|---|---|
| RJ | Faetec (governo do estado) | **Sem leitor e nunca tratada.** Cursos FIC presenciais gratuitos por sorteio público, com dezenas de milhares de vagas por edital (julho de 2026: inscrições de 10 a 19/07), e cursos FIC a distância por ordem de pré-inscrição, abertos a todo o Brasil (janeiro de 2026: 15 mil vagas). Os técnicos têm processo seletivo próprio: ver se há disputa (E3). | Abrir faetec.rj.gov.br, achar o edital FIC de 2027 e a lista de cursos por unidade; leitor por edital, um curso por linha e por unidade. |
| MG | Senac MG, PSG | **Sem leitor.** Notícias de dezembro dizem que há inscrições abertas para cursos gratuitos com início em janeiro de 2027 em Belo Horizonte, Contagem e Betim, feitas presencialmente na unidade, até acabarem as vagas. O Senac+ continua fora (E14: a vaga depende de indicação de empresa ou sindicato); só o PSG conta. | Achar no site do Senac MG a programação de turmas do PSG e ver se separa PSG de Senac+. |
| MG | SENAI MG | **Quase nada cabe nas regras.** Técnicos de 2027 com mensalidade (R$ 99,90 a primeira); Aprendizagem por processo seletivo unificado (E3). Há editais de gratuidade regimental para técnicos semipresenciais («edital aberto»): ver se voltam em 2027. | Vigia da página de editais da FIEMG. |
| MG | Governo (Trilhas de Futuro) | Já estava registrado como fechado a 10/11. A seleção leva em conta a escolaridade e a rede de ensino: conferir se é prioridade (entra, com aviso) ou classificação (E3). | Ler o edital da próxima edição quando sair. |
| PE | Senac PE, PSG | **Leitor por fazer; só há vigia.** Em 2026 houve editais quase todos os meses (setembro: 2.038 vagas; outubro: 928, em sete cidades), com janelas de inscrição de poucos dias. O endereço divulgado é pe.senac.br/psg (consulta de vagas). | Conferir se a vigia apanhou os editais de setembro e outubro; se não, leitor próprio com leitura duas vezes por dia, como no Senac AM. |
| PE | SENAI PE | **Já lido todos os dias** (`senac_ma.py`, editais de pe.senai.br/editais). O zero é da época. | Nada; ver em janeiro. |
| BA | Senac BA, PSG | **Leitor existe** (`senac_ba.py`). Só 3 fichas: época. | Nada; ver em janeiro. |
| BA | SENAI BA | **Fora pelas regras** no principal: as bolsas dos técnicos usam a nota do Enem (E3). Qualificação gratuita por ordem de inscrição aparece de vez em quando. | Manter a vigia. |
| RJ | Senac RJ e Firjan SENAI | **Leitores existem.** | Nada. |

Ainda por diagnosticar nestes quatro estados: Senar (RJ, BA, PE), programas dos governos da Bahia e de Pernambuco, e as capitais e cidades grandes sem cursos.

**O que esta ronda ensinou (corrigido no mesmo dia, depois de conferir o repositório e as páginas oficiais):** quase tudo já tinha sido visto. Dos três «buracos» da primeira leitura, nenhum era fonte nova:

- **Faetec:** já é lida todos os dias pelas notícias (`noticias_oficiais.py`) e uma oferta com entrevista ficou fora em novembro. O edital FIC em vigor é o 2026.2, encerrado; o de 2027.1 ainda não saiu (em 2026 saiu a 8 de janeiro). O Processo Seletivo 2027 dos técnicos tem taxa (R$ 20 ou R$ 58) e prova: fora. Feito a 27/12: vigia própria em `vigiar.py`, que avisa quando a página trocar de edital, para se montar o leitor do quadro de vagas.
- **Senac MG:** já tem vigia pela API da busca de cursos. Conferido no Chrome a 27/12: a busca com o filtro do PSG dá zero cursos em todo o estado, e o site não tem nenhuma página com a programação gratuita de janeiro que a imprensa noticiou (inscrição presencial na unidade). Sem página oficial, não entra (as notícias são só pistas).
- **Senac PE:** já tem vigia (PSGNet). Fica como está até abrir processo.

## O que nunca foi visto de verdade

Procura feita a 27/12/2026 em todo o repositório (rotinas, histórico, regras, leitores, vigias e fontes do navegador). Senac e SENAI já foram vistos nos 27 estados, e as 26 capitais e todas as cidades grandes com poucos cursos também. O que nunca aparece:

- **Senar** de Alagoas, Amapá, Ceará, Distrito Federal, Paraíba, Rio de Janeiro e Rio Grande do Norte.
- **SEST SENAT**, em nenhum estado. A conferir primeiro se cabe nas regras: os cursos gratuitos são, em regra, para trabalhadores do transporte e dependentes (curso ligado a vínculo de trabalho fica fora).
- **Programas e instituições nunca citados:** CIEE (cursos on-line gratuitos), IFNMG, UTFPR, Cefet, Instituto Proa, e os programas de qualificação do Distrito Federal (RenovaDF e semelhantes). (As Fábricas de Cultura de SP já estavam na agenda, a 28/12.)

## Onde está, então, o que falta

1. **Na época.** A maior parte dos zeros deve encher-se em janeiro e fevereiro. A matriz guarda uma fotografia por semana: no fim de janeiro, o que continuar a zero com leitor ou vigia montados passa a problema a investigar.
2. **Na profundidade, não na largura.** Várias fontes grandes estão no site como um cartão geral (Senac RJ: um cartão para 45 cursos em 11 cidades; Fundação Bradesco: um cartão por escola) ou só pelas notícias. A matriz conta fichas, por isso subestima estes casos. Passar de cartão geral a turma a turma é o que mais acrescenta.
3. **Nas vigias que nunca dispararam.** Rever em janeiro as vigias de `vigiar.py` uma a uma: a página ainda é a certa? A frase de «fechado» ainda existe?

## Feito a 27/12/2026 (o que não dependia da época)

- **Medidas de cobertura na matriz** (`estado/MATRIZ_COBERTURA.md`): estados, municípios e população com cursos presenciais abertos, com comparação semanal. Ponto de partida: 27 de 27 estados; 1.044 de 5.570 municípios (18,7%); pelo menos 45,6% da população em município com algum curso e 33,7% em município com três ou mais.
- **SEST SENAT** (pesquisa na web, a confirmar na página oficial): os cursos presenciais são gratuitos para trabalhadores do transporte e dependentes, com cadastro da empresa em dia; isso é vínculo de trabalho e fica fora. A plataforma de cursos a distância (ead.sestsenat.org.br) aparece em notícias ora como gratuita para toda a população, ora como paga para quem não é do transporte: só entra se a página oficial disser hoje que é gratuita para todos.
- **CIEE Saber Virtual** (conferido no Chrome a 27/12/2026): a página oficial (portal.ciee.org.br/quero-me-preparar/saber-virtual/) diz «Nossa plataforma tem mais de 50 cursos gratuitos e 100% online, para você acessar de onde quiser.» e «Cursos gratuitos e com certificados». Cada curso tem página pública em sabervirtual.ciee.org.br/course/N/about, com descrição, duração (ex.: «5h - 10 dias»), conteúdo e público («Estudantes que queiram…»). Entra-se com o cadastro do CIEE (CPF e senha). **Por decidir pelo responsável:** o cadastro do CIEE pede «informações pessoais e escolares» e as páginas dos cursos dizem «Público: Estudantes»; não se viu se quem não estuda consegue se cadastrar (para ver o formulário é preciso aceitar o termo de consentimento, o que o Claude não faz). Se entrar: leitor por código das páginas dos cursos (a lista completa está no catálogo ligado em «Acesse a trilha completa!»), com aviso do cadastro.
- **Senar dos sete estados:** a pesquisa só achou o Senar Ceará, que tem plataforma própria de cursos a distância (desde 2021). Agenda presencial de cada regional: ver nas páginas, em janeiro. Pista nova: «Senar i», centro de inovação em Salvador, com cursos híbridos gratuitos de abrangência nacional.

## Guardado para janeiro (a partir da segunda semana, com as ofertas reabertas)

1. **Comparar a matriz** com a fotografia de 27/12: o que continuar a zero com leitor ou vigia montados passa a problema a investigar.
2. **Faetec:** quando a vigia avisar do edital FIC de 2027.1 (por volta de 8 de janeiro), montar o leitor do quadro de vagas (Anexo IV), um curso por linha e por unidade; ver também o edital dos cursos a distância.
3. **De cartão geral a turma a turma:** Senac RJ (um cartão para dezenas de cursos em 11 cidades) e as outras fontes que estão como cartão geral ou só pelas notícias; fazer primeiro a lista delas.
4. **Rever as vigias de `vigiar.py` uma a uma:** a página ainda é a certa? A frase de «fechado» ainda existe? Dispararam quando deviam?
5. **Senar** de AL, AP, CE, DF, PB, RJ e RN: abrir o site de cada regional e ver se há agenda pública de cursos; e o «Senar i».
6. **Confirmar nas páginas oficiais:** CIEE Saber Virtual e a plataforma a distância do SEST SENAT.
7. **Nunca citados, por ver:** IFNMG, UTFPR, Cefet, Instituto Proa, programas de qualificação do Distrito Federal.
8. **Senac MG:** ver se o site passa a ter página com a programação gratuita do PSG (hoje só a imprensa a publica).
9. **Duração (ronda de 28/12/2026):** leitor do edital em PDF de cada seleção do Senac Roraima e do Senac Pará (mesmo sistema «send»; as horas só estão na tabela do edital; 60 cursos em 28/12). Onde a tabela não for lida com segurança, o curso fica sem duração. Olhar também as seleções pequenas que ficaram por ver: IFTO, IFPA, IFES Aracruz, PBH, IFSC, IFPR, IFMG, SENAI Maranhão e Senar SC; e o IFMS, cujo site bloqueou o navegador (403 de segurança).

Para depois da varredura do Brasil (decisões de 27/12/2026): cursos em português de fora do Brasil (NAU), cursos em português da OPS e da FAO, e cursos só em espanhol (Capacítate para el Empleo), com filtro próprio desligado por padrão.

**CIEE Saber Virtual: incluído a 27/12/2026.** 58 cursos on-line publicados (de 62 no catálogo), com aviso de que o cadastro pede dados escolares. Lido todos os dias por `moodle_abertos.py`. Sai do ponto 6 de janeiro; fica só a plataforma a distância do SEST SENAT por confirmar.

## O que nunca tinha sido visto: conferido a 27/12/2026 (noite)

Pedido do responsável («faz tudo»). Páginas oficiais abertas no Chrome; nenhuma tinha inscrições abertas. Nenhum curso novo entrou; ficaram 7 vigias em `vigiar.py`.

| Fonte | O que a página mostra | O que ficou |
|---|---|---|
| SEST SENAT, a distância | «Cursos a distância para trabalhadores do transporte, suas famílias e a comunidade.»; ambiente de cursos em manutenção (plataforma nova) | Vigia da frase de manutenção |
| Instituto PROA, Plataforma PROA | On-line, 100 horas, «Gratuito do início ao fim», 17 a 22 anos, escola pública, 12 estados; inscrições de 2026 encerradas; exige «ter sido aprovado no processo seletivo» (não diz como é) | Vigia da frase «encerradas»; conferir a E3 quando abrir |
| Instituto PROA, PROPROFISSÃO | Grande São Paulo; banca de seleção e desafio em vídeo | Fora (E3) |
| Senar Amapá | «Agenda de dezembro» na página inicial, vazia | Vigia da agenda |
| Senar Rio | Agenda por turma (município, datas, local, sindicato), parada em fevereiro de 2026 | Vigia da primeira data |
| Senar Alagoas, Ceará, Paraíba, Rio Grande do Norte | Só o catálogo (portfólio) de cursos, sem turmas nem datas; inscrição pelo sindicato rural | Não entram: sem prova de inscrição aberta (E7). Nada a vigiar |
| Senar Distrito Federal | senardf.org.br e fapedf.org.br com erro de certificado | Não abertos (regra: não contornar avisos de certificado) |
| IFNMG | Editais por campus e por ano, sem lista única | Vigia por notícias (pista, F4) |
| UTFPR | Página de extensão sem lista de cursos abertos | Vigia por notícias |
| Cefet (MG e RJ) | Páginas não abertas | Vigia por notícias |
| Programas do DF (QualificaDF, QualificaDF Móvel, RenovaDF) | Sem inscrições abertas; o QualificaDF Móvel volta em 2027 | Já estavam cobertos: a Agência Brasília é lida todos os dias (`noticias_oficiais.py`) |

Para janeiro saem os pontos do Senar, do SEST SENAT, do IFNMG, da UTFPR, do Cefet, do PROA e do DF: passam a depender das vigias.

## Artes: varredura do Brasil (regra I13, decisão do responsável de 01/01/2027)

Oficinas e cursos de arte (música, violão, dança, capoeira, teatro, circo, artes visuais, artesanato), dentro das regras; certificado é preferência. Situação a 01/01/2027: cerca de 250 cursos de arte no site, quase todos das Fábricas de Cultura (São Paulo, capital) e artesanato do Senar; capoeira, dança e violão quase não existem fora da capital paulista.

Primeira e segunda rondas (01/01/2027, pesquisa na web e Chrome; a segunda pelas capitais de todas as regiões). Em janeiro quase tudo está fechado: as matrículas de arte das prefeituras abrem no fim de janeiro e em fevereiro.

| Fonte | Lugar | Resultado |
|---|---|---|
| Oficinas Culturais do Estado de SP (Poiesis) | SP | O programa já não aparece no site da Poiesis (só em Transparência); o endereço antigo não abre. Sucessor: CULTSP PRO (cultsppro.org.br): sem cursos abertos agora (página de cursos vazia); a «Qualificação em Artes» escolhe grupos por comissão (E3). Ver em fevereiro. |
| Casas de Cultura da Prefeitura de São Paulo | São Paulo | Mais de 200 oficinas gratuitas por semestre, inscrição por formulário de cada Casa; a última chamada é de novembro de 2025. Ver a chamada de 2027 (fevereiro). Também o Programa Vocacional (teatro e cinema, 14 anos ou mais, abril) e a Rede Daora. |
| Escola de Artes da UFMS | Campo Grande (MS) | Paga (taxa de matrícula de R$ 300 por turma): fora (E1). |
| Escola Oficina de Artes Valdice Teles (Funcaju) | Aracaju (SE) | Entrevista com pontos e matrícula de R$ 35: fora (E3 e E1). |
| Escola Técnica Estadual Gomes Campos (teatro, dança, canto) | Teresina (PI) | Matrículas até 29/01/2027 segundo notícia; falta a página oficial (a inscrição é divulgada pelo Instagram da escola). Ver na Lista de Oferta da Seduc PI. |
| Sesc Pernambuco (PCG) | PE | 553 vagas gratuitas de cultura para 2027 (violão, teatro, dança, percussão); a pré-inscrição foi em novembro de 2026. Ver o edital seguinte (costuma haver outro em julho). |
| Sesc em Minas (PCG) | MG | Inscrições de outubro de 2026 para 2027 (formação em dança, teatro, música); fechado. |
| Sesc Anápolis, Núcleo Livre de Artes | Anápolis (GO) | Matrículas a partir de 13/01/2027; falta ver se é gratuito ou só para o PCG. |
| CRJ Goiás (Territórios Vivos) | Goiânia (GO) | Capoeira, violão, breaking, dança de salão; matrículas até 04/01/2027, vistas só em jornal. |
| Oficinas de Cultura da Secult | Santa Cruz do Sul (RS) | Página oficial; só capoeira aberta, sem frase de gratuidade nem prazo (E7); as outras (violão, danças, teclado) reabrem em fevereiro de 2027. |
| Escolas municipais de música, teatro e dança | Paracambi (RJ) | Escola de Teatro até 10/01/2027, vista em jornal; falta a página oficial. |
| Conservatório de Música e Artes (Fundação Cultural) | Mata de São João (BA) | Matrículas de 2027 abertas, sem datas; falta a página oficial. |
| Arte nos Bairros (Fundação Cultural Cassiano Ricardo) | São José dos Campos (SP) | Cerca de 2.800 vagas por ano, inscrição pelo aplicativo São José Viva em fevereiro e março. |
| Programa Cultura Livre | Ribeirão Preto (SP) | Violão, capoeira, danças, circo em cinco centros culturais; ver a chamada de 2027. |
| Escola Municipal de Cultura e Arte (EMCeA) | Campinas (SP) | Oficinas de dança, teatro, música, capoeira; chamadas por semestre. |
| Oficinas Culturais da UGC | Jundiaí (SP) | Inscrições a partir de 02/01 segundo jornal; ver a página oficial. |
| Cultura Presente nos Territórios (Secretaria de Cultura do RJ) | RJ, mais de 50 polos | Mais de 260 oficinas (violão, teatro, balé, capoeira); a chamada vista é de setembro de 2026; ver a de 2027. |
| Fundação Cultural do Pará, Núcleo de Oficinas Curro Velho (com o Sesc) | Belém (PA) | Oficinas gratuitas de violão popular, bateria e técnica vocal, a partir de 12 anos, inscrição presencial; chamadas de setembro e novembro de 2026. Ver a de 2027. |
| Vila das Artes (Secultfor) | Fortaleza (CE) | Formação Básica em Dança e Percursos Livres de Teatro costumam abrir de meados de janeiro ao início de fevereiro. Ver a chamada de 2027 e a forma de entrada. |
| SESI-RN, Formando Talentos | Natal (RN) | Oficinas gratuitas de música, dança (dança de salão a partir de 18 anos) e artesanato, inscrição presencial; a chamada vista ia até 30 de abril. Ver a de 2027. |
| Escola Municipal de Música | Cuiabá (MT) | Instrumentos e canto coral gratuitos, inscrição por formulário ou na Secretaria de Cultura; chamadas vistas em março e junho de 2026. |
| UFPR, Oficinas Criativas | Curitiba e Matinhos (PR) | 13 oficinas gratuitas abertas à comunidade; em 2026 as inscrições abriram a 5 de janeiro. Ver se há edição de 2027. |
| Escola de Música Villa-Lobos (Funarj) | Rio de Janeiro (RJ) | 114 vagas em técnicos de música, inscrições até 31/01/2027; ver no edital se há teste (E3). |
| Teatro João Paulo II, CEU Norte e CEU Sul (Prefeitura) | Teresina (PI) | Oficinas de dança e teatro, matrícula presencial em março. |
| CEFART (Fundação Clóvis Salgado) | Belo Horizonte (MG) | Seleção em duas etapas, já fechada para 2027: fora (E3). |
| Emesp Tom Jobim; Conservatório de Tatuí | SP | Processo seletivo com prova prática: fora (E3). |
| Funceb, técnico em Dança | Salvador (BA) | Processo seletivo, fechado: fora (E3). |
| ETE de Criatividade Musical | Recife (PE) | 200 vagas em técnicos de música, inscrições fechadas em novembro; ver a forma de seleção na próxima. |
| Oficinacultura (associação, convênio com Itaipu) | Curitiba (PR) | OSC: só com os 5 critérios (F2). |

Como seguir: voltar a cada fonte na data da agenda; procurar por estado «oficinas culturais 2027 inscrições» e «escola de música/dança municipal matrículas 2027» nas capitais e nas cidades com mais de 200 mil habitantes; audição ou teste que classifica fica fora (E3); curso pago, mesmo barato, fica fora (E1).

