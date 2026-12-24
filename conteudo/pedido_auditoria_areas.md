# Pedido de auditoria: áreas profissionais dos cursos (regra M37)

Olá. Este pedido é do site Estudar de Graça (estudardegraca.com.br), que reúne cursos gratuitos para pessoas em situação de vulnerabilidade no Brasil. Preciso de uma revisão independente da classificação dos cursos por área profissional, feita automaticamente em 24/12/2026.

## O que foi feito

Cada curso recebeu, de listas fechadas:

- **Assunto**: o nome popular da área no site (lista abaixo). Cada assunto pertence a um só eixo.
- **Eixo**: um dos 12 eixos tecnológicos do Catálogo Nacional de Cursos Técnicos do MEC (sem o eixo Militar). Sai do assunto.
- **Área tecnológica**: uma das áreas tecnológicas do catálogo (atualização de 2024) dentro do eixo, ou vazio.
- **Degrau**: calculado por código, não pela IA: «Curso técnico» (nome ou descrição de curso técnico), «Qualificação profissional» (160 horas ou mais, o mínimo do Guia de Cursos FIC do MEC), «Para começar ou aperfeiçoar» (menos de 160 horas), «Duração não informada».
- **Como saiu**: «página» (a descrição diz o eixo), «Claude» (classificado pela IA) ou «dúvida» (a IA marcou que o curso cabe em dois assuntos de eixos diferentes, ou a resposta veio fora da lista).

Cursos que não preparam para uma ocupação (matérias da escola, cultura geral, pré-vestibular, direitos e cidadania, idiomas e Libras para a vida, EJA, finanças pessoais, desenvolvimento pessoal) ficam com o assunto «Não é formação profissional» e sem eixo: no site eles ficam nos temas de sempre.

Números: 5.116 cursos classificados pelo Claude Haiku; 829 ficaram como «dúvida». Esses passaram depois por uma segunda leitura com um modelo mais forte (Claude Sonnet): 273 foram resolvidos e 507 continuam em dúvida.

Arquivos:

- **amostra_areas.csv** (tarefa 1): 465 cursos da primeira classificação, até 10 de cada assunto escolhidos ao acaso e mais 150 dos marcados como «dúvida» (antes da segunda leitura).
- **duvidas_parte1.csv**, **duvidas_parte2.csv** e **duvidas_parte3.csv** (tarefa 2): os 507 cursos que continuam em dúvida, com a escolha do Haiku e a do Sonnet lado a lado, 169 em cada arquivo.

## Listas usadas

### Assuntos (assunto: eixo; o que entra)

- **Beleza e estética**: Ambiente e Saúde; cabeleireiro, barbeiro, manicure, maquiagem, depilação, estética, massagem, podologia
- **Saúde e cuidado de pessoas**: Ambiente e Saúde; cuidador de idosos ou de crianças, primeiros socorros, agente de saúde, farmácia, enfermagem, saúde mental, práticas integrativas (auriculoterapia, reiki)
- **Meio ambiente**: Ambiente e Saúde; reciclagem, gestão de resíduos, educação ambiental, saneamento
- **Eletricidade e energia**: Controle e Processos Industriais; eletricista, instalações elétricas, energia solar, NR-10
- **Mecânica e manutenção**: Controle e Processos Industriais; mecânica de carros e motos, refrigeração e ar-condicionado, solda, usinagem, manutenção de máquinas
- **Eletrônica e automação**: Controle e Processos Industriais; eletrônica, automação, robótica, CLP, mecatrônica
- **Educação e trabalho social**: Desenvolvimento Educacional e Social; monitor, auxiliar de sala, mediação, trabalho social, Libras para o trabalho de intérprete
- **Administração e escritório**: Gestão e Negócios; assistente administrativo, recepção, secretariado, gestão, liderança, qualidade
- **Vendas, atendimento e comércio**: Gestão e Negócios; vendas, atendimento ao cliente, operador de caixa, comércio, marketing de vendas
- **Empreendedorismo e pequenos negócios**: Gestão e Negócios; abrir negócio, MEI, gestão de pequeno negócio, preço, fluxo de caixa do negócio
- **Finanças, contabilidade e crédito**: Gestão e Negócios; contabilidade, departamento pessoal, finanças de empresas, crédito, seguros
- **Logística e estoque**: Gestão e Negócios; logística, almoxarifado, estoque, compras, armazém (área Gerencial)
- **Recursos humanos**: Gestão e Negócios; recrutamento, rotinas de pessoal, gestão de pessoas
- **Informática básica e escritório digital**: Informação e Comunicação; informática básica, Windows, Word, Excel, internet, celular, ferramentas de escritório
- **Programação, dados e sistemas**: Informação e Comunicação; programação, desenvolvimento de sistemas e sites, dados, inteligência artificial, jogos
- **Redes, suporte e manutenção de computadores**: Informação e Comunicação; redes, suporte técnico, montagem e manutenção de computadores, segurança da informação
- **Construção civil e reformas**: Infraestrutura; pedreiro, pintor, encanador, azulejista, carpinteiro de obra, desenho de obras, topografia
- **Transporte e condução**: Infraestrutura; motorista, operador de máquinas pesadas, empilhadeira, transporte de cargas e de pessoas
- **Panificação, confeitaria e alimentos**: Produção Alimentícia; padeiro, confeiteiro, salgados, doces, processamento e conservação de alimentos
- **Artesanato**: Produção Cultural e Design; crochê, tricô, bordado, macramê, bijuterias, artesanato em geral
- **Design, fotografia e comunicação**: Produção Cultural e Design; design gráfico, fotografia, vídeo, edição, redes sociais e marketing digital como comunicação, produção de conteúdo
- **Música, artes e cultura**: Produção Cultural e Design; música, teatro, dança, artes visuais, produção cultural
- **Costura e moda**: Produção Industrial; costura, corte e costura, modelagem, conserto de roupas, moda
- **Indústria e produção**: Produção Industrial; operador de produção, química, plásticos, marcenaria e móveis, materiais
- **Agricultura e pecuária**: Recursos Naturais; agricultura, horta, pecuária, apicultura, agroindústria rural, florestas
- **Pesca e aquicultura**: Recursos Naturais; pesca, criação de peixes, aquicultura
- **Mineração**: Recursos Naturais; mineração, operação de mina, extração, garimpo legal, petróleo e gás
- **Segurança do trabalho e vigilância**: Segurança; segurança do trabalho, normas regulamentadoras (NR), brigada de incêndio, vigilante, bombeiro civil
- **Cozinha, gastronomia e bar**: Turismo, Hospitalidade e Lazer; cozinheiro, auxiliar de cozinha, garçom, barista, bartender, churrasco
- **Turismo, hotelaria e eventos**: Turismo, Hospitalidade e Lazer; turismo, guia, hotelaria, camareira, recepção de hotel, eventos, lazer e recreação
- **Não é formação profissional**: sem eixo

