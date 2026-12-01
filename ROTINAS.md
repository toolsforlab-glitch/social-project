# Rotinas e fontes

O que corre, quando, e de onde vêm os cursos de cada estado. As regras estão em [REGRAS.md](REGRAS.md); o detalhe de cada leitor está no LEIAME, na secção da fonte.

Última revisão: 01/12/2026 (rotinas do Caged e do IndexNow; site em estudardegraca.com.br). Legenda: **código** = lido por código, sem Claude · **Claude** = precisa da API da Anthropic (paga à parte; não gasta a quota da conversa) · **resumo** = só o resumo usa Claude; os dados vêm por código.

## 1. Rotinas

| Rotina | Quando (hora de Fortaleza) | O que faz |
|---|---|---|
| **Cursos do dia** (`noticias.yml`; antes «Notícias do dia», sem notícias desde 29/11/2026) | todos os dias, 06:17; reserva às 10:17 | turmas e listas oficiais (código, ver secção 2) → matrícula dos editais novos → notícias oficiais (código) e verificação das novas (Claude) → editais do Senac MA e afins (Claude) → Cetam → catálogos on-line (resumo) → gera, testa (T11) e publica o site |
| **Cursos e resumo da semana** (`semanal.yml`) | segundas, 05:23; reserva às 11:23 | Pesquisa de cursos novos (Claude) → catálogos sob demanda → verificação de todos os cursos (Claude) → unidades → arquivar o que terminou → guias «Antes de começar» → turmas → site → WhatsApp, cartaz e newsletter → publica |
| **Atualizar o site** (`site.yml`) | quando muda o aspeto do site, ou à mão | Turmas do Senac CE e Centec → unidades → gera o site (com `robots.txt`, `llms.txt` e sitemap) → auditoria dos requisitos (só avisa) → testa (T11) → publica → avisa os buscadores das páginas que mudaram (IndexNow, regra T26) |
| **Contratações da região** (`caged.yml`) | todos os dias, 03:41 UTC; só trabalha quando o Novo Caged publica um mês novo | lê os microdados do Novo Caged no FTP do MTE (código) e grava `estado/caged.json` para a página «Informações úteis na sua cidade» (regra M23) |
| **Rodar um passo** (`verificar.yml`) | à mão | Corre um só script (lista no próprio ficheiro) e publica o site |

A ordem entre rotinas é dada por `scripts/vez.py`: uma espera que a outra acabe.

**Tarefas agendadas no Claude** (fora do GitHub; gastam a quota da conta Claude do responsável):
- **Trabalho manual (diário)** (todos os dias, 16:13 em Lisboa, no Chrome do responsável; antes chamava-se «Fontes no navegador»). Pedido do responsável (28/11): tudo o que não é automático fica nesta tarefa, com relatório diário. Faz, por esta ordem:
  1. confirma a VPN do Brasil;
  2. trata os itens de `estado/agenda_manual.json` cuja data chegou (os lembretes com data);
  3. lê as fontes de `fontes_navegador.json` e as pendências de sites que recusaram o GitHub (regra T10);
  4. trata as pendências novas dos vigias e dos leitores (página que mudou, edital novo em PDF, leitor que não achou nada);
  5. às segundas, faz a ronda de fontes novas num grupo de estados, por rotação;
  6. envia o relatório com o que fez e o que precisa do responsável.

  Lembretes novos entram em `agenda_manual.json`, não em lembretes soltos. Se o computador estiver desligado à hora marcada, a tarefa fica suspensa («computador ausente») e é preciso reativá-la.
