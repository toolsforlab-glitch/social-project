Você vai me ajudar a auditar informações de cursos gratuitos para pessoas em situação de vulnerabilidade no Brasil. Preciso de provas escritas, não de conclusões. Use a pesquisa na web.

Regras:
- Procure só em páginas OFICIAIS da entidade de cada item (o domínio indicado): primeiro na própria página ou edital, depois noutras páginas do mesmo site. Não servem notícias, blogs, redes sociais nem sites de terceiros. Não deduza.
- Para cada pergunta, copie a frase EXATA, letra a letra, sem resumir, e o link exato da página onde ela está.
- Quando não encontrar uma frase, responda null nessa pergunta. É melhor null do que uma frase aproximada.
- Responda em JSON: uma lista de objetos {"item": número, "pergunta": "...", "frase": "..." ou null, "link": "..." ou null}.
- Hoje é 2027-01-02.

Itens:

1. Plataforma PROA (curso on-line de preparação para o primeiro emprego)
   Entidade: Instituto PROA. Página: https://www.proa.org.br/plataformaproa/ . Domínios oficiais: proa.org.br
   Perguntas:
   a) "selecao": como é o processo seletivo da Plataforma PROA (há prova, teste ou nota mínima? alguém é reprovado?). Frase que descreve as etapas.
   b) "eliminatorio": frase que diga se o teste elimina candidatos ou se todos os que cumprem idade e escolaridade entram.

2. Cursos livres de qualificação profissional da Fundação Dorina Nowill para Cegos
   Página: https://participe.fundacaodorina.org.br/inscricoes . Domínios oficiais: fundacaodorina.org.br
   Perguntas:
   a) "carga_horaria": carga horária de cada curso (Informática Básica, Massoterapia, Atendimento ao Cliente, Auxiliar Administrativo, Empreendedorismo, Desenvolvendo Talentos).
   b) "certificado": se os cursos dão certificado e se é gratuito.
   c) "modalidade": se são presenciais, a distância ou os dois, e para quem mora em que lugar.

3. TransEmpregos (projeto de empregabilidade para pessoas trans; curso TRANS-formAção)
   Página: https://www.transempregos.com.br/ . Domínio oficial: transempregos.com.br
   Perguntas:
   a) "cnpj": número de CNPJ e razão social da organização responsável, como aparecem no próprio site (rodapé, termos de uso, política de privacidade).

4. Instituto Percorre (antigo IOS), cursos gratuitos de 2027
   Página: https://institutopercorre.org.br/cursos/ . Domínio oficial: institutopercorre.org.br
   Perguntas:
   a) "selecao": como é a seleção dos alunos (há prova, entrevista ou critérios com pontos?).
   b) "duracao": duração ou carga horária dos cursos.
   c) "escolaridade": se o requisito «Ensino Médio» quer dizer estar cursando ou ter concluído.

5. Instituto Ramacrisna (Betim, MG), cursos gratuitos
   Página: https://ramacrisna.org.br/nossos-cursos/ . Domínio oficial: ramacrisna.org.br
   Perguntas:
   a) "selecao": qual é o critério do «Processo Seletivo» dos cursos (ordem de inscrição, sorteio, prova, entrevista, renda?).

6. Núcleos de Cultura (cursos gratuitos de gastronomia, moda, solda e outros, 196 horas)
   Página: https://cursos.nucleosdecultura.com.br/cursos . Domínio oficial: nucleosdecultura.com.br
   Perguntas:
   a) "selecao": como funciona a seleção dos alunos (resposta da pergunta «Como funciona a seleção?» nas páginas dos cursos).
   b) "entidade": nome completo e CNPJ da organização que realiza os cursos.

7. Cephas (Fundhas, Prefeitura de São José dos Campos), cursos a distância de 2027
   Página: https://cephas.org.br/index.php/2026/12/14/cephas-oferece-2-mil-vagas-em-cursos-gratuitos-a-distancia/ . Domínios oficiais: cephas.org.br, sjc.sp.gov.br
   Perguntas:
   a) "moradores": frase que diga se os cursos são só para moradores de São José dos Campos ou abertos a qualquer pessoa.
   b) "certificado": se os cursos dão certificado.

8. Uninter, cursos livres gratuitos
   Página: https://www.uninter.com/extensao/gratuitos/ . Domínio oficial: uninter.com
   Perguntas:
   a) "certificado": frase que diga se o certificado dos cursos livres gratuitos é gratuito ou pago.

9. Mackenzie, cursos on-line gratuitos
   Página: https://www.mackenzie.br/cursosgratuitos . Domínio oficial: mackenzie.br
   Perguntas:
   a) "cadastro": o que é preciso para começar um curso (cadastro, conta, ser aluno?). Frase das instruções de matrícula.

10. Programa Mulheres Mil + Cuidados (cursos para mulheres em institutos federais)
    Página do mapa: https://www.gov.br/mds/pt-br/orgaos/SNCF/mulheres-mil-cuidados . Domínios oficiais: gov.br e os sites .edu.br dos institutos federais
    Perguntas:
    a) "editais_2027": links de editais de seleção de ALUNAS (não de professores nem bolsistas) com inscrição aberta ou marcada para 2027, em qualquer instituto federal ou universidade. Para cada um: instituição, link, frase com o período de inscrição.
