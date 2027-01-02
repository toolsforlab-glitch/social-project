# Design do Estudar de Graça

Regras do aspecto visual do site: cores, letras, espaços, componentes e a lista de conferência de usabilidade. Descreve o site como ele está em 02/01/2027 (`site/estilo.css`, 798 linhas) e serve de referência para qualquer página ou componente novo.

## Como usar este arquivo

- O [REGRAS.md](REGRAS.md) continua a mandar (regra M42). Este arquivo detalha só o visual; o que se mostra e com que palavras está na seção 4 do REGRAS.md.
- Antes de criar ou mudar uma página, um componente ou um protótipo, ler as seções 2 a 6 e usar o que já existe. Só se cria um componente novo quando nenhum dos existentes serve.
- Uma decisão visual nova entra primeiro aqui, com a data e quem decidiu, e só depois no CSS.
- Ao pedir uma tela a uma IA (Claude ou outra), este arquivo vai junto com o pedido. Sem ele, a IA inventa a direção visual e o resultado sai diferente do resto do site.
- Os valores vêm do `site/estilo.css`. Se o CSS e este arquivo não baterem, corrige-se um dos dois no mesmo dia.

## 1. Princípios

Vêm de decisões do responsável, já aplicadas no site.

1. **Funciona em aparelho simples e com internet fraca ou cara.** Nada que pese: a fonte tem cerca de 35 KB, os ícones estão dentro do CSS, não há imagens decorativas (22 e 25/11/2026).
2. **Acessibilidade WCAG 2.2 AA**, autodeclarada (M33). Contraste, foco visível, teclado e leitura a 320 px de largura contam mais do que a aparência.
3. **Sóbrio.** Uma cor principal, uma cor de destaque, muito espaço em branco. Sem enfeites que não ajudem a pessoa a achar um curso.
4. **Ícone sempre com texto ao lado.** O público brasileiro precisa de referência visual, mas o ícone só entra se pesar pouco e não atrapalhar a acessibilidade (19/12/2026).
5. **A pessoa não pode ficar perdida.** Cada botão diz que página abre (M6) e o que está na tela bate com o que acontece depois do clique (M34).
6. **Igual em todo o site.** O mesmo cabeçalho, as mesmas palavras, os mesmos componentes em todas as páginas (M29).

## 2. Cores

Todas as cores de uso geral são variáveis em `:root`. O contraste foi calculado pela fórmula da WCAG.

| Variável | Valor | Onde se usa | Contraste |
|---|---|---|---|
| `--cal` | `#fbfbf8` | fundo de todas as páginas | |
| `--tinta` | `#1a1f2b` | texto | 15,9:1 sobre cal |
| `--tinta-suave` | `#4a5163` | texto secundário (entidade, notas) | 7,7:1 sobre cal |
| `--anil` | `#1d3f8f` | cor principal: links, título da página, botão comum, linha do alto | 9,4:1 sobre cal; branco sobre anil 9,7:1 |
| `--anil-escuro` | `#142d68` | link e botão com o mouse em cima; texto das etiquetas | 11,2:1 sobre anil-claro |
| `--anil-claro` | `#e8eefa` | fundo de avisos, etiquetas e cabeçalho de tabela | |
| `--pedra` | `#dfe3ec` | linhas finas de separação | |
| `--borda-campo` | `#767d8c` | borda das caixas de texto e de escolha | 4,0:1 sobre cal |
| `--girassol` | `#f6c343` | fio interno do foco do teclado e link «saltar para o conteúdo» | só como apoio: 1,6:1 sobre cal |
| `--folha` | `#2e7d4f` | mensagens de confirmação («busca salva») | 4,9:1 sobre cal |

**Cor de destaque** (20/12/2026, escolha do responsável): laranja queimado `#b4400e`, com `#933409` ao passar o mouse. Só nos botões que levam à inscrição (inscrever-se, página oficial, edital). É a única cor quente cheia do site e não se usa em avisos nem em «Buscar». Branco sobre o laranja: 5,7:1.