- Disparo de segurança da rotina diária (todos os dias, 09:41 em Lisboa) e da semanal (segundas, 08:47 UTC). Só disparam se o GitHub ainda não a correu.
- **Quando a quota do Claude acaba**, estas tarefas falham (ex.: 27/11, 09:41) e só voltam na hora seguinte marcada ou quando alguém as dispara; as rotinas do GitHub continuam a correr e a publicar.
- Ronda semanal de fontes novas (tarefa do trabalho manual, às segundas): desde 29/11/2026 procura também «oficina gratuita», «workshop gratuito» e «minicurso gratuito» por capital e estado, e as oficinas do Sebrae e do Senac, centros culturais, bibliotecas, Sesc, CRAS e casas do trabalhador (regra I11: 4 horas ou mais).
- Viagem do responsável ao Brasil (a partir de 2/12/2026): a tarefa diária do trabalho manual não exige o computador; sem o Chrome, faz o que dá (agenda, pendências, ronda de fontes) e diz no relatório o que ficou por ler no navegador (decisão do responsável, 29/11).
- Os lembretes soltos que existiam até 28/11 (EJA de RS, AP, BA, ES, MG e Rio; IFB; SENAI ES e AM; Cetam; UFPI; Seduc PI; IFFar/IFC; IFSP; chave da API) passaram para `estado/agenda_manual.json` e foram desligados.

**Auditorias do ChatGPT** (à mão, ChatGPT da assinatura, regra T5): a rotina «Rodar um passo» prepara o texto (`consultar_gpt.py` → `estado/auditoria_chatgpt.md`; `chatgpt_certificado.py` → `estado/chatgpt_certificado.md`); o responsável cola no ChatGPT e devolve a resposta; `aplicar_chatgpt.py` / `aplicar_certificado.py` provam cada frase. Pedidos escritos à mão (revisão de cursos novos, procura em estados fracos) são conferidos pelo Claude; a resposta fica em `estado/`.

- **Formatos curtos (29/11/2026, regra I11):** o construtor do site deixa de fora oficinas, workshops e minicursos sem 4 horas provadas e abre uma pendência para cada um; `noticias_oficiais.py` e `cursos.py` procuram também esses formatos.

- **Senac Amazonas (29/11/2026):** `senac_am.py` corre todos os dias na rotina «Cursos do dia» (as inscrições do PSG no Amazonas duram poucos dias).

## 2. Fontes por estado

Cursos presenciais visíveis no site a 27/11/2026 entre parênteses (incluem os «por abrir»).

