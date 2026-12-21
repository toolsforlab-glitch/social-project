"""Notícias oficiais de cursos gratuitos das prefeituras e governos (23/11/2026), sem Claude.

Muitos cursos para quem mais precisa (ciclos da Semtas do Natal, Semtes de Maceió, Fortaleza Inclusiva…) não estão em
nenhuma lista de cursos: saem só como notícia no site oficial da prefeitura, com inscrição presencial e poucos dias de
prazo. Este script lê, todos os dias, as páginas de notícias oficiais da tabela FONTES e, quando aparece uma notícia
NOVA cujo título fala de cursos gratuitos ou de qualificação profissional, cria um curso «Novo» com o link da notícia
oficial (Origem «notícia oficial»).

A seguir, na mesma rotina, a verificação (verificar.py com VERIFICAR_ORIGEM="notícia oficial") lê cada notícia com
o Claude e aplica todas as regras do site (gratuidade com frase, prazo, prova para entrar, emprego, auditoria
independente) antes de publicar. Este script não publica nada.

Na primeira leitura de cada fonte, as notícias que já lá estão são só marcadas como vistas (essas já foram tratadas à
mão a 23/11/2026).
"""
import codecs
import datetime
import email.utils
import html as _html
import json
import os
import re
import sys
import time
import urllib.parse

from base import VERIFICACAO_INICIAL, Base, carregar_config, fechar_pendencia, pendencia_resumo
from comum import baixar, baixar_final, gravar_json, ler_json
from cursos import id_curso

ESTADO = "estado/noticias_oficiais.json"
ORIGEM = "notícia oficial"
DIAS_API = 20  # na API do WordPress (Piauí), só as notícias dos últimos dias

# Filtro das fontes de editais e notícias de institutos federais e secretarias de educação (catalogadas a 29/11/2026):
# os títulos falam de «FIC», «Proeja», «qualificação profissional» ou «EJA», e não de «cursos gratuitos».
INCLUIR_EDITAIS = (r"forma[çc][ãa]o inicial|\bFICs?\b|proeja|\bEJA\b|jovens e adultos|qualifica[çc][ãa]o profissional|mulheres mil|"
                   r"cursos?\s+(?:\w+\s+){0,2}(?:gratuit|de\s+qualifica|profissionaliz|de\s+capacita|t[ée]cnicos?)|vagas.{0,40}cursos")

# Sesc (Programa de Comprometimento e Gratuidade, PCG; 9/12/2026): as notícias falam de «vagas gratuitas», «bolsas
# gratuitas», «inscrições gratuitas» ou do próprio PCG, além dos cursos de qualificação e da EJA
INCLUIR_SESC = (r"^(?!.*(?:col[ôo]nia de f[ée]rias|corrida|triat|aquathlon|campeonato)).*?(?:\bPCG\b|comprometimento e gratuidade|(?:vagas|bolsas|inscri[çc][õo]es|matr[íi]culas)\s+(?:\w+\s+){0,2}gratuit|"
                r"\bEJA\b|jovens e adultos|cursos?\s+(?:\w+\s+){0,2}(?:gratuit|de\s+qualifica|profissionaliz)|"
                r"qualifica[çc][ãa]o profissional|vagas.{0,40}cursos)")

