# Pedido de auditoria completa do site «Estudar de Graça»

Você vai auditar o site estudardegraca.com.br, uma lista diária de cursos e oficinas gratuitos para pessoas em situação de vulnerabilidade em todo o Brasil. O site é gerado automaticamente por scripts e tem cerca de 3.800 páginas. Quero uma segunda opinião independente: encontrar páginas sem link, páginas desatualizadas, dados que não batem entre si e erros de conteúdo.

**É uma auditoria só de leitura.** Não altere, não apague e não mova nenhum arquivo. O único arquivo que você cria é o relatório (e a planilha de problemas) descrito no fim.

Responda em português do Brasil, em tom sóbrio.

## Onde estão os arquivos

Pasta: `G:\My Drive\07. Personal\05. Work Archive\Estudar de Graça\Auditorias do site\{DATA}\`

- `site_{DATA}.zip`: o site publicado, exatamente como está no ar (pasta `docs/`). Descompacte numa pasta temporária fora do Google Drive (por exemplo, `%TEMP%\auditoria-edg`) e trabalhe nela.
- Versão do código: commit `{COMMIT}` de {DATA_BR}, {HORA} UTC, do repositório público github.com/toolsforlab-glitch/social-project.
- `auditoria_site.json`: o resultado da auditoria automática que o próprio site faz a cada publicação (`scripts/auditar_site.py`). Use-o só para comparar: o que ela já aponta, diga que confirmou; o que ela não pegou, destaque.
- `RELATORIO ANTERIOR.md` (se existir): o relatório da auditoria anterior. Diga, no fim, quais problemas de lá voltaram.
- As regras do projeto estão em `G:\My Drive\07. Personal\05. Work Archive\Estudar de Graça\Codigo (copia do GitHub)\REGRAS.md`. Elas mandam sobre tudo. Os scripts que geram as páginas estão na pasta `scripts` ao lado, principalmente `paginas_lugar.py`, `paginas_cursos.py`, `cartao_curso.py`, `seo.py` e `construir_site.py`. Leia as regras antes de começar.

## Como o site é organizado (dentro de `docs/`)

| Arquivos | O que são |
|---|---|
| `index.html` e `cursos.html` | Página inicial e busca; a lista é montada por JavaScript a partir de `dados/cursos-web.json` |
| `cursos-gratuitos-<estado>.html` | Uma por estado (27) |
| `cursos-gratuitos-<cidade>-<uf>.html` | Uma por cidade com cursos (ou que já teve) |
| `cursos-gratuitos-online*.html` | Cursos on-line, em várias páginas |
| `cursos-gratuitos-de-<tema>.html`, `cursos-profissionalizantes-gratuitos*.html`, `eja-gratuita-*.html` | Páginas de tema, e de tema por estado |
| `curso-<nome>-c-<id>.html` | Uma página por curso: aberta (curso na lista atual) ou encerrada (curso que saiu da lista) |
| `guia-*.html`, `guias.html`, `antes.html` | Guias |
| `inscricoes-terminando-esta-semana.html`, `numeros.html`, `informacoes.html`, `encaminhar.html`, `sobre.html` | Outras páginas |
| `sitemap.xml`, `robots.txt`, `llms.txt` | Para buscadores e assistentes de IA |
| `dados/cursos.json` | Todos os cursos publicados, com turmas, cidades, datas e requisitos (a fonte de verdade das páginas) |
| `dados/cursos-web.json`, `dados/resumo-busca.json`, `dados/site.json` | Versões resumidas usadas pela busca e pelos números |

**O que é de propósito e não deve contar como erro** (mas deve ser contado e relatado à parte):
- Páginas de cursos encerrados continuam no ar para sempre, com o aviso «As inscrições deste curso estão encerradas» e cursos parecidos (regra M20). É normal que não recebam link de outras páginas.
- Páginas de cidade e de tema por estado também nunca saem do ar; sem cursos, dizem que não há cursos agora.
- Cursos com campo `so_futuro: true` (turmas anunciadas, inscrições ainda por abrir), e desde 23/12/2026 também os cursos sem turmas com `abertura` depois do dia da publicação, não entram nas listas principais nem nas contagens de «inscrições abertas» das páginas fixas; aparecem na seção «Inscrições que abrem em breve» das páginas de estado e de cidade. Na busca (`cursos.html`) eles aparecem nos 60 dias antes da abertura, com «Inscrições abrem em …».
- Nas páginas de curso, as turmas aparecem em dois grupos: «Turmas com inscrições abertas» e «Turmas com inscrições a abrir». Um curso pode ter um aviso público (`aviso` em `dados/cursos.json`), mostrado em destaque na página.
- Uma frase «Indicado para, segundo a instituição: …» (ex.: «estudantes e profissionais da área de comunicação», Senac SP) é o perfil do curso, não uma exigência: não conta como E4 (decisão do responsável, 23/12/2026).
- Cursos com mais de 40 turmas mostram as turmas agrupadas por cidade, em caixas que se abrem, e os requisitos e o que levar iguais em todas as turmas uma vez, em «Para todas as turmas».
- A página inicial não tem migalhas (BreadcrumbList): é o primeiro nível. As outras páginas fixas têm.
- Cursos de saúde da UNA-SUS e da Fiocruz com público-alvo de profissionais e estudantes da área entram quando são abertos a qualquer pessoa que se cadastre e voltados também a nível médio, técnicos e agentes de saúde (regra F10, decisão do responsável); o público-alvo aparece no aviso.
- As páginas das trilhas do TIC em Trilhas (ticemtrilhas.org.br/trail/…) respondem com HTTP 404, mas mostram a trilha normalmente no navegador (o site monta a página com JavaScript). Só é erro se o navegador não mostrar a trilha.
- Os títulos das páginas não têm números de cursos de propósito; a contagem fica no texto, com a data («Na atualização de {DATA_BR}, eram…»).

## O que verificar

Para cada item, diga quantos casos encontrou e liste os arquivos com a prova (o trecho exato ou o valor encontrado).

### 1. Links e páginas sem link
1. Partindo de `index.html`, siga todos os links internos (rastreamento completo). Liste as páginas que não são alcançadas, separadas por tipo: curso aberto, curso encerrado, cidade, tema, tema por estado, guia, outras. **Página de curso aberto sem link é erro grave.**
2. Links internos quebrados: `href` para um arquivo que não existe em `docs/`.
3. `sitemap.xml`: endereços que não existem como arquivo, arquivos HTML que não estão no sitemap e endereços repetidos.
4. Cada página tem `<link rel="canonical">` apontando para o próprio endereço (a página inicial aponta para a raiz; `cursos.html` também aponta para a raiz).

### 2. Dados × páginas (consistência)
1. Todo curso de `dados/cursos.json` (sem `so_futuro`) tem página própria **aberta**: não pode dizer «encerradas».
2. Nenhuma página de curso **aberta** pertence a um curso que não está em `dados/cursos.json`.
3. Todo curso presencial aparece na página do seu estado e na de cada cidade das suas turmas atuais que tenha página. Todo curso `so_futuro` aparece na seção «Inscrições que abrem em breve» do seu estado.
4. Nas listas, nenhum curso com prazo de inscrição anterior a {DATA_BR} e nenhuma turma já encerrada.
5. A contagem escrita no texto de cada página de estado, cidade e tema («eram N oportunidades…») bate com o número de itens listados nela.
6. Os números do dia batem entre si: `llms.txt`, `dados/resumo-busca.json` e `numeros.html`.
7. Na página de cada curso aberto: título, instituição, cidades, datas e link oficial iguais aos de `dados/cursos.json`.

### 3. Regras de conteúdo (amostra)
Escolha 40 cursos ao acaso de `dados/cursos.json`, de estados e instituições diferentes. Para cada um:
1. Confira, nos dados e na página, que há prova de gratuidade (a frase da fonte, nos campos de evidência) e nenhum preço ou taxa.
2. Confira que os requisitos estão com as palavras da fonte, um por linha, sem repetição.
3. Se tiver acesso à internet: abra o link oficial e diga se a página abre, se diz que é gratuito e se as datas batem. Não faça login, não preencha formulários e não clique em botões de inscrição. Se não tiver acesso, diga isso no relatório e pule esta parte.
4. Para cursos com `aviso`, confira que o aviso aparece na página do curso e que bate com a fonte.
5. Procure em todos os cursos (não só na amostra) sinais de curso que deveria estar fora pelas regras: «processo seletivo com prova», «redação», «nota do ENEM», «análise de currículo», «bolsa parcial», «taxa de inscrição», «mensalidade», «R$». Cursinhos pré-vestibulares, preparação para o Encceja e preparatórios para concursos públicos podem estar na lista: neles, a regra da prova vale para a entrada no próprio cursinho (sorteio, ordem de inscrição ou seleção pela renda são aceitos), não para o vestibular, o Enem ou o concurso para o qual o curso prepara.

### 4. Linguagem
1. Todo o texto do site deve estar em português do Brasil. Procure palavras de Portugal, por exemplo: «secção», «ficheiro», «telemóvel», «ecrã», «utilizador», «noutro», «contacto», «registo», «equipa», «facto», «palavra-passe», «descarregar», «está a fazer».
2. Links com texto vago («clique aqui», «saiba mais» sem dizer o quê).
3. Erros de digitação repetidos em textos que o próprio site escreve. Não conte os textos copiados das instituições, que ficam como estão.

### 5. Buscadores e assistentes de IA
1. Cada página tem um único `<h1>`, `<title>` e `<meta name="description">`, sem título repetido entre páginas diferentes.
2. Todos os blocos `application/ld+json` são JSON válido. Páginas de curso aberto têm `Course`; todas as páginas têm `BreadcrumbList` e o bloco `WebPage` com `dateModified`.
3. A data `dateModified` de cada página é igual à `lastmod` dela no `sitemap.xml`.
4. `<html lang="pt-BR">` em todas as páginas.
5. `llms.txt`: todos os links existem como arquivo em `docs/`.

### 6. Acessibilidade e peso
1. Imagens sem `alt`.
2. Páginas HTML com mais de 500 KB.

## O que entregar

Crie dois arquivos na mesma pasta desta auditoria:

1. **`RELATORIO DE AUDITORIA.md`**, com:
   - um resumo de no máximo 10 linhas: o estado geral e os problemas mais graves;
   - uma tabela com cada verificação acima: número do item, o que foi verificado, OK ou problema, e quantos casos;
   - para cada problema: a gravidade (alta, média ou baixa), a explicação, até 20 exemplos com o nome do arquivo e o trecho que prova o problema, e a causa provável no script, se der para identificar;
   - uma seção «O que é de propósito», com as contagens dos casos listados acima como intencionais;
   - uma seção «O que não deu para verificar», com o motivo.
2. **`problemas.csv`**, uma linha por caso encontrado, com as colunas: `item;gravidade;arquivo;problema;prova`.

Seja preciso: só aponte um problema se tiver a prova no arquivo. Quando não tiver certeza, diga «a confirmar» e explique por quê.
