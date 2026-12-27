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