**Proporção**: cerca de 60% cal, 30% anil e seus tons, 10% laranja (regra 60-30-10).

**Etiquetas dos resultados** (`.factos li`), sempre fundo claro com texto escuro da mesma família:

| Tipo | Fundo | Texto | Contraste | Para quê |
|---|---|---|---|---|
| normal | `--anil-claro` | `--anil-escuro` | 11,2:1 | dados do curso |
| `.bom` | `#e5f3ea` | `#1f6640` | 6,1:1 | ponto a favor (certificado gratuito) |
| `.atencao` | `#fff4d6` | `#6b4e00` | 7,1:1 | algo a ter em conta (lista de espera) |
| `.urgente` | `#fde4dc` | `#8a2410` | 7,4:1 | inscrição que fecha em breve |
| `.publico` | `#f1e9fb` | `#4f2a86` | 8,9:1 | público a que o curso se destina |

**Foco do teclado** (02/01/2027, decisão do responsável): contorno anil de 3 px, afastado 2 px, com um fio girassol de 2 px por dentro. O anil dá 9,4:1 sobre o fundo cal e 8,4:1 sobre o anil-claro (WCAG 1.4.11 e 2.4.13). É uma regra só (`:focus-visible`) para todos os links, campos, botões e palavras explicadas; nenhum componente define um contorno de outra cor.

Regras:
- Cor nova só entra como variável em `:root` e nesta tabela, com o contraste medido: 4,5:1 para texto, 3:1 para bordas e ícones que informam.
- A cor nunca é a única pista: toda etiqueta colorida tem texto que diz a mesma coisa.
- Sem degradês, sem roxo como cor de interface (o lilás fica só na etiqueta `.publico`), sem fundo escuro.

## 3. Letras

- **Fonte**: Atkinson Hyperlegible (400 e 700), guardada no próprio site, só o conjunto latino. Foi desenhada para quem enxerga mal e distingue letras parecidas (I, l, 1; 0, O). Se não carregar, entram as fontes do aparelho (Segoe UI, Roboto, a do iPhone, Noto Sans, Arial).
- **Texto**: 1,125rem (18 px), altura de linha 1,6. Os valores em rem contam a partir de 16 px: 1rem são 16 px, 0,95rem são 15,2 px.
- **Títulos**: altura de linha 1,2.

| Elemento | Tamanho |
|---|---|
| Título da página (h1) | de 1,6 a 2,1rem, conforme a tela; em anil |
| Título de seção (h2) e nome do curso | 1,55rem |
| Subtítulo (h3) | 1,2rem |
| Menu, avisos, entidade | 1rem |
| Etiquetas, botão de ação, textos de apoio | 0,95rem |
| Menor tamanho aceito | 0,8rem (12,8 px), só em notas |

Regras:
- Só dois pesos: normal e negrito. Sem itálico para destacar e sem palavras inteiras em maiúsculas.
- Tamanhos em `rem`, para respeitar o tamanho de letra que a pessoa escolheu no aparelho.
- Hoje o CSS tem mais de vinte tamanhos diferentes, alguns quase iguais (0,9 / 0,92 / 0,95 / 0,98rem). Componente novo usa um dos tamanhos da tabela.
- Links são sublinhados e em anil. O pontilhado cinza e fino fica reservado às palavras difíceis explicadas (M27).

## 4. Espaço e forma