| Estado | Fontes e leitor |
|---|---|
| **Ceará** (23) | Senac CE, turmas do PSG (`turmas.py`, código) · Centec (`centec.py`, código) · Cagece Capacita e Prefeitura de Fortaleza, notícias e Fortaleza Inclusiva (notícias oficiais) · EJA (à mão) · vigia: IFCE |
| **Rio Grande do Norte** (6) | IFRN, FIC, extensão e ProEJA (`ifrn_fic.py`, código) · SENAI RN, vagas gratuitas regimentais (`senai_rn.py`, código: lista «Oportunidades» + edital) · Semtas Natal (notícias oficiais) · vigia: Senac RN |
| **Paraíba** (3) | Caminhos Digitais (`caminhos_digitais.py`, código) · vigias: Senac PB, IFPB |
| **Pernambuco** (3) | GO Recife / Qualifica Recife (`gorecife.py`, código) · Qualifica PE, notícias da SEDEPE (notícias oficiais) · SENAI PE (`senac_ma.py`, Claude) · vigia: Senac PE |
| **Alagoas** (21, 16 por abrir) | OxeTech Lab (`oxetech.py`, código) · Senac AL e SENAI AL (`senac_ma.py`, Claude) · Prefeitura de Maceió (notícias oficiais) |
| **Sergipe** (3) | SENAI SE, Matrícula Web «Turmas Abertas» (só abre com IP do Brasil: tarefa do navegador com VPN, `fontes_navegador.json`) · vigia: Senac SE |
| **Bahia** (8) | Senac BA, PSG (`senac_ba.py`, código) · Treinar para Empregar, Salvador (`salvador_tpe.py`, código) · vigias: SENAI BA, SEC BA (técnicos por sorteio), IF Baiano, 4 OSCs aprovadas · EJA (lembrete 6/01) |
| **Piauí** (1) | Senac PI e SENAI PI (`senac_ma.py`, Claude; o Senac PI tem o certificado do site expirado) · Governo do Piauí (notícias oficiais) · FADEX, Acredita no Primeiro Passo (tarefa do navegador) · vigia: Seduc PI (lembretes 1/02 e 3/05) |
| **Maranhão** (3) | Senac MA e SENAI MA (`senac_ma.py`, Claude) · IEMA, editais FIC (notícias oficiais) |
| **Pará** (103) | Senac PA, PSG (`senac_pa.py`, código) · SENAI PA (`senai_pa.py`, código) |
| **Amazonas** (1, 1 por abrir) | Cetam (`cetam.py`, código; «Por abrir» desde que o edital sai, 27/11) · Senac AM e SENAI AM (`senac_ma.py`, Claude) · notícias da Prefeitura de Manaus (`noticias_oficiais.py`) · vigias: SENAI AM (chamada pública), OELA · IFAM fora (E3) · Senar e-Tec na agenda (abril) |
| **Amapá** (10, 1 por abrir) | Senac AP e SENAI AP (`senac_ma.py`, Claude) · Ifap ProEJA e EJA estadual (à mão; lembrete 5/01) |
| **Acre** (14, 2 por abrir) | Senac AC (`senac_ma.py`, Claude) |
| **Rondônia** (4) | IFRO, FIC (`ifro_fic.py`, código) · Programa Vencer, SEAS (vigia) · SENAI RO, Gratuidade Regimental (`senai_ro.py`, código: página + editais de aprendizagem) · Senac RO (`senac_ma.py`, Claude) · IDEP e Prefeitura de Porto Velho (notícias oficiais) |
| **Roraima** (1) | Escola Barão de Parima (à mão a 27/11) · Senac RR (`senac_rr.py`, código; turmas todas fechadas a 26/11) · Escolegis da ALE-RR e Governo de Roraima (notícias oficiais) |
| **Tocantins** (1) | Senac TO (`senac_to.py`, código) · Prefeitura de Palmas (notícias oficiais) |
| **Goiás** (4, 1 por abrir) | Prefeitura de Goiânia, EJA 2027 «Por abrir» a 04/01 (à mão, auditoria 5) · Seduc-GO, EJA (à mão, 27/11) · IF Goiano Porangatu, 2 técnicos integrados por sorteio (Edital 001/2026, até 03/12; à mão, regra I8, 27/11) · IF Goiano Morrinhos e Urutaí, integrados por histórico escolar: fora (E3) · IFG integrados: prova, fechou a 01/11 · a fazer: Senac GO, SENAI GO, Prefeitura de Goiânia |
| **Distrito Federal** (9) | Sedet-DF, Jornada da Mulher Trabalhadora (à mão, 27/11) · IFB, 7 cursos técnicos EJA-EPT 2027 «Por abrir» (à mão, 27/11; o IFB pede CAPTCHA ao GitHub) · SENAI DF, Gratuidade Regimental, Edital 01/2027 (curso geral à mão, 27/11; o site não responde ao GitHub; na tarefa do navegador) · Senac DF bloqueia o GitHub e o Chrome, com e sem VPN |
| **Mato Grosso** (8) | IFMT, 7 cursos técnicos subsequentes (vagas remanescentes, Edital 234/2026, até 13/12; à mão, auditoria 5) · IFMT, vagas remanescentes dos técnicos integrados por sorteio (Edital 205/2026, até 08/12; à mão, regra I8, 27/11) · notícias do SENAI MT (`noticias_oficiais.py`) · Senac MT (sem lista de vagas: inscrição por WhatsApp ou na unidade) · SER Família Capacita (SENAI MT e Governo de MT, 50 mil vagas para pessoas vulneráveis; o painel do Power BI só tem turmas de julho de 2026) · IFMT: seleções 2027/1 já fechadas (agosto e setembro); selecao.ifmt.edu.br com erro de certificado |
| **Mato Grosso do Sul** (17) | Senac MS (`senac_ms.py`, código: consulta de vagas e editais em PDF) · IFMS, 8 cursos técnicos EJA EPT 2027.1 (à mão, 27/11; o IFMS recusa o GitHub e a VPN, abre no Chrome sem VPN; o 2027.2 abre inscrições em maio) · notícias do SENAI MS (`noticias_oficiais.py`) |
| **São Paulo** (6) | Ceprocamp (Campinas), técnicos 2027/1 por abrir, inscrições de 01 a 15/12 (C-e0d84aaf; a Fumec recusa o GitHub) · EJA da rede municipal de SP (C-b0d81ba7, matrícula o ano todo) · Fundação Paulistana, pré-inscrição contínua (C-6bd83298, 24 cursos) · Caminho da Capacitação do Fundo Social, 34.º ciclo a partir de 07/12 (C-3328009c; ver os ciclos seguintes na página do programa) · Senac SP, cartão geral das bolsas integrais do PSG (à mão, 27/11; o site recusa o GitHub, tarefa do navegador; a 27/11 havia 293 turmas abertas em 38 cidades) · SENAI-SP, cartão geral dos cursos livres gratuitos (388 a 27/11; turmas só no Chrome) · Senar SP, próximas turmas dos 305 cursos (no Chrome uma vez por semana: `scripts/navegador/senar_sp.js` + `senar_navegador.py`, desde 29/11; regra I10) · Qualifica SP: sem turmas abertas a 28/11 (a última fechou a 25/11; prioridade social em caso de excesso) · IFSP (3.235 vagas, sorteio, até 04/12) à espera de decisão do responsável: taxa de inscrição de R$ 30 · a fazer: EJA de SP, cursos a distância do SENAI-SP (certificado gratuito, falta saber se abertos a todo o Brasil) |
| **Rio de Janeiro** (4) | EJA da rede estadual (C-7c164d46; Matrícula Fácil 2027, 1.ª fase até 04/12; a Seeduc recusa o GitHub) · Senac RJ, cartão geral do PSG (C-16e96bdf; 55 turmas, 851 vagas, 11 cidades a 27/11; à mão, o site recusa o GitHub, tarefa do navegador) · Senac RJ + Governo do Estado (PROPAG), técnicos subsequentes (C-65877a6d; 34 turmas a começar a 30/11, prazo 29/11; a concomitante fechou a 30/10) · Firjan SENAI, curso geral do edital de qualificação profissional (11.260 vagas, ordem de inscrição, até 23/04/2027; à mão, 28/11; o site e o PDF abrem no GitHub: a fazer um leitor do edital) · Qualificação Setorial da Firjan fica fora (prioridade a indicados por sindicatos) · FAETEC: a oferta vista tinha entrevista · a fazer: EJA da Prefeitura do Rio (abre em janeiro; lembrete a 11/01/2027), IFRJ, IFF, CEFET/RJ |
| **Minas Gerais, Espírito Santo** (11) | Prefeitura de BH, PMQER (vigia dos informativos mensais; 4 cursos à mão a 28/11) · Programa Autonomia e Renda Petrobras, SENAI Betim · VixCursos de Vitória (`vixcursos.py`, código, desde 28/11) · Senar MG, agenda de cursos programados (`senar_mg.py`, código, desde 29/11; regra I10) · Locais ligados a 27/11 · Trilhas de Futuro fechou a 10/11 · SENAI Betim (Petrobras) sem forma de seleção · EJA de MG: vagas remanescentes de 21/01 a 03/02/2027 · vistos a 28/11 sem nada aberto que se prove: Senac MG (API do PSG com 0 cursos; na tarefa do navegador), Senac ES, CEETs (seleção por notas, fora), Qualificar ES, IF Sudeste MG, IFSULDEMINAS (taxa), IFES · SENAI ES e MG sem gratuidade aberta (lembrete do comunicado FIC 2027/1 do SENAI ES a 18/12) · +IFMG e MOOC do CPS lidos todos os dias por `moodle_abertos.py` (desde 28/11) · a fazer: EJA do ES e de MG em janeiro (lembrete a 12/01/2027) |
| **Paraná, Santa Catarina, Rio Grande do Sul** (51) | Locais ligados a 28/11 (aba Locais, `cursos.py`, `semanal.py`; 7 pesquisas semanais e sites de confiança por estado) · Senac RS, PSG (`senac_rs.py`, código: «Consulta Vagas») · Senar SC, agenda de treinamentos (`senar_sc.py`, código, desde 29/11; regra I10) · Senar PR, catálogo com as próximas turmas (`senar_pr.py`, código, desde 29/11; regra I10) · Senar RS, agenda (no Chrome uma vez por semana: `scripts/navegador/senar_rs.js` + `senar_navegador.py`, desde 29/11) · Senac SC, turmas «Curso Gratuito» do PSG (`senac_sc.py`, código; integrados entram desde 29/11; cursos com «Comprovante de Conhecimento Específico» entram desde 29/11, com aviso) · Senac PR, técnicos PSG 2027/1 (à mão no Chrome, editais 003 e 004/2026; tarefa do navegador) · SENAI SC, editais de gratuidade (`senai_sc.py`, código; turma aberta só nas inscrições do público em geral) · SENAI PR (nada aberto; técnicos e Qualifica Paraná no vigia) · SENAI RS (nada aberto com datas; tarefa do navegador) · EJA estadual PR (até 11/12) e RS (2.ª chamada 13/12 a 06/01) · técnicos subsequentes estaduais de SC (remanescentes 3 a 8/12) · IFSC Proeja/FIC Caçador (até 16/02/2027) · IFRS: Moodle aberto com spam escondido (pendência; vigia semanal `vigiar_spam.py` de todos os sites dos cursos) · IFC técnicos subsequentes 2027/1 (16 cursos, sorteio a 18/12) · Sesi PR Nova EJA · Sesi RS Prepara+ · a fazer: FIC por câmpus em IFPR, IFSC, IFC, IFRS, IFSul, IF Farroupilha, EJA (SESI SEJA PRO+ em SC) |
| **On-line, todo o Brasil** (674) | Escola Virtual de Governo, Fundação Bradesco, FGV, Escola do Trabalhador 4.0, Aprenda Mais, Sebrae (resumo) · Senar Play, 209 cursos para quem trabalha no campo (`senar_play.py`, código, desde 28/11; regra I10) · Moodle do IFRS, cursos abertos (`ifrs_moodle.py`, desde 29/11; 28 cursos) · catálogos sob demanda (`catalogo.py`) · pesquisa semanal (`cursos.py`, Claude) |

