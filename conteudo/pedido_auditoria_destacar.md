# Pedido de auditoria: «Para se destacar na área» e «Depois deste curso» (Estudar de Graça)

Data: 24/12/2026. O pedido é para o ChatGPT, que tem acesso local à pasta «Codigo (copia do GitHub)» no Drive.

## O que é o site

O Estudar de Graça (estudardegraca.com.br) reúne cursos gratuitos para pessoas em situação de vulnerabilidade em todo o Brasil. Cada área profissional tem uma página por estado e por cidade, organizada pelos eixos do MEC: a «trilha». O público é de baixa renda e baixa escolaridade, e muitas vezes trabalha por conta própria.

No fim de cada trilha há o bloco «Para se destacar na área». Ele mostra cursos de **outras** áreas que ajudam quem trabalha naquela profissão. Por exemplo, para quem trabalha com beleza: ter o próprio negócio, vender bem e cuidar do dinheiro.

## Como o bloco escolhe os cursos (regra M37 (9), em REGRAS.md)

1. Cada uma das 32 áreas tem uma lista de áreas laterais, da mais útil para a menos útil. O critério, por ordem de peso:
   - o que a profissão exige por lei (NRs do Ministério do Trabalho, Anvisa);
   - como as pessoas trabalham na área: por conta própria (negócio, vendas e dinheiro primeiro) ou com carteira (informática e atendimento primeiro);
   - a formação complementar do Catálogo Nacional de Cursos Técnicos (MEC) e as competências pessoais da CBO.
2. O bloco mostra um curso de cada área lateral, na ordem da lista, antes de repetir alguma. São até 4 presenciais no lugar e até 3 on-line com certificado gratuito.
3. Dentro de cada área lateral vêm primeiro os temas que mais servem a outras profissões (MEI, finanças do negócio, preço, atendimento, redes sociais, informática básica, NRs e primeiros socorros). Depois vêm os de certificado gratuito, os de nível básico e os mais curtos.
4. Só conta o assunto principal do curso. Ficam fora os cursos para público próprio (servidores, professores). Como lateral, «Segurança do trabalho e vigilância» só conta cursos de segurança do trabalho, não de vigilante.

O código está em `scripts/paginas_areas.py`, em `LATERAIS_POR_AREA`, `PREFERIDOS` e `ordenar_laterais`.

## O arquivo para auditar

`estado/destacar_para_auditoria.json`, com três partes:

- `listas`: as 32 áreas, cada uma com o eixo do MEC, as áreas laterais em ordem e a fonte citada;
- `amostra`: 20 trilhas reais, uma por área, sorteadas, com os cursos que aparecem hoje em «Para se destacar»;
- `amostra_cursos`: 30 páginas de curso reais, sorteadas, com o bloco «Depois deste curso» (tarefa 3).

As 32 áreas possíveis como laterais são as mesmas 32 de `listas` (campo `area`). Uma área não pode ser lateral de si mesma.

## Tarefa 1: as 32 listas

Para cada área, diga:

- se concorda com as áreas laterais e com a ordem;
- se não concordar, a lista que sugere, usando só nomes das 32 áreas, com 3 ou 4 laterais;
- o motivo, em uma frase;
- a fonte que sustenta a sua sugestão (NR, CBO, catálogo do MEC ou dado sobre como as pessoas trabalham na área). Se a fonte citada por nós estiver errada (por exemplo, o número da NR), diga qual é a certa.

Use a certeza: «alta», «média» ou «baixa».

## Tarefa 2: a amostra de 20 trilhas

Para cada curso de cada trilha, diga:

- se ajuda quem trabalha naquela área: «sim», «em parte» ou «não»;
- o motivo, em uma frase.

Abra a página da trilha se precisar de contexto. Não é preciso abrir as páginas dos cursos.

## Tarefa 3: o bloco «Depois deste curso» em 30 páginas de curso

No fim de cada página de curso há o bloco «Depois deste curso» (regra M37 (10), em REGRAS.md). Ele mostra a escada da área: a etapa do curso («Você está aqui») e, nas outras etapas, até 2 cursos presenciais abertos no estado (os da cidade da turma primeiro) ou, sem presenciais, até 2 on-line da mesma etapa. No fim vem «Para se destacar». As etapas são: «Para começar ou aperfeiçoar» (menos de 160 horas), «Qualificação profissional» (160 horas ou mais) e «Curso técnico».

Para cada página de `amostra_cursos`, diga:

- se a etapa marcada como a do curso está certa (pelo nome e pela carga horária do curso);
- para cada cartão: se é um passo que faz sentido para quem fez este curso, «sim», «em parte» ou «não», com o motivo em uma frase;
- se alguma frase do bloco pode confundir quem lê (por exemplo, «Nenhum curso presencial aberto nesta etapa»).

## Formato da resposta

Grave a resposta em `estado/destacar_chatgpt.json`, neste formato:

```json
{
  "listas": [
    {"area": "Beleza e estética", "concorda": true, "laterais_sugeridas": [], "motivo": "...", "fonte": "...", "certeza": "alta"}
  ],
  "amostra": [
    {"pagina": "https://estudardegraca.com.br/...", "curso": "título exato", "ajuda": "sim", "motivo": "..."}
  ],
  "cursos": [
    {"pagina": "https://estudardegraca.com.br/...", "etapa_certa": true, "cartoes": [{"titulo": "título exato", "faz_sentido": "sim", "motivo": "..."}], "frase_confusa": ""}
  ],
  "observacoes_gerais": "até 5 frases"
}
```

Quando `concorda` for true, deixe `laterais_sugeridas` vazio. Escreva em português do Brasil, frases curtas.