- **Largura do conteúdo**: 46rem (`--largura`), centrado, com 1,15rem de margem de cada lado. Linhas de texto curtas, fáceis de ler.
- **Cantos**: 10 px (`--raio`) em botões, avisos e caixas; 6 px em etiquetas; totalmente redondo (999 px) só nos filtros ativos e nas bolinhas numeradas.
- **Separação**: linhas finas em `--pedra`. Entre um curso e o seguinte na lista, linha de 2 px mais escura e bastante espaço (22/11/2026).
- **Sombras**: quase nenhuma. Só em elementos que flutuam por cima da página (como o balão de explicação).
- **Movimento**: só transições curtas que explicam uma mudança (o destaque breve de um curso na lista). Desligado para quem pede menos movimento no aparelho.
- **Larguras de tela**: o desenho parte do celular. Mudanças aos 40rem (filtros em duas colunas), 48rem e 64rem (lista com filtros ao lado). Tem de funcionar a 320 px sem rolar de lado.
- **Impressão e alto contraste**: há regras próprias (`@media print`, `forced-colors`); componente novo tem de passar nas duas.

## 5. Componentes

| Componente | Classe | Como é | Quando usar |
|---|---|---|---|
| Botão comum | `.botao` | fundo anil, texto branco, negrito | ação dentro do site (Buscar, salvar busca) |
| Botão secundário | `.botao.secundario` | sem fundo, borda anil de 2 px | segunda opção ao lado de um botão comum |
| Botão de ação | `.botao.acao` | fundo laranja, altura mínima de 2,75rem (44 px em tamanho padrão) | só o que leva à inscrição, à página oficial ou ao edital |
| Botão pequeno | `.botao.pequeno` | letra de 0,95rem, pouca margem; 44 px de altura mínima em telas de toque | ação menor ao lado de um texto |
| Etiqueta | `.factos li` | ver seção 2 | dados curtos do curso |
| Filtro ativo | `.filtro-ativo` | pílula anil com texto branco; 44 px de altura mínima em telas de toque | filtro que a pessoa escolheu; tocar remove |
| Aviso | `.aviso`, `.aviso-area` | fundo anil-claro, sem borda | informação que a pessoa precisa ler antes de seguir |
| Campo | `.campo` | rótulo em negrito por cima da caixa | toda entrada de texto ou escolha |
| Abrir e fechar | `details > summary` | sinal de mais ou de menos antes do título | conteúdo que nem todos precisam (passos, detalhes da turma) |
| Requisitos | `.requisitos` | linha anil de 4 px à esquerda, sem fundo | texto exato da fonte (M1) |
| Palavra difícil | pontilhado cinza | balão ao passar o mouse ou tocar | termos da lista da M27 |
| Etapas | `.degrau` | bolinha numerada e linha vertical | páginas de área (M37) |

**Ícones**: desenhos simples de um só traço, guardados como variáveis no CSS (`--i-relogio`, `--i-pino`, `--i-medalha` e outros) e pintados na cor do texto. São 22 hoje. Sempre ao lado de um texto, nunca sozinhos, e escondidos dos leitores de tela. Ícone novo entra na mesma lista, no mesmo estilo; não se usam emojis nem ícones de outra família. A única marca de terceiros é o logotipo do WhatsApp, sem alterações, ao lado da palavra.

**Textos dos componentes** (regras completas no REGRAS.md):
- O botão diz para onde leva. Nunca «clique aqui».
- Cada item da lista chama-se «resultado», não «cartão» (M13).
- O campo é sempre «Cidade», nunca «Município».
- Linguagem simples nos textos do projeto; palavras exatas da fonte nos requisitos (M1, M2).

## 6. O que não se faz

Sinais de site feito às pressas ou por IA sem direção, e coisas que o responsável já recusou:

- degradê, roxo ou fundo escuro como identidade;
- emojis no lugar de ícones ou em títulos;
- saudações vazias («Bem-vindo de volta», «Vamos começar?»);
- caixas com sombra forte, cantos muito redondos ou uma caixa dentro de outra;
- contornos coloridos para destacar blocos (recusado em 28/12/2026);
- faixa decorativa no alto (a de azulejo saiu em 8/12/2026; ficou uma linha anil de 6 px);
- título de página muito grande (reduzido em 8/12/2026);
- números em destaque sem a data a que se referem;
- animações que não explicam nada;
- seletor ou filtro novo sem antes pesar se não sobrecarrega a busca (M26).

