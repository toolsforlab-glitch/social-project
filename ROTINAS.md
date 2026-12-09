# Rotinas e fontes

O que roda, quando, e de onde vêm os cursos de cada estado. As regras estão em [REGRAS.md](REGRAS.md); o funcionamento geral no [LEIAME.md](LEIAME.md); o detalhe e a data de cada leitor no [HISTORICO.md](HISTORICO.md) (procurar pelo nome do script). A seção 3 (mapa dos scripts) é gerada por `scripts/mapa_rotinas.py`: depois de mexer num workflow ou num leitor, corra-o.

Última revisão: 08/12/2026 (auditoria do site, automática e semanal); antes 04/12/2026 (housekeeping: números por estado, Senac RJ no passo 3b, leitores que já existiam e o quadro ainda dava como «a fazer» ou «à mão»; antes 02/12: leituras no Chrome, Qualifica PG, mapa gerado; 01/12: Caged, IndexNow, domínio). Legenda: **código** = lido por código, sem Claude · **Claude** = precisa da API da Anthropic (paga à parte; não gasta a quota da conversa) · **resumo** = só o resumo usa Claude; os dados vêm por código.

## 1. Rotinas

| Rotina | Quando (hora de Fortaleza) | O que faz |
|---|---|---|
| **Cursos do dia** (`noticias.yml`; antes «Notícias do dia», sem notícias desde 29/11/2026) | todos os dias, 06:17; reserva às 10:17 | turmas e listas oficiais (código, ver seção 2) → matrícula dos editais novos → notícias oficiais (código) e verificação das novas (Claude) → editais do Senac MA e afins (Claude) → Cetam → catálogos on-line (resumo) → gera, testa (T11) e publica o site |
| **Cursos e resumo da semana** (`semanal.yml`) | segundas, 05:23; reserva às 11:23 | Pesquisa de cursos novos (Claude) → catálogos sob demanda → verificação de todos os cursos (Claude) → unidades → arquivar o que terminou → guias «Antes de começar» → turmas → site → WhatsApp, cartaz e newsletter → publica |
| **Atualizar o site** (`site.yml`) | quando muda o aspeto do site, ou à mão | Turmas do Senac CE e Centec → unidades → gera o site (com `robots.txt`, `llms.txt` e sitemap) → auditoria dos requisitos e auditoria do site (`auditar_site.py`; só avisam) → testa (T11) → publica → avisa os buscadores das páginas que mudaram (IndexNow, regra T26) |
| **Contratações da região** (`caged.yml`) | todos os dias, 03:41 UTC; só trabalha quando o Novo Caged publica um mês novo | lê os microdados do Novo Caged no FTP do MTE (código) e grava `estado/caged.json` para a página «Informações úteis na sua cidade» (regra M23) |
| **Publicar a busca por frase** (`busca-frase.yml`) | à mão, depois de mudar `workers/busca-frase/` ou trocar a chave | publica o servidor da busca no Cloudflare (Wrangler 4) com a chave `ANTHROPIC_API_KEY_BUSCA` (REGRAS T32) |
| **Vigiar a busca por frase** (`vigiar-busca.yml`) | todos os dias, 16:43 UTC (perto das 17h de Lisboa) | lê no Cloudflare as últimas 24 horas do servidor `estudar-busca-frase`; acima de 10.000 pedidos, 1.000 perguntas à IA ou 20% de erros, abre um aviso (issue) e a rodada falha, o que manda e-mail ao responsável |
| **Rodar um passo** (`verificar.yml`) | à mão | Roda um só script (lista no próprio arquivo) e publica o site |

A ordem entre rotinas é dada por `scripts/vez.py`: uma espera que a outra acabe.

**Tarefas agendadas no Claude** (fora do GitHub; gastam a quota da conta Claude do responsável):
- **Trabalho manual (diário)** (todos os dias, 16:13 em Lisboa, no Chrome do responsável; antes chamava-se «Fontes no navegador»). Pedido do responsável (28/11): tudo o que não é automático fica nesta tarefa, com relatório diário. Faz, por esta ordem:
  1. confirma a VPN do Brasil;
  2. trata os itens de `estado/agenda_manual.json` cuja data chegou (os lembretes com data);
  3. lê as fontes de `fontes_navegador.json` e as pendências de sites que recusaram o GitHub (regra T10);
  4. trata as pendências novas dos vigias e dos leitores (página que mudou, edital novo em PDF, leitor que não achou nada);
  5. às segundas, faz a ronda de fontes novas num grupo de estados, por rotação;
  6. envia o relatório com o que fez e o que precisa do responsável.

  O passo 3b lê turma a turma, no Chrome, os sites que recusam o GitHub e passa o texto à base pelo `verificar.yml`: Senac SP, SENAI-SP, Senac PR, Guia Curitiba, Uberlândia, desde 4/12 Senac RJ (PROPAG) e, desde 5/12, Senac DF (bolsas do PSG) (lista na seção 3, «Leituras no Chrome»; tem de bater com o passo 3b da tarefa). O texto gravado de cada leitura fica também no Drive, em «Estudar de Graça/Leituras do Chrome».

  Lembretes novos entram em `agenda_manual.json`, não em lembretes soltos. Se o computador estiver desligado à hora marcada, a tarefa fica suspensa («computador ausente») e é preciso reativá-la.
- **Projeto Social – Senar RS e SP no Chrome (semanal)** (segundas, 11:37 em Lisboa): mesmo método do passo 3b, para os dois Senar (`senar_navegador.py`).
- Os 17 lembretes soltos antigos do Projeto Social (EJA de RS, AP, BA, ES, MG e Rio; IFB; SENAI ES e AM; Cetam; UFPI; Seduc PI; IFFar/IFC; IFSP; chave da API) passaram para `estado/agenda_manual.json` a 28/11 e foram apagados a 2/12/2026 (decisão do responsável).
- **Estudar de Graça – backup semanal** (domingos, 22:13 em Lisboa, no computador do responsável; desde 7/12/2026): guarda no Drive, em «Backups\AAAA-MM-DD», o repositório (.bundle), o site (zip), a planilha (.xlsx) e as leituras do Chrome; atualiza «Codigo (copia do GitHub)» e o RETOMAR.md; ficam os 4 pacotes mais recentes.
- **Lembretes desta conversa** (agendados no Claude, voltam a esta conversa; lista de 8/12/2026): «Auditoria semanal do site» às terças, às 16:47 em Lisboa (o próprio lembrete marca o da semana seguinte; o primeiro é a 15/12/2026); «Estudar de Graça: resultado da divulgação nos portais» a 11/12 (regra T28); «Resultado dos e-mails às instituições» a 13/12; «Indexação no Google do site» a 16/12; «Quantos cursos têm ajuda de custo» a 28/12; «Rever buscas sem resultado (sinônimos)» a 05/01/2027; «Rever frequência das pesquisas» a 11/01/2027. Lembretes de cursos e editais com data ficam em `estado/agenda_manual.json` (T21), não aqui.
- Disparo de segurança da rotina diária (todos os dias, 09:41 em Lisboa) e da semanal (segundas, 08:47 UTC). Só disparam se o GitHub ainda não a correu.
- **Quando a quota do Claude acaba**, estas tarefas falham (ex.: 27/11, 09:41) e só voltam na hora seguinte marcada ou quando alguém as dispara; as rotinas do GitHub continuam rodando e publicando.
- Ronda semanal de fontes novas (tarefa do trabalho manual, às segundas): desde 29/11/2026 procura também «oficina gratuita», «workshop gratuito» e «minicurso gratuito» por capital e estado, e as oficinas do Sebrae e do Senac, centros culturais, bibliotecas, Sesc, CRAS e casas do trabalhador (regra I11: 4 horas ou mais; o construtor do site deixa de fora os formatos curtos sem 4 horas provadas e abre uma pendência para cada um).
- Viagem do responsável ao Brasil (a partir de 2/12/2026): a tarefa diária do trabalho manual não exige o computador; sem o Chrome, faz o que dá (agenda, pendências, ronda de fontes) e diz no relatório o que ficou por ler no navegador (decisão do responsável, 29/11).