### Áreas tecnológicas por eixo (Catálogo Nacional de Cursos Técnicos, atualização de 2024)

- **Ambiente e Saúde**: Gestão e Promoção da Saúde e Bem-Estar, Proteção e Reabilitação de Ecossistemas
- **Controle e Processos Industriais**: Eletrônica e Automação, Manutenção e Operação, Metalmecânica, Sistemas de Energia
- **Desenvolvimento Educacional e Social**: Gestão Educacional, Intervenção Social, Tecnologia, Inovação e Práticas Laboratoriais
- **Gestão e Negócios**: Comercial, Gerencial, Operações Financeiras
- **Informação e Comunicação**: Desenvolvimento de Sistemas, Infraestrutura de Informação e Comunicação
- **Infraestrutura**: Construção de Obras, Mensuração Espacial e Volumétrica, Operações de Transporte
- **Produção Alimentícia**: (o catálogo não lista áreas)
- **Produção Cultural e Design**: Comunicação Midiática, Design, Manifestações Artísticas
- **Produção Industrial**: Manufatura, Materiais, Química, Têxtil e Vestuário
- **Recursos Naturais**: Mineração e Extração, Pesca e Aquicultura, Produção Agrícola e Pecuária, Silvicultura
- **Segurança**: (o catálogo não lista áreas)
- **Turismo, Hospitalidade e Lazer**: Acolhimento e Hospedagem, Apoio técnico a eventos, Atividades Turísticas, Recreação e Sociabilidade, Serviços de Gastronomia

## Tarefa 1: revisar a amostra (amostra_areas.csv)

1. **Revise cada linha da amostra** e aponte só as que estão erradas ou duvidosas: assunto, área tecnológica ou degrau. Para o degrau, confira só se o código errou (por exemplo, um curso técnico que não foi reconhecido, ou uma duração mal lida).
2. **Para cada erro, diga o valor certo** escolhido nas mesmas listas, e o motivo em uma frase. Se souber que o MEC põe aquela ocupação noutro eixo (pelo Catálogo Nacional de Cursos Técnicos ou pelo Guia de Cursos FIC), diga qual documento.
3. **Nas linhas marcadas como «dúvida»**, diga qual assunto você escolheria e se a dúvida faz sentido.
4. **Avalie a lista de assuntos**: falta algum assunto importante? Algum está no eixo errado pelo MEC? Algum é largo ou estreito demais para virar uma página do site («Cursos gratuitos de <assunto> em <cidade>»)?
5. **Avalie a regra dos degraus** (corte em 160 horas e o reconhecimento de curso técnico): é coerente com o Guia de Cursos FIC e com o catálogo? Há um jeito melhor de separar os degraus?
6. **Dê uma estimativa da taxa de erro** na amostra, separada entre as linhas «Claude» e as «dúvida».

Não invente informações sobre os cursos: julgue pelo título, pela instituição, pela descrição e pela duração que estão no arquivo.

## Tarefa 2: decidir os cursos em dúvida (duvidas_parte1, 2 e 3)

Um arquivo por vez, na ordem, para nenhuma linha ficar de fora. Para cada curso do arquivo:

1. Escolha o **assunto** (da lista acima) e a **área tecnológica** (dentro do eixo do assunto, ou vazio). Pode ser a escolha do Haiku, a do Sonnet ou outra da lista.
2. Diga a **certeza**: alta, média ou baixa. Use baixa quando o título e a descrição não deixam saber o que o curso ensina; nesses casos, eu abro a página do curso.

Responda com uma tabela com **todas** as linhas do arquivo, na mesma ordem:

| ID | Assunto | Área tecnológica | Certeza |

No fim de cada arquivo, escreva quantas linhas respondeu, para eu conferir que não faltou nenhuma.

## Formato da resposta da tarefa 1

Primeiro, uma tabela só com as linhas que precisam mudar:

| ID | Campo | Valor atual | Valor proposto | Motivo | Certeza (alta/média/baixa) |

Depois, em texto curto: a avaliação da lista de assuntos (item 4), da regra dos degraus (item 5) e a taxa de erro (item 6).