## 7. Dez leis de usabilidade, aplicadas ao site

Lista de conferência para qualquer tela nova ou alterada. Cada lei tem o que significa aqui e a pergunta a fazer.

| Lei | O que significa no site | Pergunta de conferência |
|---|---|---|
| 1. Fitts | O que mais importa é grande e fica perto do dedo. | O botão de inscrição tem pelo menos 44 px de altura e está ao alcance do polegar no celular? |
| 2. Hick | Quanto mais opções, mais a pessoa demora a escolher. | Esta tela acrescenta uma escolha? Dá para tirar outra, esconder em «abrir e fechar» ou ocultar quando está vazia? |
| 3. Jakob | As pessoas esperam que o site funcione como os outros. | O link parece link, o botão parece botão, a busca está onde se espera? |
| 4. Miller | Informação em blocos pequenos. | Os requisitos estão um por linha? Há algum parágrafo longo que devia ser lista? |
| 5. Proximidade | O que está perto parece do mesmo grupo. | A instrução está colada ao botão a que se refere (M15)? Há algo solto entre dois blocos? |
| 6. Von Restorff | O diferente é o que se lembra. | Só uma coisa chama a atenção nesta tela? O laranja aparece só na ação principal? |
| 7. Zeigarnik | Tarefa pela metade não sai da cabeça. | A pessoa consegue retomar o que começou (busca salva, último lugar lembrado no aparelho)? |
| 8. Doherty | Resposta em menos de meio segundo. | A lista responde logo ao filtro, também num celular lento? |
| 9. Pico e fim | A pessoa lembra do melhor momento e do final. | O final da visita, o clique para a inscrição, leva mesmo ao lugar prometido (M34)? |
| 10. Posição na lista | O primeiro e o último são os mais lembrados. | O mais importante está no começo do resultado e a ação no fim? A ordem da lista ajuda? |

## 8. Antes de publicar uma mudança visual

1. Usa só cores, tamanhos e componentes deste arquivo, ou o arquivo foi atualizado junto.
2. Conferência de acessibilidade da M33: axe (WCAG 2.0, 2.1 e 2.2, níveis A e AA) no computador e a 320 px, teclado, foco visível, contraste, espaçamento do texto.
3. Lida num celular, com a letra aumentada, sem rolar de lado.
4. Passa na lista da seção 7.
5. Impressão e modo de alto contraste conferidos, se o componente é novo.
6. O teste do site (T11) e a auditoria automática passam.

## 9. Pontos por conferir

Achados ao escrever este arquivo. Cores soltas e tamanhos de letra ficam para quando uma mudança maior de layout mexer nessas regras; o que for novo já usa as variáveis e a escala. O primeiro achado, o contorno do foco em girassol com 1,6:1 sobre o fundo cal, foi corrigido em 02/01/2027 (seção 2).

- **Alvos pequenos** (decidido em 02/01/2027): em telas de toque (`@media (pointer: coarse)`), o botão pequeno, os filtros ativos e «Limpar filtros» passaram de cerca de 33 px para 44 px de altura mínima. Com mouse ficam como estavam. Alvo novo que se toca com o dedo segue a mesma regra.
- **Cores soltas**: o CSS tem 58 valores de cor diferentes e só 10 variáveis de cor. Vários são tons quase iguais (`#eef3fb`, `#eef2fb`, `#f2f5fb`). Dá para reduzir sem mudar o aspecto.
- **Tamanhos de letra**: mais de vinte valores, como descrito na seção 3.

Escrito em 02/01/2027, a pedido do responsável, a partir de três vídeos sobre design de sites com IA (sistema de design antes das telas, leis de usabilidade, sinais de «cara de IA»).