**Auditorias do ChatGPT** (à mão, ChatGPT da assinatura, regra T5): a rotina «Rodar um passo» prepara o texto (`consultar_gpt.py` → `estado/auditoria_chatgpt.md`; `chatgpt_certificado.py` → `estado/chatgpt_certificado.md`); o responsável cola no ChatGPT e devolve a resposta; `aplicar_chatgpt.py` / `aplicar_certificado.py` provam cada frase. Pedidos escritos à mão (revisão de cursos novos, procura em estados fracos) são conferidos pelo Claude; a resposta fica em `estado/`.

**Auditoria do site** (regras T5 e T31; pedido do responsável, 8/12/2026). Em duas camadas:
- **Automática, a cada publicação** (todas as rotinas que geram o site: Cursos do dia, Semana, Atualizar o site e Rodar um passo): `auditar_site.py` confere o site gerado (cursos encerrados nas listas, páginas de curso aberto sem link ou «encerradas», links quebrados no HTML, na busca e no `llms.txt`, «gratuito» sem prova, contagens, números do dia, JSON-LD, datas do sitemap, palavras de Portugal e títulos repetidos). Grava `estado/auditoria_site.json`; se houver problema grave, abre uma linha em «Pendências para verificar», que a tarefa diária trata. Nunca impede a publicação.
- **Externa, uma vez por semana** (ChatGPT da assinatura, com acesso à pasta do Drive; o responsável pediu semanal, 8/12/2026): um lembrete nesta conversa, às terças, faz o Claude preparar o pacote com `preparar_auditoria.py` (site do dia em zip, pedido preenchido a partir de `conteudo/pedido_auditoria_site.md`, resultado da auditoria automática e o relatório anterior) e gravá-lo em «Estudar de Graça\Auditorias do site\AAAA-MM-DD». O responsável pede ao ChatGPT que siga o «PEDIDO DE AUDITORIA.md» dessa pasta; o ChatGPT deixa lá o «RELATORIO DE AUDITORIA.md» e o «problemas.csv». O Claude confere cada problema no site e no código, corrige a causa (não a página solta) e, se a auditoria automática não pegou o problema, acrescenta a verificação a `auditar_site.py`. Decisões que cabem ao responsável (ex.: curso com taxa e isenção) ficam para ele. O site em zip (uns 16 MB) só fica nas pastas das últimas 4 semanas: o lembrete apaga o `site_AAAA-MM-DD.zip` das mais antigas e mantém o pedido, o relatório e o `problemas.csv` (autorização do responsável, 8/12/2026). O mesmo lembrete testa se o site já aparece na busca na internet do Claude (3 buscas fixas; em 8/12/2026 ainda não aparecia, enquanto o ChatGPT já o indicava) e diz o resultado no aviso. Primeira: 8/12/2026 (pasta «Auditorias do site\2026-12-08»).

## 2. Fontes por estado

Entre parênteses, os cursos presenciais abertos de cada estado a 4/12/2026, como diz o título da página do estado (`cursos-gratuitos-<estado>.html`). As notas de cada linha têm a data em que foram vistas.

