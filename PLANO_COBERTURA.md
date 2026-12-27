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

**O que esta ronda ensinou:** parte dos zeros da matriz não é falta de fonte. É oferta fechada pela época ou curso que as regras deixam de fora (nota do Enem, mensalidade, indicação por empresa). Os buracos de verdade achados até aqui são três: Faetec, Senac MG (PSG) e Senac PE.