Todos os estados recebem também a pesquisa semanal (Claude) e a verificação (Claude).

**Notícias oficiais** (`noticias_oficiais.py`, lista `FONTES`; 77 fontes desde a catalogação de 29/11/2026, em todos os estados, ver LEIAME «Catalogação de fontes (29/11)» e `estado/catalogo_fontes.json`): leem a página, o feed RSS ou a pesquisa do site oficial; uma notícia nova sobre cursos vira um curso «Novo», que a verificação (Claude) ou uma pessoa confere antes de publicar.

**Vigias** (`vigiar.py`): fontes ainda fechadas ou sem lista legível. Avisam nas Pendências quando a página muda. Os vigias do Google Notícias fazem uma pausa de 4 s entre pedidos; num erro 429 esperam e tentam de novo (30, 60, 120 s) e, se o bloqueio continuar, os restantes ficam para o dia seguinte (27/11: 36 falhas numa só rodada antes da correção).

**Não abrem a partir do GitHub** (lidos pela tarefa do navegador; lista em `fontes_navegador.json`): Prefeituras de Boa Vista, Teresina, Aracaju, São Luís e Recife (notícias); Governos de Sergipe, Tocantins, Maranhão e Pernambuco (notícias); Seduc PI; site da Cagece.

**Retirado**: SENAI Play (`senai_play.py`, 24/11): o certificado é pago (regra E1).