| Estado | Fontes e leitor |
|---|---|
| **Ceará** (24) | Senac CE, turmas do PSG (`turmas.py`, código) · Centec (`centec.py`, código) · Cagece Capacita e Prefeitura de Fortaleza, notícias e Fortaleza Inclusiva (notícias oficiais) · EJA (à mão) · vigia: IFCE |
| **Rio Grande do Norte** (2) | IFRN, FIC, extensão e ProEJA (`ifrn_fic.py`, código) · SENAI RN, vagas gratuitas regimentais (`senai_rn.py`, código: lista «Oportunidades» + edital) · Semtas Natal (notícias oficiais) · vigia: Senac RN |
| **Paraíba** (12) | Caminhos Digitais (`caminhos_digitais.py`, código) · Prefeitura de Campina Grande (notícias oficiais, desde 2/12) · Prefeitura de João Pessoa (Chrome, recusa o GitHub; a 4/12 só um curso já fechado) · SENAI PB (visto a 5/12: «Cursos» sem nenhum curso, «Para Você» leva à loja paga; fica só nas notícias da FIEPB) · Senac PB, normas de inscrição do PSG (`senac_ma.py`, Claude, desde 30/11; resultados gerais com as turmas contadas) · vigia: IFPB |
| **Pernambuco** (1) | GO Recife / Qualifica Recife (`gorecife.py`, código; a 2/12 só tinha cursos online) · Prefeitura do Paulista (notícias oficiais, desde 2/12) · Jaboatão dos Guararapes (visto a 5/12: a página inicial não tem seção de notícias, /noticias dá 404 e o «Jaboatão em Ação» é um painel de gestão, com firewall que bloqueia pedidos com parâmetros; fica sem fonte de notícias; Chrome, recusa o GitHub; o site novo é feito em Next.js: as notícias saem da API WordPress em trabalho.jaboatao.pe.gov.br/wp-json, mas os links apontam para backendoficial.jaboatao.pe.gov.br, que dá 403, e o endereço público das notícias ainda não foi achado, 5/12) · Qualifica PE, notícias da SEDEPE (notícias oficiais) · SENAI PE (`senac_ma.py`, Claude) · vigia: Senac PE |
| **Alagoas** (21) | OxeTech Lab (`oxetech.py`, código) · Senac AL e SENAI AL (`senac_ma.py`, Claude) · Prefeitura de Maceió (notícias oficiais) |
| **Sergipe** (3) | Senac SE, PSG (`senac_se.py`, código, desde 9/12: lista pública do portal do PSG; 26 turmas, 18 em Aracaju, inscrições a partir de 16/12) · SENAI SE, Matrícula Web «Turmas Abertas» (só abre com IP do Brasil: tarefa do navegador com VPN, `fontes_navegador.json`) · Fundat, da Prefeitura de Aracaju (notícias oficiais pela API JSON do site, desde 9/12) · IFS, últimas notícias (RSS, desde 9/12) |
| **Bahia** (9) | Senac BA, PSG (`senac_ba.py`, código) · Treinar para Empregar, Salvador (`salvador_tpe.py`, código) · Prefeitura de Salvador (notícias oficiais, desde 2/12; a API do portal parou a 23/10) · vigias: SENAI BA, SEC BA (técnicos por sorteio), IF Baiano, 4 OSCs aprovadas · EJA (lembrete 6/01) |
| **Piauí** (2) | Senac PI e SENAI PI (`senac_ma.py`, Claude; o Senac PI tem o certificado do site expirado) · Governo do Piauí (notícias oficiais) · Prefeitura de Teresina (notícias, no Chrome: o GitHub não chega ao site; desde 5/12) · FADEX, Acredita no Primeiro Passo (tarefa do navegador) · vigia: Seduc PI (lembretes 1/02 e 3/05) |
| **Maranhão** (2) | Senac MA e SENAI MA (`senac_ma.py`, Claude) · IEMA, editais FIC (notícias oficiais) · Prefeitura de São Luís (notícias, no Chrome: recusa o GitHub; desde 5/12) |
| **Pará** (106) | Senac PA, PSG (`senac_pa.py`, código) · SENAI PA (`senai_pa.py`, código) · Prefeitura de Ananindeua, agência Ananews (notícias oficiais, desde 5/12) |
| **Amazonas** (2) | Cetam (`cetam.py`, código; «Por abrir» desde que o edital sai, 27/11) · Senac AM, PSG (`senac_am.py`, código, todos os dias desde 29/11 e de novo ao meio-dia de Manaus desde 5/12, pelo fluxo `senac-am-tarde.yml`: as inscrições duram poucos dias, às vezes um só) · SENAI AM (`senac_ma.py`, Claude) · notícias da Prefeitura de Manaus (`noticias_oficiais.py`) · vigias: SENAI AM (chamada pública), OELA · IFAM fora (E3) · Senar e-Tec na agenda (abril) |
| **Amapá** (10) | Senac AP e SENAI AP (`senac_ma.py`, Claude) · Senac AP, vigia das turmas gratuitas na agenda em JSON (`vigiar.py`, desde 5/12; a 5/12 nenhuma com vagas) · Ifap ProEJA e EJA estadual (à mão; lembrete 5/01) |
| **Acre** (5) | Senac AC (`senac_ma.py`, Claude) · Prefeitura de Rio Branco e Governo do Acre (notícias oficiais) · Ieptec/Dom Moacyr (notícias oficiais, API WordPress, desde 9/12) · Ifac, seleções em andamento (no Chrome: recusa o GitHub; FIC só sem nota, E3; desde 9/12) |
| **Rondônia** (1) | IFRO, FIC (`ifro_fic.py`, código) · Programa Vencer, SEAS (vigia) · SENAI RO, Gratuidade Regimental (`senai_ro.py`, código: página + editais de aprendizagem) · Senac RO (`senac_ma.py`, Claude; a categoria «PSG» da loja do site estava vazia a 5/12) · IDEP e Prefeitura de Porto Velho (notícias oficiais) |
| **Roraima** (1) | Escola Barão de Parima (à mão a 27/11) · Senac RR (`senac_rr.py`, código; turmas todas fechadas a 26/11) · Escolegis da ALE-RR e Governo de Roraima (notícias oficiais) |
| **Tocantins** (1) | Senac TO (`senac_to.py`, código) · Prefeitura de Palmas (notícias oficiais) |
| **Goiás** (4) | Prefeitura de Goiânia, EJA 2027 «Por abrir» a 04/01 (à mão, auditoria 5) · Seduc-GO, EJA (à mão, 27/11) · IF Goiano Porangatu, 2 técnicos integrados por sorteio (Edital 001/2026, até 03/12; à mão, regra I8, 27/11) · IF Goiano Morrinhos e Urutaí, integrados por histórico escolar: fora (E3) · IFG integrados: prova, fechou a 01/11 · Cotec, Colégios Tecnológicos de Goiás, capacitações presenciais turma a turma (`cotec.py`, código, desde 5/12; técnicos com edital ficam fora, E3) · Escolas do Futuro de Goiás, vigia do catálogo (`vigiar.py`, desde 5/12; a 5/12 os 364 cursos estavam com inscrições indisponíveis; os técnicos de 2026/1 abriram em janeiro) · a fazer: Senac GO (edital PSG 2027, agenda a 26/01), SENAI GO |
| **Distrito Federal** (9) | Sedet-DF, Jornada da Mulher Trabalhadora (à mão, 27/11) · IFB, 7 cursos técnicos EJA-EPT 2027 «Por abrir» (à mão, 27/11; o IFB pede CAPTCHA ao GitHub) · SENAI DF, Gratuidade Regimental, Edital 01/2027 (curso geral à mão, 27/11; o site não responde ao GitHub; na tarefa do navegador) · Senac DF, bolsas de 100% do PSG, oferta do trimestre em PDF (Chrome, `senac_df_navegador.py`, desde 5/12; o site recusa o GitHub com «AFD - WAF Block», mas abre no Chrome com IP do Brasil; 1.º trimestre de 2027: inscrições de 17/11/2026 a 10/01/2027, ordem de inscrição) |
| **Mato Grosso** (8) | IFMT, 7 cursos técnicos subsequentes (vagas remanescentes, Edital 234/2026, até 13/12; à mão, auditoria 5) · IFMT, vagas remanescentes dos técnicos integrados por sorteio (Edital 205/2026, até 08/12; à mão, regra I8, 27/11) · notícias do SENAI MT (`noticias_oficiais.py`) · Senac MT (sem lista de vagas: inscrição por WhatsApp ou na unidade) · SER Família Capacita (SENAI MT e Governo de MT, 50 mil vagas para pessoas vulneráveis; o painel do Power BI só tem turmas de julho de 2026) · IFMT: seleções 2027/1 já fechadas (agosto e setembro); selecao.ifmt.edu.br com erro de certificado |
| **Mato Grosso do Sul** (12) | Senac MS (`senac_ms.py`, código: consulta de vagas e editais em PDF) · IFMS, 8 cursos técnicos EJA EPT 2027.1 (à mão, 27/11; o IFMS recusa o GitHub e a VPN, abre no Chrome sem VPN; o 2027.2 abre inscrições em maio) · notícias do SENAI MS (`noticias_oficiais.py`) |
| **São Paulo** (355) | Senac SP, bolsas do PSG turma a turma (Chrome, `senac_sp_navegador.py`, diário) · SENAI-SP, cursos livres gratuitos turma a turma (Chrome, `senai_sp_navegador.py`, diário) · Qualifica PG, Praia Grande (`qualifica_pg.py`, código, desde 2/12) · Fundo Social SP, página inicial (notícias oficiais; cursos de Natal nas Praças) · Prefeituras de Osasco, Suzano e São Vicente (notícias oficiais) · Guarulhos, São Bernardo e Diadema (Chrome, pendentes de VPN) · Ceprocamp (Campinas), 6 técnicos 2027/1 (8 turmas), inscrições de 01 a 15/12 (C-e0d84aaf; a Fumec recusa o GitHub; edital relido no Chrome a 5/12) · EJA da rede municipal de SP (C-b0d81ba7, matrícula o ano todo) · Fundação Paulistana, pré-inscrição contínua (C-6bd83298, 24 cursos) · Caminho da Capacitação do Fundo Social, 34.º ciclo a partir de 07/12 (C-3328009c; ver os ciclos seguintes na página do programa) · Senac SP, cartão geral das bolsas integrais do PSG (à mão, 27/11; o site recusa o GitHub, tarefa do navegador; a 27/11 havia 293 turmas abertas em 38 cidades) · SENAI-SP, cartão geral dos cursos livres gratuitos (388 a 27/11; turmas só no Chrome) · Senar SP, próximas turmas dos 305 cursos (no Chrome uma vez por semana: `scripts/navegador/senar_sp.js` + `senar_navegador.py`, desde 29/11; regra I10) · Qualifica SP, Portal Trampolim (`qualifica_sp.py`, código, desde 2/12; a 28/11 não havia turmas abertas) · Escola de Ouro Andreense, Santo André (`escola_ouro.py`, código, desde 2/12) · IFSP (3.235 vagas, sorteio, até 04/12) à espera de decisão do responsável: taxa de inscrição de R$ 30 · a fazer: EJA de SP, cursos a distância do SENAI-SP (certificado gratuito, falta saber se abertos a todo o Brasil) |
| **Rio de Janeiro** (104) | EJA da rede estadual (C-7c164d46; Matrícula Fácil 2027, 1.ª fase até 04/12; a Seeduc recusa o GitHub) · Senac RJ, cartão geral do PSG (C-16e96bdf; 45 cursos por unidade em 11 cidades a 5/12; à mão, o site recusa o GitHub, tarefa do navegador) · Senac RJ + Governo do Estado (PROPAG), técnicos subsequentes (C-65877a6d; Chrome, `senac_rj_navegador.py`, diário, desde 4/12: prazo, início, cidades e contagem automáticos; 11 turmas a começar a 07/12; a concomitante fechou a 30/10) · Firjan SENAI, turma a turma do edital de qualificação profissional (`firjan_senai.py`, código, desde 30/11; ~450 turmas, 11.260 vagas, ordem de inscrição; desde 4/12 lê as colunas pela posição e manda para Rever os nomes com endereço ou cortados, regra T29) · Qualificação Setorial da Firjan fica fora (prioridade a indicados por sindicatos) · FAETEC: a oferta vista tinha entrevista · a fazer: EJA da Prefeitura do Rio (abre em janeiro; lembrete a 11/01/2027), IFRJ, IFF, CEFET/RJ |
| **Minas Gerais, Espírito Santo** (187 e 0) | Prefeitura de Uberlândia, Centros Profissionalizantes (Chrome, `uberlandia_navegador.py`, diário, desde 2/12) · Prefeitura de Contagem (notícias oficiais) · Juiz de Fora e FUNDEC (Chrome, pendentes de VPN) · Prefeitura de BH, PMQER (vigia dos informativos mensais; 4 cursos à mão a 28/11) · Programa Autonomia e Renda Petrobras, SENAI Betim · VixCursos de Vitória (`vixcursos.py`, código, desde 28/11) · Senar MG, agenda de cursos programados (`senar_mg.py`, código, desde 29/11; regra I10) · Locais ligados a 27/11 · Trilhas de Futuro fechou a 10/11 · SENAI Betim (Petrobras) sem forma de seleção · EJA de MG: vagas remanescentes de 21/01 a 03/02/2027 · vistos a 28/11 sem nada aberto que se prove: Senac MG (API do PSG com 0 cursos; na tarefa do navegador), CEETs (seleção por notas, fora), Qualificar ES, IF Sudeste MG, IFSULDEMINAS (taxa), IFES · Senac ES, turmas do PSG do catálogo de cursos gratuitos (`senac_es.py`, código, desde 5/12; só turmas «PSG» com preço 0,00; turmas «MISTO» e cursos para crianças ficam de fora) · SENAI ES, comunicados de vagas da Gratuidade Regimental (`senai_es.py`, código, desde 30/11; lembrete do comunicado FIC 2027/1 a 18/12) · SENAI MG sem gratuidade aberta · +IFMG e MOOC do CPS lidos todos os dias por `moodle_abertos.py` (desde 28/11) · a fazer: EJA do ES e de MG em janeiro (lembrete a 12/01/2027) |
| **Paraná, Santa Catarina, Rio Grande do Sul** (210, 129 e 56) | Senac PR, turmas do PSG turma a turma (Chrome, `senac_pr_navegador.py`, diário, desde 2/12; com diagnóstico de páginas que falham) · Guia Curitiba, cursos e oficinas gratuitos da Prefeitura (Chrome, `guia_curitiba_navegador.py`, diário, desde 2/12) · Prefeitura de Canoas (notícias oficiais) · IFRS Campus Porto Alegre e Campus Restinga, cursos de extensão e FIC (notícias oficiais, API dos sites dos câmpus, desde 9/12) · Governo do RS, últimas notícias (RS Qualificação Recomeçar, Carretas do Saber; notícias oficiais, desde 5/12) · Prefeitura de Caxias do Sul (notícias no Chrome: o GitHub não chega ao site; desde 5/12) · Locais ligados a 28/11 (aba Locais, `cursos.py`, `semanal.py`; 7 pesquisas semanais e sites de confiança por estado) · Senac RS, PSG (`senac_rs.py`, código: «Consulta Vagas») · Senar SC, agenda de treinamentos (`senar_sc.py`, código, desde 29/11; regra I10) · Senar PR, catálogo com as próximas turmas (`senar_pr.py`, código, desde 29/11; regra I10) · Senar RS, agenda (no Chrome uma vez por semana: `scripts/navegador/senar_rs.js` + `senar_navegador.py`, desde 29/11) · Senac SC, turmas «Curso Gratuito» do PSG (`senac_sc.py`, código; integrados entram desde 29/11; cursos com «Comprovante de Conhecimento Específico» entram desde 29/11, com aviso) · Senac PR, técnicos PSG 2027/1 (à mão no Chrome, editais 003 e 004/2026; tarefa do navegador) · SENAI SC, editais de gratuidade (`senai_sc.py`, código; turma aberta só nas inscrições do público em geral) · SENAI PR (nada aberto; técnicos e Qualifica Paraná no vigia) · SENAI RS (nada aberto com datas; tarefa do navegador) · EJA estadual PR (até 11/12) e RS (2.ª chamada 13/12 a 06/01) · técnicos subsequentes estaduais de SC (remanescentes 3 a 8/12) · IFSC Proeja/FIC Caçador (até 16/02/2027) · IFRS: Moodle aberto com spam escondido (pendência; vigia semanal `vigiar_spam.py` de todos os sites dos cursos) · IFC técnicos subsequentes 2027/1 (16 cursos, sorteio a 18/12) · Sesi PR Nova EJA · Sesi RS Prepara+ · a fazer: FIC por câmpus em IFPR, IFSC, IFC, IFRS, IFSul, IF Farroupilha, EJA (SESI SEJA PRO+ em SC) |
| **On-line, todo o Brasil** (984) | Escola Virtual de Governo, Fundação Bradesco, FGV, Escola do Trabalhador 4.0, Aprenda Mais, Sebrae (resumo) · Senar Play, 209 cursos para quem trabalha no campo (`senar_play.py`, código, desde 28/11; regra I10) · Moodle do IFRS, cursos abertos (`ifrs_moodle.py`, desde 29/11; 28 cursos) · catálogos sob demanda (`catalogo.py`) · pesquisa semanal (`cursos.py`, Claude) |