FONTES = [
    {"nome": "Prefeitura do Natal – Semtas", "pagina": "https://natal.rn.gov.br/semtas", "local": "BR-RN",
     "regiao": "Rio Grande do Norte", "cidade": "Natal", "entidade": "Prefeitura do Natal (Semtas)", "buscas": ["https://natal.rn.gov.br/semtas/noticias"]},
    {"nome": "Prefeitura de Maceió", "pagina": "https://maceio.al.gov.br/noticias", "local": "BR-AL",
     "regiao": "Alagoas", "cidade": "Maceió", "entidade": "Prefeitura de Maceió", "buscas": ["https://maceio.al.gov.br/busca?q=cursos", "https://maceio.al.gov.br/busca?q=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Prefeitura de Fortaleza", "pagina": "https://www.fortaleza.ce.gov.br/noticias", "local": "BR-CE",
     "regiao": "Ceará", "cidade": "Fortaleza", "entidade": "Prefeitura de Fortaleza"},
    {"nome": "Prefeitura de Fortaleza – Fortaleza Inclusiva", "pagina": "https://www.fortaleza.ce.gov.br/fortaleza-inclusiva",
     "local": "BR-CE", "regiao": "Ceará", "cidade": "Fortaleza", "entidade": "Prefeitura de Fortaleza (Fortaleza Inclusiva)"},
    # Piauí: o portal do governo (WordPress) tem pesquisa pública; usam-se só as notícias recentes
    {"nome": "Governo do Piauí", "api": "https://www.pi.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["cursos gratuitos", "qualificação profissional inscrições"], "local": "BR-PI", "regiao": "Piauí",
     "cidade": "", "entidade": "Governo do Piauí"},
    # Cagece Capacita (24/11/2026): cursos profissionalizantes gratuitos todos os meses em Fortaleza, com carta de
    # encaminhamento do Sine/IDT. O site da Cagece não abre fora do Brasil; as notícias saem no portal do Governo do
    # Ceará, cuja pesquisa (WordPress) abre a partir do GitHub. Os títulos falam de «cartas de encaminhamento», não de
    # «cursos gratuitos», daí o filtro próprio. Na primeira leitura já cria as notícias dos últimos 20 dias (nenhuma foi
    # tratada à mão).
    {"nome": "Governo do Ceará – Cagece Capacita",
     "api": "https://www.ce.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["cagece capacita"], "local": "BR-CE", "regiao": "Ceará", "cidade": "Fortaleza",
     "entidade": "Cagece (Cagece Capacita)", "incluir": r"cagece capacita.*(?:carta|curso|inscri|matr[íi]cula|vaga)",
     "primeira_leitura_cria": True},
    # Norte (26/11/2026). Roraima: a Escola do Legislativo (Escolegis) da Assembleia Legislativa abre turmas
    # presenciais gratuitas em Boa Vista várias vezes por ano, com inscrições de 2 ou 3 dias no site da ALE-RR
    # (ex.: 720 vagas, inscrições de 9 a 11/11/2026). Rondônia: o IDEP (Instituto Estadual de Desenvolvimento da
    # Educação Profissional, escolas técnicas estaduais) abre cursos de qualificação presenciais e remotos, com seleção
    # por ordem de inscrição, e a Escola Móvel nos municípios; as notícias saem no portal do Governo de Rondônia.
    {"nome": "Assembleia Legislativa de Roraima – Escolegis",
     "api": "https://al.rr.leg.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["escolegis"], "local": "BR-RR", "regiao": "Roraima", "cidade": "Boa Vista",
     "entidade": "Assembleia Legislativa de Roraima (Escola do Legislativo – Escolegis)",
     "incluir": r"(?:vagas|inscri[çc][õo]es|abre|oferta).{0,60}cursos|cursos.{0,60}(?:vagas|inscri)"},
    {"nome": "Governo de Rondônia – IDEP",
     "api": "https://rondonia.ro.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["inscrições cursos", "Escola Móvel inscrições"], "local": "BR-RO", "regiao": "Rondônia", "cidade": "",
     "entidade": "Governo de Rondônia (IDEP – Educação Profissional)",
     "incluir": r"inscri[çc][õo]es.{0,80}cursos|cursos.{0,80}inscri[çc][õo]es|vagas.{0,40}cursos"},
    {"nome": "Governo de Roraima",
     "api": "https://portal.rr.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["cursos gratuitos", "qualificação profissional inscrições"], "local": "BR-RR", "regiao": "Roraima",
     "cidade": "", "entidade": "Governo de Roraima"},
    # Amazonas (27/11/2026): a Prefeitura de Manaus (Semtepi, Cmaes) abre cursos gratuitos de qualificação e de arte
    # algumas vezes por ano; o portal é WordPress e a pesquisa abre a partir do GitHub (o do Governo do Amazonas não).
    {"nome": "Prefeitura de Manaus",
     "api": "https://www.manaus.am.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["cursos gratuitos", "qualificação profissional inscrições"], "local": "BR-AM", "regiao": "Amazonas",
     "cidade": "Manaus", "entidade": "Prefeitura de Manaus"},
    # Centro-Oeste (27/11/2026): o SENAI MS e o SENAI MT não têm lista de vagas gratuitas (o SENAI MS publica editais de
    # aprendizagem e de bolsistas; o SENAI MT, cursos pagos e o SER Família Capacita, num painel do Power BI). As vagas
    # gratuitas de parcerias (Energisa, Suzano, Funtrab) saem nas notícias dos dois sites, que abrem a partir do GitHub.
    {"nome": "SENAI MS – notícias", "pagina": "https://www.ms.senai.br/ultimas-noticias", "local": "BR-MS",
     "regiao": "Mato Grosso do Sul", "cidade": "", "entidade": "SENAI Mato Grosso do Sul",
     "incluir": r"gratuit|(?:vagas|inscri[çc][õo]es|matr[íi]culas).{0,60}(?:cursos?|qualifica)"},
    {"nome": "SENAI MT – notícias", "pagina": "https://www.senaimt.ind.br/noticias", "local": "BR-MT",
     "regiao": "Mato Grosso", "cidade": "", "entidade": "SENAI Mato Grosso",
     "incluir": r"gratuit|ser fam[íi]lia|(?:vagas|inscri[çc][õo]es|matr[íi]culas).{0,60}(?:cursos?|qualifica)", "buscas": ["https://senaimt.ind.br/noticias/pesquisa?qs=gratuito", "https://senaimt.ind.br/noticias/pesquisa?qs=cursos+gratuitos"]},
    {"nome": "Prefeitura de Porto Velho", "pagina": "https://www.portovelho.ro.gov.br/noticias", "local": "BR-RO",
     "regiao": "Rondônia", "cidade": "Porto Velho", "entidade": "Prefeitura de Porto Velho", "buscas": ["https://www.portovelho.ro.gov.br/noticias?busca=cursos+gratuitos", "https://www.portovelho.ro.gov.br/noticias?busca=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Prefeitura de Palmas", "pagina": "https://www.palmas.to.gov.br/core/noticias/", "local": "BR-TO",
     "regiao": "Tocantins", "cidade": "Palmas", "entidade": "Prefeitura de Palmas"},
    # Maranhão e Pernambuco (26/11/2026). IEMA (Instituto Estadual de Educação, Ciência e Tecnologia do Maranhão):
    # publica no seu site (WordPress; a API só abre com ?rest_route=) editais de cursos FIC e de qualificação nas
    # Unidades Vocacionais, várias vezes por ano (ex.: Editais 08, 09, 13 e 18/2026). O Edital 13/2026 é um edital GERAL
    # (vigente até 31/12/2026, prorrogável 6 meses): as vagas saem em «Editais Complementares de Oferta», preenchidas por
    # ordem de manifestação de interesse (item 4.5); daí a pesquisa «vocacional» e «edital complementar» no filtro (27/11).
    # Nenhum foi tratado à mão, daí
    # «primeira_leitura_cria». SEDEPE (Secretaria de Desenvolvimento Econômico de Pernambuco): notícias do Qualifica PE
    # (o portal do programa não abre a partir do GitHub; o site da SEDEPE abre).
    {"nome": "IEMA – editais de cursos FIC",
     "api": "https://iema.ma.gov.br/?rest_route=/wp/v2/posts&search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["formação inicial e continuada", "qualificação profissional", "vagas ociosas", "curso de libras", "vocacional"],
     "local": "BR-MA", "regiao": "Maranhão", "cidade": "",
     "entidade": "IEMA – Instituto Estadual de Educação, Ciência e Tecnologia do Maranhão",
     "incluir": r"forma[çc][ãa]o inicial e continuada|\bFICs?\b|qualifica[çc][ãa]o profissional|vagas ociosas|curso (?:b[áa]sico|intermedi[áa]rio)|edital complementar|unidade vocacional|iema idiomas",
     "primeira_leitura_cria": True},
    {"nome": "Governo de Pernambuco – SEDEPE (Qualifica PE)",
     "api": "https://www.sedepe.pe.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title",
     "pesquisas": ["qualifica pe", "cursos gratuitos"], "local": "BR-PE", "regiao": "Pernambuco", "cidade": "",
     "entidade": "Governo de Pernambuco – SEDEPE (Qualifica PE)",
     "incluir": r"qualifica pe|inscri[çc][õo]es.{0,60}cursos|cursos.{0,40}(?:gratuit|qualifica)"},
    # Catalogação de 29/11/2026 (pedido do responsável: «catalogar o máximo para depois automaticamente correr as rondas»):
    # 61 fontes oficiais procuradas estado a estado e testadas a partir do GitHub (sonda temporária, regra T8). As que
    # têm pesquisa por data (API do WordPress) criam já as notícias dos últimos 20 dias (regra T12); as páginas sem datas
    # só marcam como vistas na primeira leitura. Lista e resultado da sonda: HISTORICO.md, «Catalogação de fontes (29/11)».
    {"nome": "Governo de Goiás (portal goias.gov.br)", "local": "BR-GO", "regiao": "Goiás", "cidade": "", "entidade": "Governo de Goiás (portal goias.gov.br)", "api": "https://goias.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação", "inscrições abertas", "vagas"], "primeira_leitura_cria": True},
    {"nome": "Governo de Goiás – Secti (Colégios Tecnológicos/Cotec, Basileu França, Goiás pelo Mundo)", "local": "BR-GO", "regiao": "Goiás", "cidade": "", "entidade": "Governo de Goiás", "api": "https://goias.gov.br/inovacao/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["vagas", "cursos gratuitos", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Goiânia (inclui Sine Goiânia)", "local": "BR-GO", "regiao": "Goiás", "cidade": "Goiânia", "entidade": "Prefeitura de Goiânia (inclui Sine Goiânia)", "api": "https://www.goiania.go.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Aparecida de Goiânia", "local": "BR-GO", "regiao": "Goiás", "cidade": "Aparecida de Goiânia", "entidade": "Prefeitura de Aparecida de Goiânia", "api": "https://www.aparecida.go.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["qualificação", "cursos gratuitos", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Anápolis (inclui Sine Anápolis)", "local": "BR-GO", "regiao": "Goiás", "cidade": "Anápolis", "entidade": "Prefeitura de Anápolis (inclui Sine Anápolis)", "api": "https://www.anapolis.go.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["qualificação", "curso gratuito", "vagas"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Senador Canedo", "local": "BR-GO", "regiao": "Goiás", "cidade": "Senador Canedo", "entidade": "Prefeitura de Senador Canedo", "api": "https://www.senadorcanedo.go.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "Cidadão Tech", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Rio Verde", "local": "BR-GO", "regiao": "Goiás", "cidade": "Rio Verde", "entidade": "Prefeitura de Rio Verde", "api": "https://www.rioverde.go.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["qualificação", "Qualifica Rio Verde"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal de Mato Grosso (IFMT) – reitoria e campi", "local": "BR-MT", "regiao": "Mato Grosso", "cidade": "", "entidade": "Instituto Federal de Mato Grosso (IFMT) – reitoria e campi", "api": "https://ifmt.edu.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["inscrições", "cursos técnicos", "FIC", "qualificação"], "primeira_leitura_cria": True, "incluir": INCLUIR_EDITAIS},
    {"nome": "Prefeitura de Várzea Grande", "local": "BR-MT", "regiao": "Mato Grosso", "cidade": "Várzea Grande", "entidade": "Prefeitura de Várzea Grande", "pagina": "https://www.varzeagrande.mt.gov.br/todas-noticias"},
    {"nome": "Governo de Mato Grosso do Sul – Agência de Notícias", "local": "BR-MS", "regiao": "Mato Grosso do Sul", "cidade": "", "entidade": "Governo de Mato Grosso do Sul – Agência de Notícias", "api": "https://agenciadenoticias.ms.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação profissional", "Funtrab", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Campo Grande – CGNotícias", "local": "BR-MS", "regiao": "Mato Grosso do Sul", "cidade": "Campo Grande", "entidade": "Prefeitura de Campo Grande – CGNotícias", "api": "https://www.campogrande.ms.gov.br/cgnoticias/wp-json/wp/v2/sec-noticias?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["Funsat", "Sejuv", "cursos gratuitos", "qualificação", "inscrições abertas"]},  # 5/12/2026: a página inicial só mostra 4 notícias; as da Funsat (Escola Funsat, todos os meses) e da Sejuv saem pelo tipo «sec-noticias» da API. Mesmo nome: as notícias já vistas não voltam.
    {"nome": "Funtrab – Fundação do Trabalho de MS", "local": "BR-MS", "regiao": "Mato Grosso do Sul", "cidade": "", "entidade": "Funtrab – Fundação do Trabalho de MS", "api": "https://www.funtrab.ms.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação"], "primeira_leitura_cria": True},
    {"nome": "Secti ES – Secretaria de Ciência, Tecnologia, Inovação e Educação Profissional (Qualificar ES, CEETs)", "local": "BR-ES", "regiao": "Espírito Santo", "cidade": "", "entidade": "Secti ES", "pagina": "https://secti.es.gov.br/noticias", "buscas": ["https://secti.es.gov.br/search?Terms=cursos", "https://secti.es.gov.br/search?Terms=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Qualificar ES – editais presenciais 2026 (Secti)", "local": "BR-ES", "regiao": "Espírito Santo", "cidade": "", "entidade": "Qualificar ES – editais presenciais 2026 (Secti)", "pagina": "https://qualificar.es.gov.br/edital-2026-presencial", "incluir": "qualificar es|oferta.{0,40}presencial"},
    {"nome": "Senac Espírito Santo – cursos com gratuidade", "local": "BR-ES", "regiao": "Espírito Santo", "cidade": "", "entidade": "Senac Espírito Santo – cursos com gratuidade", "pagina": "https://www.es.senac.br/cursos?gratuidade=1"},
    {"nome": "Prefeitura de Linhares (Qualifica Linhares)", "local": "BR-ES", "regiao": "Espírito Santo", "cidade": "Linhares", "entidade": "Prefeitura de Linhares (Qualifica Linhares)", "api": "https://linhares.es.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["qualificação", "curso gratuito", "Qualifica Linhares", "EJA"], "primeira_leitura_cria": True},
    # 5/12/2026: nas fontes com «buscas», a página de notícias só mostrava as últimas (0 notícias de cursos em 30 dias); passa a ler-se a busca do próprio site
    {"nome": "Agência Brasília (GDF) – notícias", "local": "BR-DF", "regiao": "Distrito Federal", "cidade": "Brasília", "entidade": "Agência Brasília (GDF) – notícias", "pagina": "https://www.agenciabrasilia.df.gov.br/noticias", "buscas": ["https://www.agenciabrasilia.df.gov.br/busca?q=cursos+gratuitos", "https://www.agenciabrasilia.df.gov.br/busca?q=qualifica%C3%A7%C3%A3o+profissional"]},
    {"nome": "Instituto Federal de Minas Gerais (IFMG) – notícias", "local": "BR-MG", "regiao": "Minas Gerais", "cidade": "", "entidade": "Instituto Federal de Minas Gerais (IFMG) – notícias", "pagina": "https://www.ifmg.edu.br/portal/noticias", "incluir": INCLUIR_EDITAIS},
    {"nome": "Agência Minas (Governo de MG) – RSS", "local": "BR-MG", "regiao": "Minas Gerais", "cidade": "", "entidade": "Agência Minas (Governo de MG) – RSS", "pagina": "https://www.agenciaminas.mg.gov.br/rss"},
    {"nome": "Utramig – Fundação de Educação para o Trabalho de MG", "local": "BR-MG", "regiao": "Minas Gerais", "cidade": "Belo Horizonte", "entidade": "Utramig – Fundação de Educação para o Trabalho de MG", "api": "https://www.utramig.mg.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "Mulheres Mil", "inscrições", "processo seletivo"], "primeira_leitura_cria": True},
    {"nome": "FAETEC – Fundação de Apoio à Escola Técnica (RJ) – publicações", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "", "entidade": "FAETEC – Fundação de Apoio à Escola Técnica (RJ) – publicações", "pagina": "https://www.faetec.rj.gov.br/inicial-faetec/publicacoes/", "buscas": ["https://www.faetec.rj.gov.br/?s=cursos&feed=rss2", "https://www.faetec.rj.gov.br/?s=vagas&feed=rss2"]},
    {"nome": "Prefeitura de Niterói", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "Niterói", "entidade": "Prefeitura de Niterói", "api": "https://www.niteroi.rj.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["qualificação", "cursos gratuitos", "inscrições abertas"], "primeira_leitura_cria": True},
    {"nome": "Fundação Cecierj (Governo do RJ)", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "", "entidade": "Fundação Cecierj (Governo do RJ)", "api": "https://www.cecierj.edu.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação profissional", "pré-vestibular"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Nova Iguaçu", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "Nova Iguaçu", "entidade": "Prefeitura de Nova Iguaçu", "api": "https://www.novaiguacu.rj.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["qualificação", "curso", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Centro Paula Souza (Etecs e Fatecs)", "local": "BR-SP", "regiao": "São Paulo", "cidade": "", "entidade": "Centro Paula Souza (Etecs e Fatecs)", "api": "https://www.cps.sp.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação", "Novotec", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Agência SP (Governo do Estado de São Paulo)", "local": "BR-SP", "regiao": "São Paulo", "cidade": "", "entidade": "Agência SP (Governo do Estado de São Paulo)", "api": "https://www.agenciasp.sp.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação", "inscrições abertas"], "primeira_leitura_cria": True},
    # 2/12/2026 (cobertura da Grande SP e da Baixada, pedido do responsável): portais WordPress que abrem a partir do GitHub
    # 2/12/2026 (cobertura de Grande SP, RJ, MG e Sul): listas de notícias em HTML que abrem a partir do GitHub (sonda de 2/12)
    {"nome": "Prefeitura de Ananindeua – Ananews (agência de notícias)", "pagina": "https://ananews.com.br/", "local": "BR-PA", "regiao": "Pará", "cidade": "Ananindeua", "entidade": "Prefeitura de Ananindeua"},
    {"nome": "Prefeitura de Porto Alegre – notícias", "pagina": "https://prefeitura.poa.br/noticias", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Porto Alegre", "entidade": "Prefeitura de Porto Alegre"},
    {"nome": "Governo do Rio Grande do Sul – últimas notícias (RS Qualificação Recomeçar, Carretas do Saber)", "pagina": "https://www.estado.rs.gov.br/ultimas-noticias", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "", "entidade": "Governo do Estado do Rio Grande do Sul"},
    {"nome": "FGTAS – Fundação Gaúcha do Trabalho e Ação Social (Governo do RS) – notícias", "pagina": "https://fgtas.rs.gov.br/noticias", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "", "entidade": "FGTAS – Fundação Gaúcha do Trabalho e Ação Social (Governo do RS)"},
    {"nome": "Prefeitura de Pelotas – notícias", "pagina": "https://www.pelotas.com.br/noticias", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Pelotas", "entidade": "Prefeitura de Pelotas", "buscas": ["https://www.pelotas.com.br/listar-noticias?pesquisa=cursos", "https://www.pelotas.com.br/listar-noticias?pesquisa=qualifica%C3%A7%C3%A3o", "https://www.pelotas.com.br/listar-noticias"]},
    {"nome": "Agência Estadual de Notícias do Paraná (AEN)", "pagina": "https://www.parana.pr.gov.br/aen/noticias", "local": "BR-PR", "regiao": "Paraná", "cidade": "", "entidade": "Governo do Paraná"},
    {"nome": "Prefeitura de Belo Horizonte – notícias", "pagina": "https://prefeitura.pbh.gov.br/noticias", "local": "BR-MG", "regiao": "Minas Gerais", "cidade": "Belo Horizonte", "entidade": "Prefeitura de Belo Horizonte", "buscas": ["https://prefeitura.pbh.gov.br/noticias?combine_noticias=curso+gratuito", "https://prefeitura.pbh.gov.br/noticias?combine_noticias=qualifica%C3%A7%C3%A3o+profissional", "https://prefeitura.pbh.gov.br/noticias?combine_noticias=inscri%C3%A7%C3%B5es+cursos"]},
    {"nome": "Prefeitura de Contagem – notícias", "pagina": "https://portal.contagem.mg.gov.br/portal/noticias", "local": "BR-MG", "regiao": "Minas Gerais", "cidade": "Contagem", "entidade": "Prefeitura de Contagem"},
    {"nome": "Prefeitura de Montes Claros – notícias", "pagina": "https://portal.montesclaros.mg.gov.br/noticias", "local": "BR-MG", "regiao": "Minas Gerais", "cidade": "Montes Claros", "entidade": "Prefeitura de Montes Claros"},
    {"nome": "Prefeitura de São João de Meriti – notícias", "pagina": "https://meriti.rj.gov.br/noticias/", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "São João de Meriti", "entidade": "Prefeitura de São João de Meriti", "buscas": ["https://meriti.rj.gov.br/inicio/?s=cursos&feed=rss2", "https://meriti.rj.gov.br/inicio/?s=qualifica%C3%A7%C3%A3o&feed=rss2"]},
    {"nome": "Prefeitura de Mauá – notícias", "pagina": "https://www.maua.sp.gov.br/noticias", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Mauá", "entidade": "Prefeitura de Mauá"},
    {"nome": "Prefeitura de Mogi das Cruzes – notícias", "pagina": "https://www.mogidascruzes.sp.gov.br/noticias", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Mogi das Cruzes", "entidade": "Prefeitura de Mogi das Cruzes"},
    {"nome": "Prefeitura de São José dos Campos – notícias", "pagina": "https://www.sjc.sp.gov.br/noticias/", "local": "BR-SP", "regiao": "São Paulo", "cidade": "São José dos Campos", "entidade": "Prefeitura de São José dos Campos", "buscas": ["https://www.sjc.sp.gov.br/noticias/?pesquisa=cursos", "https://www.sjc.sp.gov.br/noticias/?pesquisa=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Prefeitura de Porto Alegre – tema «qualificação profissional»", "pagina": "https://prefeitura.poa.br/taxonomy/term/4231", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Porto Alegre", "entidade": "Prefeitura de Porto Alegre (Sine Municipal)"},
    # tarefa 9 de 18/12/2026: os temas «cursos gratuitos» e «Espaço de Oportunidades» (Sine Municipal) do portal da Prefeitura
    {"nome": "Prefeitura de Porto Alegre – tema «cursos gratuitos»", "pagina": "https://prefeitura.poa.br/taxonomy/term/5532", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Porto Alegre", "entidade": "Prefeitura de Porto Alegre"},
    {"nome": "Prefeitura de Porto Alegre – tema «Espaço de Oportunidades»", "pagina": "https://prefeitura.poa.br/taxonomy/term/12373", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Porto Alegre", "entidade": "Prefeitura de Porto Alegre (Sine Municipal)"},
    {"nome": "Prefeitura de Cotia", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Cotia", "entidade": "Prefeitura de Cotia", "api": "https://www.cotia.sp.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Queimados", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "Queimados", "entidade": "Prefeitura de Queimados", "api": "https://www.queimados.rj.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições"], "primeira_leitura_cria": True},
    # 2/12/2026 (tarde): sonda pelo GitHub de mais 40 portais das cidades com pouca cobertura (Osasco, Niterói, Nova Iguaçu e Canoas já estavam acima).
    # 2/12/2026 (noite): sonda de 25 portais do Nordeste; abrem a API do WordPress a partir do GitHub:
    {"nome": "Prefeitura de Campina Grande", "local": "BR-PB", "regiao": "Paraíba", "cidade": "Campina Grande", "entidade": "Prefeitura de Campina Grande", "api": "https://campinagrande.pb.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura do Paulista", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "Paulista", "entidade": "Prefeitura do Paulista", "api": "https://www.paulista.pe.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Salvador (portal salvador.ba.gov.br)", "local": "BR-BA", "regiao": "Bahia", "cidade": "Salvador", "entidade": "Prefeitura de Salvador", "api": "https://www.salvador.ba.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação", "capacitação"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Suzano", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Suzano", "entidade": "Prefeitura de Suzano", "api": "https://www.suzano.sp.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Fundo Social de São Paulo – página inicial (Escolas de Qualificação Profissional, Caminho da Capacitação)", "pagina": "https://www.fundosocial.sp.gov.br/", "local": "BR-SP", "regiao": "São Paulo", "cidade": "", "entidade": "Fundo Social de São Paulo (Governo do Estado)"},
    {"nome": "Prefeitura de São Vicente – notícias", "pagina": "https://www.saovicente.sp.gov.br/noticias", "local": "BR-SP", "regiao": "São Paulo", "cidade": "São Vicente", "entidade": "Prefeitura de São Vicente", "buscas": ["https://www.saovicente.sp.gov.br/@@search?SearchableText=cursos&sort_on=Date&sort_order=reverse", "https://www.saovicente.sp.gov.br/@@search?SearchableText=qualifica%C3%A7%C3%A3o&sort_on=Date&sort_order=reverse"]},
    {"nome": "Prefeitura de Osasco", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Osasco", "entidade": "Prefeitura de Osasco", "api": "https://www.osasco.sp.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "EJA", "qualificação", "inscrições"], "primeira_leitura_cria": True},
    {"nome": "Secretaria de Estado da Educação do Maranhão (Seduc-MA)", "local": "BR-MA", "regiao": "Maranhão", "cidade": "", "entidade": "Secretaria de Estado da Educação do Maranhão (Seduc-MA)", "api": "https://www.educacao.ma.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação profissional", "Maranhão Profissionalizado", "Qualifica Maranhão"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura Municipal de Imperatriz", "local": "BR-MA", "regiao": "Maranhão", "cidade": "Imperatriz", "entidade": "Prefeitura Municipal de Imperatriz", "pagina": "https://www.imperatriz.ma.gov.br/noticias"},
    {"nome": "Secretaria da Assistência Social, Trabalho e Direitos Humanos do Piauí (SASC)", "local": "BR-PI", "regiao": "Piauí", "cidade": "", "entidade": "Secretaria da Assistência Social, Trabalho e Direitos Humanos do Piauí (SASC)", "api": "https://portal.pi.gov.br/sasc/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições", "capacitação"], "primeira_leitura_cria": True},
    {"nome": "Secretaria da Ciência, Tecnologia e Educação Superior do Ceará (Secitece)", "local": "BR-CE", "regiao": "Ceará", "cidade": "", "entidade": "Secretaria da Ciência, Tecnologia e Educação Superior do Ceará (Secitece)", "api": "https://www.sct.ce.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "vagas", "inscrições", "UTD"], "primeira_leitura_cria": True},
    {"nome": "SESI Rio Grande do Norte (Sistema FIERN)", "local": "BR-RN", "regiao": "Rio Grande do Norte", "cidade": "Natal", "entidade": "SESI Rio Grande do Norte (Sistema FIERN)", "api": "https://www.rn.sesi.org.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["EJA", "Nova EJA", "matrículas", "gratuito"], "primeira_leitura_cria": True},
    {"nome": "IFPB – Portal do Estudante (processo seletivo EJA-EPT/PROEJA)", "local": "BR-PB", "regiao": "Paraíba", "cidade": "", "entidade": "IFPB – Portal do Estudante (processo seletivo EJA-EPT/PROEJA)", "pagina": "https://estudante.ifpb.edu.br/processoseletivo/processo/7/", "incluir": INCLUIR_EDITAIS},
    {"nome": "SENAI Paraíba (FIEPB) – notícias", "local": "BR-PB", "regiao": "Paraíba", "cidade": "João Pessoa", "entidade": "SENAI Paraíba (FIEPB) – notícias", "pagina": "https://www.fiepb.com.br/senai/noticias"},
    {"nome": "Secretaria de Educação de Pernambuco (SEE-PE) – inclui Escolas Técnicas Estaduais (ETEs) e EJA", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "", "entidade": "Secretaria de Educação de Pernambuco (SEE-PE)", "api": "https://portal.educacao.pe.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "cursos técnicos", "inscrições", "EJA"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal de Pernambuco (IFPE) – reitoria e campi", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "", "entidade": "Instituto Federal de Pernambuco (IFPE) – reitoria e campi", "api": "https://portal.ifpe.edu.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["curso gratuito", "cursos gratuitos", "qualificação profissional", "FIC"], "primeira_leitura_cria": True, "incluir": INCLUIR_EDITAIS},
    {"nome": "Prefeitura de Arapiraca", "local": "BR-AL", "regiao": "Alagoas", "cidade": "Arapiraca", "entidade": "Prefeitura de Arapiraca", "api": "https://web.arapiraca.al.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["profissionalizantes", "cursos gratuitos", "qualificação", "inscrições abertas"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal de Alagoas (IFAL) – Pró-Reitoria de Extensão, editais 2026", "local": "BR-AL", "regiao": "Alagoas", "cidade": "", "entidade": "Instituto Federal de Alagoas (IFAL)", "pagina": "https://www2.ifal.edu.br/o-ifal/extensao/editais/editais-2026", "incluir": INCLUIR_EDITAIS},
    {"nome": "Prefeitura de Nossa Senhora do Socorro", "local": "BR-SE", "regiao": "Sergipe", "cidade": "Nossa Senhora do Socorro", "entidade": "Prefeitura de Nossa Senhora do Socorro", "pagina": "https://socorro.se.gov.br/noticias", "buscas": ["https://socorro.se.gov.br/search/node?keys=cursos", "https://socorro.se.gov.br/search/node?keys=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Secretaria da Educação da Bahia (SEC-BA) – educação profissional, Pronatec e EJA", "local": "BR-BA", "regiao": "Bahia", "cidade": "", "entidade": "Secretaria da Educação da Bahia (SEC-BA)", "pagina": "https://www.ba.gov.br/educacao/noticias?title=cursos", "incluir": INCLUIR_EDITAIS},
    {"nome": "Secretaria do Trabalho, Emprego, Renda e Esporte da Bahia (SETRE) – SineBahia, Qualifica Bahia, Funtrad", "local": "BR-BA", "regiao": "Bahia", "cidade": "", "entidade": "Secretaria do Trabalho, Emprego, Renda e Esporte da Bahia (SETRE)", "pagina": "https://www.ba.gov.br/trabalho/noticias?title=qualifica"},
    {"nome": "Governo do Estado do Acre – Agência de Notícias do Acre", "local": "BR-AC", "regiao": "Acre", "cidade": "Rio Branco", "entidade": "Governo do Estado do Acre – Agência de Notícias do Acre", "api": "https://agencia.ac.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "inscrições cursos", "qualificação profissional", "Mulheres Mil"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura Municipal de Rio Branco", "local": "BR-AC", "regiao": "Acre", "cidade": "Rio Branco", "entidade": "Prefeitura Municipal de Rio Branco", "api": "https://www.riobranco.ac.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "inscrições cursos", "qualificação", "capacitação"], "primeira_leitura_cria": True},
    {"nome": "Câmara Municipal de Manaus – Escola do Legislativo", "local": "BR-AM", "regiao": "Amazonas", "cidade": "Manaus", "entidade": "Câmara Municipal de Manaus – Escola do Legislativo", "api": "https://www.cmm.am.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["curso gratuito", "Escola do Legislativo", "qualificação profissional"], "primeira_leitura_cria": True},
    {"nome": "Prefeitura Municipal de Macapá – Agência de Notícias", "local": "BR-AP", "regiao": "Amapá", "cidade": "Macapá", "entidade": "Prefeitura Municipal de Macapá – Agência de Notícias", "api": "https://agencia.macapa.ap.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "Macapá Mais Qualificada", "inscrições cursos", "profissionalizantes"], "primeira_leitura_cria": True},
    {"nome": "Governo do Pará – Agência Pará (editoria Trabalho, Emprego e Renda)", "local": "BR-PA", "regiao": "Pará", "cidade": "Belém", "entidade": "Governo do Pará – Agência Pará (editoria Trabalho, Emprego e Renda)", "pagina": "https://www.agenciapara.com.br/noticias?a=33", "buscas": ["https://www.agenciapara.com.br/noticias?q=cursos+gratuitos", "https://www.agenciapara.com.br/noticias?q=qualifica%C3%A7%C3%A3o+profissional"]},
    {"nome": "Prefeitura Municipal de Parauapebas", "local": "BR-PA", "regiao": "Pará", "cidade": "Parauapebas", "entidade": "Prefeitura Municipal de Parauapebas", "api": "https://parauapebas.pa.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["inscrições", "cursos gratuitos", "cursos profissionalizantes", "Educação de Jovens e Adultos"], "primeira_leitura_cria": True},
    {"nome": "Senar Pará (Sistema FAEPA) – notícias", "local": "BR-PA", "regiao": "Pará", "cidade": "Belém", "entidade": "Senar Pará (Sistema FAEPA) – notícias", "api": "https://sistemafaepa.com.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["inscrições", "cursos gratuitos", "processo seletivo", "Senar"], "primeira_leitura_cria": True},
    {"nome": "Senac Rondônia", "local": "BR-RO", "regiao": "Rondônia", "cidade": "Porto Velho", "entidade": "Senac Rondônia", "api": "https://www.ro.senac.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["edital de seleção", "PSG", "vagas gratuitas", "cursos gratuitos", "qualificação profissional", "oferta de curso"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal de Roraima (IFRR) – Seletivos e Editais", "local": "BR-RR", "regiao": "Roraima", "cidade": "Boa Vista", "entidade": "Instituto Federal de Roraima (IFRR) – Seletivos e Editais", "pagina": "https://www.ifrr.edu.br/seletivos/", "incluir": INCLUIR_EDITAIS},
    {"nome": "Setrabes – Secretaria do Trabalho e Bem-Estar Social de Roraima", "local": "BR-RR", "regiao": "Roraima", "cidade": "Boa Vista", "entidade": "Setrabes – Secretaria do Trabalho e Bem-Estar Social de Roraima", "api": "https://setrabes.rr.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "profissionalize", "turmas abertas", "qualificação"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal do Tocantins (IFTO) – notícias (RSS)", "local": "BR-TO", "regiao": "Tocantins", "cidade": "Palmas", "entidade": "Instituto Federal do Tocantins (IFTO) – notícias (RSS)", "pagina": "https://www.ifto.edu.br/noticias/ultimas-noticias/RSS", "incluir": INCLUIR_EDITAIS},
    {"nome": "Instituto Federal do Tocantins (IFTO) – editais em aberto", "local": "BR-TO", "regiao": "Tocantins", "cidade": "Palmas", "entidade": "Instituto Federal do Tocantins (IFTO) – editais em aberto", "pagina": "https://www.ifto.edu.br/editais/em-aberto", "incluir": INCLUIR_EDITAIS},
    {"nome": "Prefeitura Municipal de Gurupi", "local": "BR-TO", "regiao": "Tocantins", "cidade": "Gurupi", "entidade": "Prefeitura Municipal de Gurupi", "api": "https://gurupi.to.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação profissional", "Espaço 4.0", "inscrições cursos"], "primeira_leitura_cria": True},
    {"nome": "Secretaria de Estado da Educação de Santa Catarina (SED)", "local": "BR-SC", "regiao": "Santa Catarina", "cidade": "", "entidade": "Secretaria de Estado da Educação de Santa Catarina (SED)", "api": "https://www.sed.sc.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos técnicos", "inscrições", "EJA", "CEJA"], "primeira_leitura_cria": True},
    {"nome": "Secretaria de Estado da Ciência, Tecnologia e Inovação de SC (SCTI) – programa SCTEC", "local": "BR-SC", "regiao": "Santa Catarina", "cidade": "", "entidade": "Secretaria de Estado da Ciência, Tecnologia e Inovação de SC (SCTI)", "api": "https://www.scti.sc.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["SCTEC", "inscrições", "cursos gratuitos", "qualificação"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal de Santa Catarina (IFSC) – Editais com inscrições abertas", "local": "BR-SC", "regiao": "Santa Catarina", "cidade": "", "entidade": "Instituto Federal de Santa Catarina (IFSC)", "pagina": "https://www.ifsc.edu.br/editais-com-inscricoes-abertas", "incluir": INCLUIR_EDITAIS},
    {"nome": "Prefeitura Municipal de Joinville", "local": "BR-SC", "regiao": "Santa Catarina", "cidade": "Joinville", "entidade": "Prefeitura Municipal de Joinville", "api": "https://www.joinville.sc.gov.br/?rest_route=/wp/v2/noticia&search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "qualificação", "inscrições abertas", "capacitação"], "primeira_leitura_cria": True},
    {"nome": "Instituto Federal do Rio Grande do Sul (IFRS) – portal da Reitoria", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "", "entidade": "Instituto Federal do Rio Grande do Sul (IFRS) – portal da Reitoria", "api": "https://ifrs.edu.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "FIC", "Proeja", "EJA"], "primeira_leitura_cria": True, "incluir": INCLUIR_EDITAIS},
    # 9/12/2026: Porto Alegre sem nenhum curso presencial no site (o responsável não achou a cidade na lista); os câmpus
    # de Porto Alegre têm site próprio (WordPress), e o portal da Reitoria não traz os cursos de extensão deles.
    {"nome": "IFRS Campus Porto Alegre", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Porto Alegre", "entidade": "Instituto Federal do Rio Grande do Sul (IFRS) – Campus Porto Alegre", "api": "https://poa.ifrs.edu.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["curso de extensão", "FIC", "cursos gratuitos", "inscrições"], "primeira_leitura_cria": True, "incluir": INCLUIR_EDITAIS},
    {"nome": "IFRS Campus Restinga (Porto Alegre)", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Porto Alegre", "entidade": "Instituto Federal do Rio Grande do Sul (IFRS) – Campus Restinga", "api": "https://ifrs.edu.br/restinga/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["curso de extensão", "FIC", "cursos gratuitos", "Proeja"], "primeira_leitura_cria": True, "incluir": INCLUIR_EDITAIS},
    {"nome": "Prefeitura Municipal de Canoas", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "Canoas", "entidade": "Prefeitura Municipal de Canoas", "api": "https://www.canoas.rs.gov.br/?rest_route=/wp/v2/noticias&search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos gratuitos", "qualificação profissional", "inscrições", "RS Qualificação Recomeçar"], "primeira_leitura_cria": True},
    # 9/12/2026, rodada das capitais sem curso presencial (pedido do responsável): Aracaju, Rio Branco.
    # Fundat (Fundação Municipal de Formação para o Trabalho de Aracaju): o site da Prefeitura é uma aplicação que lê as
    # notícias de uma API JSON própria (não WordPress); o link público é /noticias/<id>/<slug> (rotas do site, 9/12/2026).
    {"nome": "Prefeitura de Aracaju – Fundat (qualificação profissional)", "local": "BR-SE", "regiao": "Sergipe", "cidade": "Aracaju", "entidade": "Prefeitura de Aracaju – Fundat", "api": "https://www.aracaju.se.gov.br/api/v1/news/entity/FUNDAT?per_page=30", "pesquisas": [""], "json": {"lista": "data", "data": "published_at", "titulo": "title", "link": "https://www.aracaju.se.gov.br/noticias/{id}/{slug}"}, "primeira_leitura_cria": True},
    {"nome": "Instituto Federal de Sergipe (IFS) – últimas notícias", "local": "BR-SE", "regiao": "Sergipe", "cidade": "", "entidade": "Instituto Federal de Sergipe (IFS)", "pagina": "https://www.ifs.edu.br/ultimas-noticias?format=feed&type=rss", "incluir": INCLUIR_EDITAIS, "primeira_leitura_cria": True},
    {"nome": "Ieptec/Dom Moacyr – Instituto Estadual de Educação Profissional e Tecnológica do Acre", "local": "BR-AC", "regiao": "Acre", "cidade": "Rio Branco", "entidade": "Ieptec/Dom Moacyr (Governo do Acre)", "api": "https://ieptec.ac.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "FIC", "qualificação", "inscrições", "Mulheres Mil"], "primeira_leitura_cria": True},
    # Sesc (9/12/2026, pedido do responsável): os regionais que abrem a partir do GitHub (sonda de 9/12); Sesc BA e AP só
    # no navegador (página feita em JavaScript), Sesc RO parado desde 2024, Sesc CE só com páginas fixas, Sesc PI sem site achado
    {"nome": "Sesc Rio Grande do Norte – notícias (PCG)", "local": "BR-RN", "regiao": "Rio Grande do Norte", "cidade": "", "entidade": "Sesc Rio Grande do Norte", "api": "https://sescrn.com.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "gratuidade", "PCG", "inscrições"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Paraíba – notícias (PCG)", "local": "BR-PB", "regiao": "Paraíba", "cidade": "", "entidade": "Sesc Paraíba", "pagina": "https://www.sescpb.com.br/noticias/", "buscas": ["https://www.sescpb.com.br/feed/", "https://www.sescpb.com.br/?s=cursos&orderby=date&feed=rss2", "https://www.sescpb.com.br/?s=PCG&orderby=date&feed=rss2", "https://www.sescpb.com.br/?s=gratuitas&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Pernambuco – notícias (PCG)", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "", "entidade": "Sesc Pernambuco", "pagina": "https://www.sescpe.org.br/noticias/", "buscas": ["https://www.sescpe.org.br/feed/", "https://www.sescpe.org.br/?s=cursos&orderby=date&feed=rss2", "https://www.sescpe.org.br/?s=PCG&orderby=date&feed=rss2", "https://www.sescpe.org.br/?s=gratuitas&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Sergipe – notícias (PCG)", "local": "BR-SE", "regiao": "Sergipe", "cidade": "", "entidade": "Sesc Sergipe", "pagina": "https://www.sesc-se.com.br/noticias/", "buscas": ["https://www.sesc-se.com.br/feed/", "https://www.sesc-se.com.br/?s=cursos&orderby=date&feed=rss2", "https://www.sesc-se.com.br/?s=PCG&orderby=date&feed=rss2", "https://www.sesc-se.com.br/?s=gratuitas&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Alagoas – notícias e editais (PCG)", "local": "BR-AL", "regiao": "Alagoas", "cidade": "", "entidade": "Sesc Alagoas", "pagina": "https://www.sescalagoas.com.br/", "buscas": ["https://www.sescalagoas.com.br/admin/feed/", "https://www.sescalagoas.com.br/admin/?s=cursos&orderby=date&feed=rss2", "https://www.sescalagoas.com.br/admin/?s=PCG&orderby=date&feed=rss2", "https://www.sescalagoas.com.br/admin/?s=gratuitas&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Roraima – notícias (PCG)", "local": "BR-RR", "regiao": "Roraima", "cidade": "", "entidade": "Sesc Roraima", "pagina": "https://www.sescrr.com.br/noticias/", "buscas": ["https://www.sescrr.com.br/feed/", "https://www.sescrr.com.br/?s=cursos&orderby=date&feed=rss2", "https://www.sescrr.com.br/?s=PCG&orderby=date&feed=rss2", "https://www.sescrr.com.br/?s=gratuitas&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Amazonas – notícias (PCG)", "local": "BR-AM", "regiao": "Amazonas", "cidade": "", "entidade": "Sesc Amazonas", "pagina": "https://www.sesc-am.com.br/", "buscas": ["https://www.sesc-am.com.br/feed/", "https://www.sesc-am.com.br/?s=cursos&orderby=date&feed=rss2", "https://www.sesc-am.com.br/?s=PCG&orderby=date&feed=rss2", "https://www.sesc-am.com.br/?s=gratuitas&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Tocantins – notícias", "local": "BR-TO", "regiao": "Tocantins", "cidade": "", "entidade": "Sesc Tocantins", "pagina": "https://www.sescto.com.br/noticias", "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Acre – página inicial", "local": "BR-AC", "regiao": "Acre", "cidade": "", "entidade": "Sesc Acre", "pagina": "https://sescacre.com.br/", "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Maranhão – página inicial", "local": "BR-MA", "regiao": "Maranhão", "cidade": "", "entidade": "Sesc Maranhão", "pagina": "https://www.sescma.com.br/", "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Sesc Pará – página inicial", "local": "BR-PA", "regiao": "Pará", "cidade": "", "entidade": "Sesc Pará", "pagina": "https://www.sesc-pa.com.br/", "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    # fontes da catalogação de 29/11/2026 ligadas a 9/12/2026 (sonda a partir do GitHub). IFCE (processos FIC), Mossoró,
    # Araguaína e SENAI TO abriram mas sem títulos de notícias no HTML; IFSertãoPE recusa o leitor (verificação contra robôs)
    {"nome": "Instituto Federal de Brasília (IFB) – Estude no IFB, notícias", "local": "BR-DF", "regiao": "Distrito Federal", "cidade": "Brasília", "entidade": "Instituto Federal de Brasília (IFB)", "pagina": "https://www.ifb.edu.br/estude-no-ifb/noticias", "incluir": r"^(?!.*(?:resultado|comunicado|convoca|suspens|homologa)).*(?:" + INCLUIR_EDITAIS + r"|vagas abertas|processo seletivo|inscri[çc][õo]es)", "primeira_leitura_cria": True},
    {"nome": "Sesc Nacional – notícias (Sesc EAD EJA)", "local": "BR", "regiao": "Brasil", "cidade": "", "entidade": "Sesc (Departamento Nacional)", "pagina": "https://www.sesc.com.br/", "buscas": ["https://www.sesc.com.br/feed/", "https://www.sesc.com.br/?s=EJA&orderby=date&feed=rss2", "https://www.sesc.com.br/?s=PCG&orderby=date&feed=rss2", "https://www.sesc.com.br/?s=cursos&orderby=date&feed=rss2"], "incluir": INCLUIR_SESC, "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Feira de Santana – notícias (RSS)", "local": "BR-BA", "regiao": "Bahia", "cidade": "Feira de Santana", "entidade": "Prefeitura de Feira de Santana", "pagina": "https://www.feiradesantana.ba.gov.br/feed/", "primeira_leitura_cria": True},
    {"nome": "Instituto Federal Farroupilha (IFFar)", "local": "BR-RS", "regiao": "Rio Grande do Sul", "cidade": "", "entidade": "Instituto Federal Farroupilha (IFFar)", "pagina": "https://www.iffarroupilha.edu.br/noticias-iffarroupilha?format=feed", "incluir": INCLUIR_EDITAIS},
    # Cidades grandes com menos de 3 cursos presenciais (regra T27; sonda a partir do GitHub, 4/12/2026). Páginas de
    # notícias que o GitHub abre, com uma notícia por link; a primeira leitura só marca como vistas.
    {"nome": "Prefeitura de Jundiaí – pesquisa «cursos gratuitos»", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Jundiaí", "entidade": "Prefeitura de Jundiaí (Fundo Social, Centro de Línguas, Jornada Empreendedora)", "pagina": "https://jundiai.sp.gov.br/?s=cursos+gratuitos"},
    {"nome": "Prefeitura de Belford Roxo", "local": "BR-RJ", "regiao": "Rio de Janeiro", "cidade": "Belford Roxo", "entidade": "Prefeitura de Belford Roxo", "api": "https://prefeituradebelfordroxo.rj.gov.br/wp-json/wp/v2/posts?search={q}&per_page=20&_fields=date,link,title", "pesquisas": ["cursos", "oficinas gratuitas", "inscrições"], "incluir": r"gratuit|cursos?\s+de\s+gera[çc][ãa]o\s+de\s+renda|(?:abre|inscri[çc][õo]es|vagas|polo).{0,60}cursos?", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Cuiabá – notícias", "local": "BR-MT", "regiao": "Mato Grosso", "cidade": "Cuiabá", "entidade": "Prefeitura de Cuiabá", "pagina": "https://www.cuiaba.mt.gov.br/noticias", "buscas": ["https://www.cuiaba.mt.gov.br/busca/noticias?s=cursos", "https://www.cuiaba.mt.gov.br/busca/noticias?s=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Prefeitura de Olinda – notícias", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "Olinda", "entidade": "Prefeitura de Olinda", "pagina": "https://olinda.pe.gov.br/noticias", "buscas": ["https://olinda.pe.gov.br/noticias?q=cursos", "https://olinda.pe.gov.br/noticias?q=qualifica%C3%A7%C3%A3o"]},
    {"nome": "Prefeitura de Carapicuíba – notícias", "local": "BR-SP", "regiao": "São Paulo", "cidade": "Carapicuíba", "entidade": "Prefeitura de Carapicuíba", "pagina": "https://www.carapicuiba.sp.gov.br/portal/noticias"},
    {"nome": "Prefeitura de Blumenau – notícias", "local": "BR-SC", "regiao": "Santa Catarina", "cidade": "Blumenau", "entidade": "Prefeitura de Blumenau", "pagina": "https://www.blumenau.sc.gov.br/eficiente/sites/blumenau/secao/noticias", "buscas": ["https://www.blumenau.sc.gov.br/secao/noticias?query=cursos", "https://www.blumenau.sc.gov.br/secao/noticias?query=qualifica%C3%A7%C3%A3o", "https://www.blumenau.sc.gov.br/secao/noticias?tags=qualifica%C3%A7%C3%A3o+profissional"]},
    {"nome": "Prefeitura de Juazeiro do Norte – notícias", "local": "BR-CE", "regiao": "Ceará", "cidade": "Juazeiro do Norte", "entidade": "Prefeitura de Juazeiro do Norte", "pagina": "https://www.juazeirodonorte.ce.gov.br/informa.php"},
    {"nome": "Prefeitura de Caucaia – notícias", "local": "BR-CE", "regiao": "Ceará", "cidade": "Caucaia", "entidade": "Prefeitura de Caucaia", "pagina": "https://www.caucaia.ce.gov.br/informa.php"},
    # Rodada de Pernambuco, Bahia e Maranhão (pedido do responsável, 9/12/2026: «faz tudo»; sonda a partir do GitHub)
    {"nome": "Prefeitura de Garanhuns – notícias (RSS)", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "Garanhuns", "entidade": "Prefeitura de Garanhuns", "pagina": "https://garanhuns.pe.gov.br/feed/", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Camaragibe – notícias (RSS)", "local": "BR-PE", "regiao": "Pernambuco", "cidade": "Camaragibe", "entidade": "Prefeitura de Camaragibe", "pagina": "https://www.camaragibe.pe.gov.br/feed/", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Vitória da Conquista – notícias (RSS)", "local": "BR-BA", "regiao": "Bahia", "cidade": "Vitória da Conquista", "entidade": "Prefeitura de Vitória da Conquista", "pagina": "https://www.pmvc.ba.gov.br/feed/", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Lauro de Freitas – notícias", "local": "BR-BA", "regiao": "Bahia", "cidade": "Lauro de Freitas", "entidade": "Prefeitura de Lauro de Freitas", "pagina": "https://www.laurodefreitas.ba.gov.br/", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Itabuna – notícias", "local": "BR-BA", "regiao": "Bahia", "cidade": "Itabuna", "entidade": "Prefeitura de Itabuna", "pagina": "https://www.itabuna.ba.gov.br/", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Timon – notícias (RSS)", "local": "BR-MA", "regiao": "Maranhão", "cidade": "Timon", "entidade": "Prefeitura de Timon", "pagina": "https://timon.ma.gov.br/feed/", "primeira_leitura_cria": True},
    {"nome": "Prefeitura de Caxias – notícias (RSS)", "local": "BR-MA", "regiao": "Maranhão", "cidade": "Caxias", "entidade": "Prefeitura de Caxias", "pagina": "https://www.caxias.ma.gov.br/feed/", "primeira_leitura_cria": True},
]

INCLUIR = re.compile(r"cursos?\s+(?:\w+\s+){0,2}(?:gratuit|de\s+qualifica|profissionaliz|de\s+capacita)|"
                     r"vagas\s+(?:gratuitas\s+)?(?:em|para|de)\s+(?:\w+\s+)?cursos|qualifica[çc][ãa]o\s+profissional|"
                     r"inscri[çc][õo]es\s+(?:abertas\s+)?para\s+(?:os\s+)?cursos|oficinas?\s+gratuit|"
                     r"(?:workshops?|minicursos?|treinamentos?)\s+(?:\w+\s+){0,2}gratuit|"
                     r"inscri[çc][õo]es\s+(?:abertas\s+)?para\s+(?:as?\s+|os?\s+)?(?:oficinas?|workshops?|minicursos?)|"
                     # 5/12/2026 (sonda nas fontes por API): verbo de oferta perto de curso/oficina/workshop — «Prefeitura
                     # inicia curso de unhas em gel…», «oferece 45 vagas para curso de banho e tosa», «abre inscrições
                     # para duas novas turmas de Oficina de Panetone»; as exclusões (servidores, formaturas…) continuam
                     r"(?:abre|abrem|oferece|oferecem|oferta|ofertam|inicia|iniciam|promove|promovem|inscreve|inscrevem|"
                     r"inscrever|inscri[çc][õo]es|vagas|matr[íi]culas)\b[^.]{0,60}?\b(?:cursos?|oficinas?|workshops?|minicursos?)\b", re.I)
EXCLUIR = re.compile(r"servidor|gestor|conselheir|professor|concurso|seletivo\s+para\s+contrat|"
                     r"capacita\s+(?:profissionais|equipes|t[ée]cnicos)|entrega\s+(?:de\s+)?certificad|formatura|"
                     r"certifica\s+(?:mais\s+de\s+)?\d|entregam|entregaram|\d+\s+certificados|encerra|"
                     r"gradua[çc][ãa]o|p[óo]s-gradua|especializa[çc][ãa]o|mestrado|doutorado|\benem\b|vestibular|"
                     r"gest[ãa]o\s+p[úu]blica|alunos\s+da\s+rede|recrea[çc][ãa]o", re.I)  # 5/12/2026: ruído do filtro mais largo (Várzea Grande)


# alguns feeds dizem UTF-8 mas trazem letras em Windows-1252 (Prefeitura de Feira de Santana, 9/12/2026): só os
# bytes inválidos são lidos como Windows-1252, o resto continua UTF-8
codecs.register_error("cp1252_onde_falha", lambda e: (e.object[e.start:e.end].decode("cp1252", "replace"), e.end))


def texto_de(bruto):
    return bruto.decode("utf-8", "cp1252_onde_falha")


def limpar_titulo(t):
    t = _html.unescape(re.sub(r"<[^>]+>", " ", t or ""))
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^\d{2}/\d{2}/\d{4}\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ ]{3,30}\s+", "", t)  # Maceió: «23/11/2026 OPORTUNIDADES …»
    t = re.sub(r"\s+[A-Z]{3,10}\s*,\s*\d{2}/\d{2}/\d{4}\.?$", "", t)       # Natal: «… SEMTAS , 17/11/2026.»
    t = re.sub(r"^(?:Economia|Educação|Cidadania|Trabalho)\s+(?=[A-ZÁÉÍÓÚ])", "", t)  # Fortaleza: «Economia Prefeitura …»
    return t.strip(" .")[:200]


def noticias_da_pagina(fonte):
    bruto, final = baixar_final(fonte["pagina"], timeout=40)
    html = texto_de(bruto)
    achadas = {}
    if "<rss" in html[:500] or "<feed" in html[:500]:  # feed RSS/Atom (IFTO, IF Farroupilha, Agência Minas; 29/11/2026)
        for item in re.findall(r"<item>(.*?)</item>|<entry>(.*?)</entry>", html, flags=re.S):
            item = item[0] or item[1]
            t = re.search(r"<title[^>]*>(.*?)</title>", item, re.S)
            l = re.search(r"<link[^>]*>(.*?)</link>|<link[^>]*href=\"([^\"]+)\"", item, re.S)
            if t and l:
                achadas[(l.group(1) or l.group(2) or "").strip()] = limpar_titulo(re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1)))
        return achadas
    limite = (datetime.date.today() - datetime.timedelta(days=DIAS_API)).isoformat()
    for href, texto in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', html, flags=re.S):
        titulo = limpar_titulo(texto)
        # data e hora antes do título (Sesc TO, 9/12/2026: «27/11/2026 13:48:02 Rede Sesc…»): sai do título, e a notícia
        # mais antiga que DIAS_API fica de fora, como nas buscas
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})\s+\d{1,2}:\d{2}(?::\d{2})?\s+", titulo)
        if m:
            if f"{m.group(3)}-{m.group(2)}-{m.group(1)}" < limite:
                continue
            titulo = titulo[m.end():]
        if len(titulo) < 25:
            continue
        link = urllib.parse.urljoin(final, _html.unescape(href))
        # compara com o endereço final: a AEN (aen.pr.gov.br) passou para parana.pr.gov.br/aen e perdia todas as notícias
        if urllib.parse.urlparse(link).netloc.split(":")[0].lower() not in {urllib.parse.urlparse(final).netloc.lower(),
                                                                            urllib.parse.urlparse(fonte["pagina"]).netloc.lower()}:
            continue
        # vários links para a mesma notícia (imagem, título, resumo): fica o texto mais comprido até 160 caracteres,
        # que é o título; o resumo (AEN, 5/12/2026) só fica se não houver outro
        atual = achadas.get(link, "")
        if (len(titulo) <= 160, len(titulo)) > (len(atual) <= 160 if atual else False, len(atual)):
            achadas[link] = titulo
    return achadas


MESES = {"janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
         "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
_DATA_NUM = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})(?!\d)")  # Maceió: «23/11/2026Prefeitura…»
_DATA_EXT = re.compile(r"\b(\d{1,2})\s+de\s+(janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)"
                       r"\s+de\s+(\d{4})", re.I)
_DATA_URL = re.compile(r"/(20\d{2})/(\d{1,2}|janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)"
                       r"(?:/(\d{1,2}))?/", re.I)


def data_de(texto, link=""):
    """Primeira data achada no texto à volta do link ou no próprio link (ISO), ou "" se não houver."""
    try:
        m = _DATA_URL.search(link)
        if m:
            mes = int(m.group(2)) if m.group(2).isdigit() else MESES[m.group(2).lower()]
            return datetime.date(int(m.group(1)), mes, int(m.group(3) or 1)).isoformat()
        m = _DATA_EXT.search(texto)
        if m:
            return datetime.date(int(m.group(3)), MESES[m.group(2).lower().replace("ç", "c")], int(m.group(1))).isoformat()
        m = _DATA_NUM.search(texto)
        if m:
            ano = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
            return datetime.date(ano, int(m.group(2)), int(m.group(1))).isoformat()
    except (ValueError, KeyError):
        pass
    return ""


def titulo_de_busca(t):
    """Tira das listas de resultados as datas e rótulos colados ao título (Olinda: «Educação 11 de agosto de 2026Olinda abre…»,
    «Notícia · 21/10/2026 …»; Agência Brasília: «… 04/12/26 às 19:05, …»)."""
    t = re.sub(r"^Not[íi]cias\s+", "", t)                                   # Blumenau: «Notícias Blumenau Qualifica…»
    t = re.sub(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}(?:,\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,})*\s+\d{1,2}/\d{1,2}/\d{2,4}\s+", "", t)  # Natal: «SEMTAS 17/11/2026 …»
    t = re.sub(r"^.{0,40}?\b\d{1,2}\s+de\s+\w+\s+de\s+\d{4}\s*", "", t)
    t = re.sub(r"^(?:Not[íi]cia\s*·\s*)?\d{1,2}/\d{1,2}/\d{2,4}\s*(?:[-–]\s+)?", "", t)  # Lauro de Freitas: «25/11/2026 - …»
    t = re.sub(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{3,}(?:\s+(?:E|DE|DA|DO|[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}))*\s+(?=[A-ZÁÉÍÓÚ][a-záéíóúâêôãõç])", "", t)
    t = re.sub(r"\s+\d{1,2}/\d{1,2}/\d{2,4}(?:\s+às\s+\d{1,2}[h:]\d{2})?.*$", "", t)
    t = re.sub(r"\s+Publicad[oa]\s*$", "", t)                              # Blumenau: «… Publicado 04/09/2026 Leia mais»
    return t.strip(" .,")


def sem_www(host):
    return host.lower().split(":")[0].removeprefix("www.")


def noticias_das_buscas(fonte, hoje):
    """Fontes com «buscas» (5/12/2026): a página de notícias só mostra as últimas, por isso lê-se a busca do próprio
    site (uma ou mais URLs). Notícias com data mais antiga que DIAS_API ficam de fora. Devolve {link: título} e o
    conjunto dos links sem data reconhecível."""
    limite = (datetime.date.fromisoformat(hoje) - datetime.timedelta(days=DIAS_API)).isoformat()
    achadas, sem_data = {}, set()
    for url in fonte["buscas"]:
        html = texto_de(baixar(url, timeout=40))
        if "<rss" in html[:600] or "<feed" in html[:600]:  # feed da busca do WordPress (?s=…&feed=rss2), com data
            for item in re.findall(r"<item>(.*?)</item>", html, flags=re.S):
                t = re.search(r"<title[^>]*>(.*?)</title>", item, re.S)
                l = re.search(r"<link>(.*?)</link>", item, re.S)
                d = re.search(r"<pubDate>(.*?)</pubDate>", item, re.S)
                if not (t and l):
                    continue
                try:
                    data = email.utils.parsedate_to_datetime(d.group(1).strip()).date().isoformat() if d else ""
                except (TypeError, ValueError):
                    data = ""
                if data and data < limite:
                    continue
                link = l.group(1).strip()
                achadas[link] = limpar_titulo(re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1)))
                if not data:
                    sem_data.add(link)
            continue
        host = urllib.parse.urlparse(url).netloc.lower()
        for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', html, flags=re.S):
            bruto = limpar_titulo(m.group(2))
            titulo = titulo_de_busca(bruto)
            if len(titulo) < 25:
                continue
            link = urllib.parse.urljoin(url, _html.unescape(m.group(1)))
            partes = urllib.parse.urlparse(link)
            if sem_www(partes.netloc) != sem_www(host):  # SENAI MT: busca em www., notícias sem www.
                continue
            if partes.query:
                # Agência Brasília (Liferay) põe parâmetros de volta à busca nos links das notícias: tira-se a parte
                # depois de «?» quando o caminho já identifica a notícia (slug com hífenes); outros links com «?» saem
                if not re.search(r"[\w]+-[\w]+-[\w]+", partes.path.rstrip("/").rsplit("/", 1)[-1]):
                    continue
                link = urllib.parse.urlunparse(partes._replace(query="", fragment=""))
            # a data do próprio resultado: no texto do link, no endereço ou logo a seguir ao link
            data = data_de(bruto, link) or data_de(limpar_titulo(html[m.end():m.end() + 400]))
            if data and data < limite:
                continue
            if len(titulo) > len(achadas.get(link, "")):
                achadas[link] = titulo
            if not data:
                sem_data.add(link)
    return achadas, sem_data


def noticias_da_api(fonte, hoje):
    achadas = {}
    limite = (datetime.date.fromisoformat(hoje) - datetime.timedelta(days=DIAS_API)).isoformat()
    for q in fonte["pesquisas"]:
        url = fonte["api"].format(q=urllib.parse.quote(q))
        dado = json.loads(baixar(url, timeout=40).decode("utf-8-sig", "replace"))  # o portal de RO manda BOM
        mapa = fonte.get("json")
        if mapa:  # API própria (ex.: Prefeitura de Aracaju): onde estão a lista, a data, o título e como montar o link
            for p in dado.get(mapa["lista"], []) if isinstance(dado, dict) else dado:
                if str(p.get(mapa["data"], ""))[:10] >= limite:
                    achadas[mapa["link"].format(**p)] = limpar_titulo(str(p.get(mapa["titulo"], "")))
            continue
        for p in dado:
            if str(p.get("date", ""))[:10] >= limite:
                achadas[p["link"]] = limpar_titulo((p.get("title") or {}).get("rendered", ""))
    return achadas


LINK_FALHAS = "https://github.com/toolsforlab-glitch/social-project/blob/main/estado/noticias_oficiais.json#falhas"


def atualizar_pendencia_falhas(base, estado, falhas_hoje, nao_lidas=()):
    """Uma linha só na aba de pendências com as fontes de notícias que não abriram a partir do GitHub (16/12/2026).
    Fonte que voltou a abrir sai da lista; sem nenhuma, a linha é marcada como feita."""
    nomes_fontes = {f["nome"] for f in FONTES}
    falhas = {n: d for n, d in estado.get("falhas", {}).items() if (n in falhas_hoje or n in nao_lidas) and n in nomes_fontes}
    estado["falhas"] = falhas
    if not falhas:
        fechar_pendencia(base, LINK_FALHAS, "todas as fontes de notícias voltaram a abrir a partir do GitHub.")
        return
    ordem = sorted(falhas.items(), key=lambda kv: (kv[1].get("desde", ""), kv[0]))
    notas = "\n".join(f"{n} — {d.get('link', '')} — sem abrir desde {d.get('desde', '')} ({d.get('erro', '')})"
                       for n, d in ordem)
    pendencia_resumo(base, LINK_FALHAS,
                     f"Notícias oficiais: {len(falhas)} fonte(s) não abriram hoje a partir do GitHub "
                     "(lista nas Notas, das mais antigas para as mais novas).",
                     "A tarefa diária do navegador tenta ler estas páginas no Chrome (regra T10). A lista é refeita "
                     "todo dia: a fonte que volta a abrir sai sozinha.", notas, origem="noticias_oficiais.py")


def main():
    base = Base()
    carregar_config(base)
    hoje = datetime.date.today().isoformat()
    estado = ler_json(ESTADO, {"vistas": {}})
    links_na_base = {(r.get("Link") or "").strip().rstrip("/") for r in base.tabela("Cursos")}
    novos = []
    falhas = estado.setdefault("falhas", {})
    falhas_hoje = set()
    # Limite de tempo (21/12/2026): com muitas páginas sem resposta (40 s cada) a etapa passava dos 40 minutos do
    # GitHub e era cortada antes de gravar; perdia-se o que fora lido e a verificação das novas não corria.
    # Agora para aos 28 minutos (NOTICIAS_LIMITE_MIN), grava o que leu e a rodada seguinte começa onde esta parou.
    limite = float(os.environ.get("NOTICIAS_LIMITE_MIN", "28")) * 60
    inicio = time.monotonic()
    comeco = estado.get("proxima_fonte", 0) % len(FONTES)
    ordem = FONTES[comeco:] + FONTES[:comeco]
    nao_lidas = set()
    estado["proxima_fonte"] = 0
    for i, f in enumerate(ordem):
        if time.monotonic() - inicio > limite:
            nao_lidas = {g["nome"] for g in ordem[i:]}
            estado["proxima_fonte"] = (comeco + i) % len(FONTES)
            print(f"Limite de {limite / 60:.0f} minutos: {len(nao_lidas)} fontes ficam para a próxima rodada "
                  f"(começa em «{f['nome']}»).")
            break
        try:
            sem_data = set()
            if f.get("buscas"):
                achadas, sem_data = noticias_das_buscas(f, hoje)
            else:
                achadas = noticias_da_api(f, hoje) if f.get("api") else noticias_da_pagina(f)
        except Exception as e:  # noqa: BLE001
            print(f"{f['nome']}: a página não abriu ({type(e).__name__}); fica para amanhã.")
            # regra T10 (26/11/2026): o que o GitHub não abre é tentado no Chrome do responsável pela tarefa diária.
            # Desde 16/12/2026 vai para uma só linha de pendência (lista de fontes), não uma linha por fonte.
            falha = falhas.setdefault(f["nome"], {"desde": hoje})
            falha.update({"ultima": hoje, "erro": type(e).__name__,
                          "link": f.get("pagina") or (f.get("buscas") or [""])[0] or f["api"].split("?")[0]})
            falhas_hoje.add(f["nome"])
            continue
        primeira = f["nome"] not in estado["vistas"]
        vistas = estado["vistas"].setdefault(f["nome"], {})
        # primeira leitura pela busca do site (5/12/2026): as notícias com data recente criam curso; as sem data ficam
        # só marcadas como vistas, para não entrarem notícias antigas de uma vez
        primeira_busca = bool(f.get("buscas")) and f["nome"] not in estado.setdefault("lidas_pela_busca", [])
        incluir = re.compile(f["incluir"], re.I) if f.get("incluir") else INCLUIR
        relevantes = {l: t for l, t in achadas.items() if incluir.search(t) and not EXCLUIR.search(t)}
        n_novas = 0
        for link, titulo in relevantes.items():
            if link in vistas:
                continue
            vistas[link] = hoje
            if (primeira and not f.get("primeira_leitura_cria")) or link.rstrip("/") in links_na_base:
                continue
            if primeira_busca and link in sem_data:
                continue
            n_novas += 1
            # a mesma notícia pode vir de duas fontes (ex.: notícias da Prefeitura de Fortaleza e Fortaleza Inclusiva,
            # 27/11/2026): cria-se uma vez só
            links_na_base.add(link.rstrip("/"))
            novos.append({
                "ID": id_curso(link, titulo), "Estado": "Novo", "Título": titulo, "Entidade": f["entidade"], "Link": link,
                "Local": f["local"], "Modalidade": "presencial", "País": "BR", "Região": f["regiao"], "Cidade": f["cidade"],
                "Descrição": "", "Necessidades": "profissao", "Perfis": "todos", "Condição de acesso": "", "Requisitos": "",
                "Certificado": "desconhecido", "Inscrições até": "", "Início": "", "Duração": "", "Link verificado": "SIM",
                "Primeiro visto": hoje, "Última verificação": "", "Origem": ORIGEM,
                "Notas": f"{hoje}: notícia nova na página oficial «{f['nome']}» ({f.get('pagina') or ('busca do site' if f.get('buscas') else 'pesquisa do portal')}).",
                "Como me inscrever": "", "Nota da verificação": "", **VERIFICACAO_INICIAL,
                "Situação das inscrições": "Por confirmar", "Verificar automaticamente": "TRUE",
            })
            print(f"  + {f['nome']}: {titulo[:90]}")
        if primeira_busca:
            estado["lidas_pela_busca"].append(f["nome"])
        print(f"{f['nome']}: {len(achadas)} links, {len(relevantes)} sobre cursos, "
              + ("primeira leitura (marcadas como vistas)." if primeira else f"{n_novas} notícias novas."))
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    atualizar_pendencia_falhas(base, estado, falhas_hoje, nao_lidas)
    gravar_json(ESTADO, estado)
    print(f"Notícias oficiais: {len(novos)} cursos novos para a verificação.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