Todos os estados recebem também a pesquisa semanal (Claude) e a verificação (Claude).

**Notícias oficiais** (`noticias_oficiais.py`, lista `FONTES`; o número atual está na seção 3; catalogação de 29/11/2026 no HISTORICO «Catalogação de fontes (29/11)» e em `estado/catalogo_fontes.json`): leem a página, o feed RSS ou a pesquisa do site oficial; uma notícia nova sobre cursos vira um curso «Novo», que a verificação (Claude) ou uma pessoa confere antes de publicar.

**Cidades grandes com pouca cobertura** (regra T27, 4/12/2026): sondadas a partir do GitHub as prefeituras das cidades do top 100 com menos de 3 cursos presenciais e sem fonte. Entraram nas notícias oficiais (lidas todos os dias): Jundiaí (pesquisa «cursos gratuitos»), Belford Roxo (pesquisa do WordPress), Cuiabá, Olinda, Carapicuíba, Blumenau, Juazeiro do Norte e Caucaia. As que recusam o GitHub ou montam a lista por JavaScript foram para `fontes_navegador.json` (tarefa diária no Chrome): Itaquaquecetuba, Guarujá, Limeira, Franca, Cariacica, Vila Velha, Foz do Iguaçu, Caxias do Sul, Camaçari, Petrolina, Ribeirão das Neves, Barueri e Serra (Feira de Santana também, até 9/12/2026, quando passou para o RSS da prefeitura, lido pelo GitHub); Guarulhos ficou com o endereço certo da lista de notícias. Sem página utilizável: Ananindeua (as notícias saem num site de fora do domínio da prefeitura), Caruaru e Sumaré.

**Sesc em todos os estados** (pedido do responsável, 9/12/2026). O Sesc oferece vagas gratuitas pelo Programa de Comprometimento e Gratuidade (PCG): cursos, EJA, cultura e esporte. Nas notícias oficiais (lidas todos os dias pelo GitHub, filtro `INCLUIR_SESC`, que deixa de fora colônia de férias, corridas e campeonatos): Sesc Nacional (Sesc EAD EJA), RN (API do WordPress), PB, PE, SE, AL, RR e AM (feed das últimas notícias e busca do site por data), TO (lista de notícias, sem as mais antigas que 20 dias), AC, MA e PA (página inicial). No navegador (`fontes_navegador.json`, página feita em JavaScript): Sesc BA e Sesc AP. Sem fonte: Sesc RO (site parado desde 2024), Sesc CE (só páginas fixas no site da Fecomércio) e Sesc PI (site não achado). As notícias que passam no filtro viram curso «Novo» para a verificação, como as outras fontes; só entra no site o curso com edital oficial e gratuidade comprovada.

**Prefeituras de cidades grandes sem curso** (9/12/2026): a sonda mostrou que Joinville (API do WordPress) e Mauá (lista de notícias) já eram lidas pelo GitHub sem notícias de cursos, e que Juiz de Fora (recusa o GitHub) e Vila Velha (tempo esgotado) continuam na tarefa do navegador; Feira de Santana passou para o RSS da prefeitura.

**Vigias** (`vigiar.py`): fontes ainda fechadas ou sem lista legível. Avisam nas Pendências quando a página muda. Os vigias do Google Notícias fazem uma pausa de 4 s entre pedidos; num erro 429 esperam e tentam de novo (30, 60, 120 s) e, se o bloqueio continuar, os restantes ficam para o dia seguinte (27/11: 36 falhas numa só rodada antes da correção).

**Não abrem a partir do GitHub** (lidos pela tarefa diária no Chrome; lista e nota de cada um em `fontes_navegador.json`, contagem na seção 3). As marcadas «pendentes de VPN» (Guarulhos, São Bernardo, Diadema, Juiz de Fora, FUNDEC) já podem ser lidas com o responsável no Brasil (desde 2/12); a 4/12 a lista de notícias de Guarulhos estava em guarulhos.sp.gov.br/index.php/todas-noticias. O Senac RJ turma a turma passou ao passo 3b a 4/12.

**Retirado**: SENAI Play (24/11: o certificado é pago, regra E1; o script `senai_play.py` foi apagado a 2/12/2026, decisão do responsável; fica no histórico do git).

<!-- mapa:inicio -->

## 3. Mapa dos scripts (gerado)

Gerado por `scripts/mapa_rotinas.py` a partir dos workflows e dos próprios scripts; não editar à mão. «Claude» = o script chama a API da Anthropic (paga à parte).

### Rotinas do GitHub (65)

| Script | Onde corre | Claude | O que faz |
|---|---|---|---|
| `ajuda_custo.py` | Cursos do dia |  | Ajuda de custo, transporte ou alimentação lida da página oficial de cada curso, por código (6/12/2026, pedido do responsável). Para cada curso visível no site,… |
| `aprenda_mais.py` | Cursos do dia | sim | Cursos on-line abertos (MOOCs) dos institutos federais na plataforma Aprenda Mais, do MEC, com prova por código. |
| `arquivar.py` | Semana |  | Tira da base os cursos e as turmas que já terminaram, sem os apagar: passam para separadores de arquivo. |
| `auditar_requisitos.js` | Site |  | Auditoria dos requisitos mostrados no site (regra do responsável, 25/11/2026): corre depois de gerar o site e |
| `auditar_site.py` | Cursos do dia, Semana, Site |  | Auditoria automática do site publicado (8/12/2026, pedido do responsável depois da auditoria do ChatGPT). |
| `bradesco.py` | Cursos do dia | sim | Cursos on-line da Escola Virtual da Fundação Bradesco (ev.org.br), lidos do catálogo oficial, com prova por código. |
| `caged.py` | Caged |  | Ocupações com mais contratações perto de cada cidade, a partir do Novo Caged (30/11/2026, decisão do responsável). |
| `caminhos_digitais.py` | Cursos do dia |  | Turmas presenciais do «Caminhos Digitais» (Governo da Paraíba, Secties/Fapesq), lidas da página oficial de inscrição, sem Claude. |
| `catalogo.py` | Semana | sim | Varre o catálogo inteiro das instituições com cursos sob demanda (aba "Catálogos"), não só os cursos que a pesquisa semanal encontra (regra do responsável, 21/11/2026). |
| `centec.py` | Cursos do dia, Semana, Site |  | Turmas da Rede CVT (Instituto Centec), lidas da página oficial, sem Claude. |
| `cetam.py` | Cursos do dia |  | Cursos gratuitos do Cetam (Centro de Educação Tecnológica do Amazonas, Governo do Amazonas), lidos dos editais oficiais, sem Claude (24/11/2026). |
| `cobertura.py` | Site |  | Cobertura das maiores cidades: quantos cursos presenciais abertos tem cada uma das 100 cidades mais populosas do país. |
| `construir_site.py` | Cursos do dia, Semana, Site |  | Gera o site estático em docs/ a partir da folha (só conteúdos visíveis e locais ativos). |
| `cotec.py` | Cursos do dia |  | Turmas dos cursos de capacitação dos Colégios Tecnológicos de Goiás (Cotec), lidas do site oficial, sem Claude (5/12/2026). |
| `cursos.py` | Semana | sim | Rotina semanal de cursos gratuitos: o Claude pesquisa só em fontes de confiança, classifica cada curso, e a rotina confirma que o link abre antes de o acrescentar à… |
| `escola_ouro.py` | Cursos do dia |  | Cursos gratuitos da Escola de Ouro Andreense (Fundo Social de Solidariedade e Prefeitura de Santo André), lidos da lista pública do portal, sem Claude. |
| `escola_trabalhador.py` | Cursos do dia | sim | Trilhas gratuitas on-line da Escola do Trabalhador 4.0 (Ministério do Trabalho e Emprego e Microsoft), com prova por código. |
| `evg.py` | Cursos do dia | sim | Cursos on-line da Escola Virtual de Governo (EV.G), lidos da API pública oficial (api-evg.enap.gov.br), sem páginas. |
| `expirar.py` | Cursos do dia |  | Expira todos os dias os cursos cujo prazo de inscrição já passou. |
| `fgv.py` | Cursos do dia | sim | Cursos gratuitos on-line da FGV (cursosgratuitos.fgv.br, consórcio Open Education Global), com prova por código. |
| `firjan_senai.py` | Cursos do dia |  | Turmas gratuitas da Firjan SENAI (Rio de Janeiro, Gratuidade Regimental), lidas do edital oficial, sem Claude (30/11/2026, pedido do responsável: mais cursos nos… |
| `gorecife.py` | Cursos do dia |  | Turmas presenciais do Qualifica Recife (Prefeitura do Recife, Secretaria de Trabalho e Qualificação Profissional), lidas da lista pública da plataforma GO Recife, sem… |
| `guias.py` | Semana | sim | Auditoria e publicação dos guias "Antes de começar" (CPF, conta gov.br, CadÚnico). |
| `ifrn_fic.py` | Cursos do dia |  | Cursos FIC, de extensão e ProEJA do IFRN, lidos do portal oficial de processos seletivos, sem Claude (25/11/2026). |
| `ifro_fic.py` | Cursos do dia |  | Cursos FIC dos campi do IFRO, lidos dos editais oficiais, sem Claude (25/11/2026). |
| `ifrs_moodle.py` | Cursos do dia | sim | Cursos on-line abertos do Moodle do IFRS («Cursos Gratuitos e Abertos, inscreva-se já!»), com prova por código (29/11/2026). |
| `indexnow.py` | Site |  | Avisa os buscadores (Bing, Yandex, Seznam, Naver e outros que usam o IndexNow) das páginas que mudaram na última publicação do site (1/12/2026, preparação para o… |
| `mapa_rotinas.py` | Semana |  | Mapa das rotinas, gerado a partir do próprio repositório (housekeeping de 2/12/2026, pedido do responsável). |
| `matricula_edital.py` | Cursos do dia |  | Data de matrícula tirada do edital, para o site mostrar «Se for aprovado: matrícula de … a …» (25/11/2026). |
| `moodle_abertos.py` | Cursos do dia | sim | Cursos on-line abertos de duas plataformas Moodle públicas, com prova por código (desde 28/11/2026). |
| `noticias_oficiais.py` | Cursos do dia |  | Notícias oficiais de cursos gratuitos das prefeituras e governos (23/11/2026), sem Claude. |
| `oxetech.py` | Cursos do dia |  | Turmas presenciais do OxeTech Lab (Governo de Alagoas, Secretaria da Ciência, Tecnologia e Inovação), lidas da lista pública do site oficial, sem Claude. |
| `parceiros.py` | Cursos do dia, Semana | sim | Propostas de cursos enviadas por organizações parceiras. |
| `qualifica_pg.py` | Cursos do dia |  | Cursos do Qualifica PG (Prefeitura de Praia Grande, Secretaria de Assuntos Institucionais – Seai), sem Claude. |
| `qualifica_sp.py` | Cursos do dia |  | Cursos do Qualifica SP (Governo do Estado de São Paulo, Secretaria de Desenvolvimento Econômico), lidos da busca pública do Portal Trampolim, sem Claude. |
| `salvador_tpe.py` | Cursos do dia |  | Turmas presenciais do Treinar para Empregar (Prefeitura de Salvador, Semdec/SIMM), lidas da lista pública do site do programa, sem Claude (23/11/2026). |
| `sebrae.py` | Cursos do dia | sim | Cursos on-line gratuitos do Sebrae (loja.sebrae.com.br), lidos do catálogo oficial, com prova por código. |
| `semanal.py` | Semana |  | Uma vez por semana: publicação para o canal de WhatsApp, cartaz em PDF com QR code e newsletter. Se houver chave do Brevo, envia a newsletter e manda a publicação de… |
| `senac_am.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade no Amazonas, lidas da consulta de vagas oficial, sem Claude (29/11/2026). |
| `senac_ba.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade na Bahia, lidas da consulta de vagas oficial, sem Claude (25/11/2026). |
| `senac_es.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade no Espírito Santo, lidas do catálogo de cursos do Senac ES, sem Claude (5/12/2026). |
| `senac_ma.py` | Cursos do dia, Semana | sim | Editais do Programa Senac de Gratuidade do Maranhão (Senac MA) e do Acre (Senac AC): turmas lidas do documento oficial. A lista de editais muda de um Senac para o… |
| `senac_ms.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade em Mato Grosso do Sul, lidas da página oficial, sem Claude (27/11/2026). |
| `senac_pa.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade no Pará, lidas do portal oficial do PSG, sem Claude (24/11/2026). |
| `senac_rr.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade em Roraima, lidas do portal de seleções oficial, sem Claude (25/11/2026). |
| `senac_se.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade em Sergipe, lidas da lista pública do portal do PSG (psg.se.senac.br/api/course/filter), sem Claude; datas convertidas de UTC para Brasília (9/12/2026). |
| `senac_rs.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade no Rio Grande do Sul, lidas da «Consulta Vagas» oficial, sem Claude (28/11/2026). |
| `senac_sc.py` | Cursos do dia |  | Turmas gratuitas do Programa Senac de Gratuidade em Santa Catarina, lidas do portal oficial, sem Claude (28/11/2026). |
| `senac_to.py` | Cursos do dia |  | Turmas do Programa Senac de Gratuidade no Tocantins, lidas da lista oficial de cursos do site, sem Claude (25/11/2026). |
| `senai_es.py` | Cursos do dia |  | Turmas gratuitas do SENAI Espírito Santo (Gratuidade Regimental), lidas dos comunicados oficiais, sem Claude (30/11/2026, pedido do responsável: mais cursos nos… |
| `senai_pa.py` | Cursos do dia |  | Cursos gratuitos do SENAI Pará (Gratuidade Regimental), lidos das páginas oficiais das unidades, sem Claude (24/11/2026). |
| `senai_rn.py` | Cursos do dia |  | Vagas gratuitas regimentais do SENAI Rio Grande do Norte, lidas da lista «Oportunidades» e do edital, sem Claude (26/11/2026). |
| `senai_ro.py` | Cursos do dia |  | SENAI Rondônia, Programa de Gratuidade Regimental (aprendizagem industrial), lido por código, sem Claude (27/11/2026). |
| `senai_sc.py` | Cursos do dia |  | Turmas gratuitas dos editais de gratuidade do SENAI Santa Catarina, lidas por código, sem Claude (28/11/2026). |
| `senar_mg.py` | Cursos do dia |  | Cursos presenciais gratuitos do SENAR Minas, lidos da «Agenda de Cursos Programados» oficial, sem Claude (29/11/2026). Entram pela regra I10 (cursos para quem… |
| `senar_play.py` | Cursos do dia |  | Cursos on-line gratuitos do Senar Play (EaD do Serviço Nacional de Aprendizagem Rural), sem Claude (28/11/2026). |
| `senar_pr.py` | Cursos do dia |  | Cursos presenciais gratuitos do SENAR Paraná, lidos do catálogo oficial com as próximas turmas, sem Claude (29/11/2026). Entram pela regra I10 (cursos para quem… |
| `senar_sc.py` | Cursos do dia |  | Cursos presenciais gratuitos do Senar Santa Catarina (Formação Profissional Rural e Promoção Social), lidos da agenda oficial de treinamentos, sem Claude… |
| `testar_site.js` | Cursos do dia, Semana, Site |  | Teste do site antes de publicar (26/11/2026): abre docs/cursos.html num navegador simulado (jsdom), com os dados |
| `turmas.py` | Cursos do dia, Semana, Site |  | Turmas dos cursos, lidas diretamente das páginas oficiais, sem Claude. |
| `verificar.py` | Cursos do dia, Semana | sim | Verificação semanal: o Claude relê a página de cada curso visível, confirma se continua aberto e gratuito e escreve o passo a passo de inscrição em linguagem simples. |
| `verificar_organizacoes.py` | Semana, Site |  | Verificação das organizações e unidades de inscrição, sem Claude. |
| `vez.py` | Cursos do dia, Semana, Site |  | Ordem entre as rotinas e disparo de reserva (corre no início de cada rotina, antes de tudo o resto). |
| `vigiar.py` | Cursos do dia |  | Vigia páginas oficiais que ainda não têm leitor próprio porque, quando foram vistas, não havia nada aberto. |
| `vigiar_spam.py` | Semana |  | Procura, uma vez por semana, links de apostas ou de remédios escondidos nos sites para onde o site manda as pessoas (regra de 28/11/2026, depois do caso do Moodle do… |
| `vixcursos.py` | Cursos do dia |  | Turmas dos cursos de qualificação da Prefeitura de Vitória (QualificaVix, com o Senac ES e o SENAI ES), lidas do portal Vix Cursos, sem Claude (28/11/2026). |

### Leituras no Chrome (texto gravado no Chrome, passado à base no GitHub) (8)

| Script | Onde corre | Claude | O que faz |
|---|---|---|---|
| `guia_curitiba_navegador.py` | diária (3b): `navegador/guia_curitiba.js` em https://guia.curitiba.pr.gov.br/evento/listar |  | Cursos e oficinas gratuitos do Guia Curitiba (Prefeitura de Curitiba), lidos no Chrome do responsável. Sem Claude: este script só passa para a base o que a leitura no… |
| `senac_df_navegador.py` | diária (3b): `navegador/senac_df.js` em https://www.df.senac.br/programa-de-bolsas/ |  | Turmas com bolsa de 100% do Senac DF (Programa Senac de Gratuidade), da oferta do trimestre em PDF, lida no Chrome. Sem Claude: este script só passa para a base o que… |
| `senac_pr_navegador.py` | diária (3b): `navegador/senac_pr.js` em https://www.pr.senac.br/busca/?p=psg |  | Turmas com vagas do Programa Senac de Gratuidade (PSG) do Senac Paraná, lidas no Chrome do responsável. Sem Claude: este script só passa para a base o que a leitura… |
| `senac_rj_navegador.py` | diária (3b): `navegador/senac_rj.js` em https://www.rj.senac.br/curso-tecnico-gratuito/turmas |  | Turmas dos cursos técnicos gratuitos do Senac RJ com o Governo do Estado (PROPAG), lidas no Chrome do responsável. Sem Claude: este script só passa para a base o que… |
| `senac_sp_navegador.py` | diária (3b): `navegador/senac_sp.js` em https://www.sp.senac.br/bolsas-de-estudo |  | Turmas com bolsa integral do Senac São Paulo (Programa Senac de Gratuidade), lidas no Chrome do responsável. Sem Claude: este script só passa para a base o que a… |
| `senai_sp_navegador.py` | diária (3b): `navegador/senai_sp.js` em https://www.sp.senai.br/cursos/cursos-livres/0?gratuito=1 |  | Turmas dos cursos livres gratuitos do SENAI-SP (Gratuidade Regimental), lidas no Chrome do responsável. Sem Claude: este script só passa para a base o que a leitura… |
| `senar_navegador.py` | semanal (segundas): `navegador/senar_rs.js + senar_sp.js` em https://www.senar-rs.com.br/agenda · https://faespsenar.com.br/cursos/; também em Cursos do dia |  | Turmas presenciais do SENAR RS e do SENAR SP, lidas no Chrome do responsável uma vez por semana (decisão de 29/11/2026). Entram pela regra I10 (cursos para quem… |
| `uberlandia_navegador.py` | diária (3b): `navegador/uberlandia.js` em https://www.uberlandia.mg.gov.br/ |  | Cursos mensais dos Centros Profissionalizantes da Prefeitura de Uberlândia, lidos no Chrome do responsável. Sem Claude: este script só passa para a base o que a… |

### Passos à mão (auditorias, conversões) (10)

| Script | Onde corre | Claude | O que faz |
|---|---|---|---|
| `aplicar_certificado.py` | à mão (`verificar.yml`) |  | Aplica a resposta do ChatGPT à rodada «certificado» (chatgpt_certificado.py, modo resposta): a resposta colada pelo responsável fica em… |
| `aplicar_chatgpt.py` | à mão (`verificar.yml`) |  | Aplica a resposta do ChatGPT (assinatura do responsável) ao texto de auditoria preparado por consultar_gpt.py. |
| `aplicar_eja.py` | à mão (`verificar.yml`) |  | Aplica a resposta do ChatGPT à rodada «eja» (chatgpt_eja.py, modo resposta): a resposta colada pelo responsável fica em estado/resposta_eja.txt e o código prova cada… |
| `chatgpt_certificado.py` | à mão (`verificar.yml`) |  | Rodada do ChatGPT (assinatura do responsável): o CERTIFICADO dos cursos, uma pergunta por entidade (25/11/2026). |
| `chatgpt_eja.py` | à mão (`verificar.yml`) |  | Rodada do ChatGPT (assinatura do responsável): matrícula na EJA das redes estaduais, um estado por pergunta (25/11/2026; pedido do responsável: EJA na varredura dos… |
| `consultar_gpt.py` | à mão (`verificar.yml`) |  | O GPT (OpenAI) como auditor das informações duvidosas do site. |
| `gpt_certificado.py` | à mão (`verificar.yml`) |  | Pergunta ao GPT (22/11/2026), uma por entidade: há uma página OFICIAL que diga, com todas as letras, que o certificado dos cursos online desta entidade é gratuito (ou… |
| `gpt_sebrae.py` | à mão (`verificar.yml`) |  | Pergunta única ao GPT (22/11/2026): há alguma página OFICIAL do Sebrae que diga, com todas as letras, que os cursos online da loja (os que a página chama só de “Curso… |
| `preparar_auditoria.py` | à mão, pelo Claude (auditoria semanal do site, T5) |  | Prepara o pacote da auditoria externa semanal do site (ChatGPT da assinatura do responsável, regra T5). |
| `pt_br.py` | à mão (`verificar.yml`) | sim | Passa para português do Brasil os textos já gravados na folha que o site e o responsável leem (21/11/2026). |

### Módulos comuns (usados pelos outros scripts) (11)

| Script | Onde corre | Claude | O que faz |
|---|---|---|---|
| `ajuda.py` | usado por ajuda_custo.py, construir_site.py |  | Ajuda de custo, transporte ou alimentação para quem faz o curso (6/12/2026, pedido do responsável: mostrar no cartão quando o curso dá alguma ajuda, sem prometer mais… |
| `base.py` | usado por ajuda_custo.py, aprenda_mais.py, arquivar.py, auditar_site.py… |  | Acesso à base de dados no Google Sheets. |
| `cartao_curso.py` | usado por paginas_cursos.py |  | Cartão do curso na página fixa, com a mesma estrutura e as mesmas classes do cartão da lista de cursos (app.js, «cartao»), escrito no HTML para o Google ler sem… |
| `comum.py` | usado por ajuda_custo.py, aprenda_mais.py, base.py, bradesco.py… | sim | Funções compartilhadas pelas rotinas: configuração, arquivos, Claude e verificação de links. |
| `janela.py` | usado por auditar_site.py, cartao_curso.py, construir_site.py, paginas_cursos.py… |  | Quando um curso está aberto, por abrir ou encerrado: a mesma regra em todo o site (8/12/2026). |
| `paginas.py` | usado por construir_site.py, verificar.py |  | Encontrar a página própria de um curso, sem Claude. |
| `paginas_cursos.py` | usado por paginas_lugar.py |  | Uma página por curso, para buscadores e assistentes de IA (pedido do responsável, 30/11/2026). |
| `paginas_guias.py` | usado por construir_site.py, paginas_cursos.py, paginas_lugar.py |  | Páginas fixas dos guias (30/11/2026, regra M21 do REGRAS.md). |
| `paginas_lugar.py` | usado por auditar_site.py, cobertura.py, construir_site.py, paginas_cursos.py |  | Páginas fixas por lugar, para buscadores e assistentes de IA (pedido do responsável, 29/11/2026). |
| `requisitos.py` | usado por construir_site.py |  | Requisitos de cada curso num formato curto, para o «Este curso é para mim?» da busca (1/12/2026, pedido do responsável). |
| `seo.py` | usado por construir_site.py, paginas_cursos.py, paginas_guias.py, paginas_lugar.py |  | Dados estruturados (schema.org em JSON-LD) para buscadores e assistentes de IA (30/11/2026, regra M22). |

### Listas de fontes

| Lista | Quantas |
|---|---|
| Notícias oficiais (`noticias_oficiais.py`, lista `FONTES`) | 107 |
| Vigias (`vigiar.py`, lista `VIGIAS`) | 54 |
| Editais lidos com Claude (`senac_ma.py`, lista `FONTES`) | 14 |
| Fontes lidas no Chrome pela tarefa diária (`fontes_navegador.json`) | 66 |
| … das quais «pendente de VPN» (esperam o computador no Brasil) | 5 |
| Lembretes da agenda por fazer (`estado/agenda_manual.json`) | 28 |

<!-- mapa:fim -->
