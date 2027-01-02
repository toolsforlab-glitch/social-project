"""Instituto Percorre (novo nome do IOS): cursos gratuitos de 2027, com inscrições a abrir a 19/01/2027.

Instituto da Oportunidade Social (São Paulo, CNPJ de 1998). Entra pela F3 e F12, com a checagem de reputação F13 (resultado
nas Notas) e o OK do responsável («Pública», 02/01/2027). Uma linha por curso e unidade (M8). O botão abre a página do curso
no site do instituto. Entram como «Por abrir»: a página diz «19/01 – Abertura das Inscrições». Páginas lidas a 02/01/2027
(hora de Lisboa; 01/01 no Brasil) a partir do computador do responsável. Falta confirmar a 19/01 se há prova ou entrevista
eliminatória (I5) e a duração (I11). ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
ENTIDADE = "Instituto Percorre"
LISTA = "https://institutopercorre.org.br/cursos/"
ABRE = "2027-01-19"
INICIO = "2027-03-09"
F13 = ("Checagem de reputação (F13) a 02/01/2027, sem sinais de problema: CNPJ 02.449.283/0001-89 (Instituto da "
       "Oportunidade Social, nome fantasia Instituto Percorre), ativo desde 05/03/1998; sem sanções na página do Portal da "
       "Transparência; Reclame Aqui com 0 reclamações em 6 meses; notícia do G1 de 2015 cita-o só como beneficiado de um "
       "fundo municipal com repasses atrasados; alerta do próprio instituto, de 10/11/2021, sobre um perfil falso que "
       "fazia propostas de trabalho usando as suas marcas.")
AVISO = ("Inscreva-se só pelo site oficial do Instituto Percorre (institutopercorre.org.br). O curso é gratuito. O "
         "instituto já alertou para um perfil falso que usava as suas marcas.")
SANTANA = "Sede Santana: Avenida General Ataliba Leonel, 245 - Santana"
C = {
    "powerbi": ("Power BI", "power-bi", "tecnologia, profissao"),
    "mkt": ("Marketing Digital", "marketing-digital", "profissao, digital"),
    "ti": ("Suporte em TI", "suporte-em-ti-infraestrutura-manutencao-e-suporte-tecnico", "tecnologia, profissao"),
    "web": ("Programação Web", "programacao-web-desenvolvimento-de-aplicacoes-e-logica-de-programacao",
            "tecnologia, profissao"),
    "zen": ("Zendesk com Microsoft Office", "zendesk-com-microsoft-office-ferramentas-atendimento-e-operacao-de-suporte",
            "profissao, digital"),
    "ia": ("Inteligência Artificial", "inteligencia-artificial-ferramentas-dados-e-solucoes-inteligentes",
           "tecnologia, profissao"),
    "erp": ("Gestão Empresarial com ERP TOTVS",
            "gestao-empresarial-com-software-erp-totvs-processos-tecnologia-e-mercado-de-trabalho", "profissao"),
    "shop": ("Digital Commerce com Shopify",
             "digital-commerce-com-enfase-em-shopify-criacao-gestao-e-crescimento-de-negocios-digitais",
             "profissao, negocio"),
    "cyber": ("Cybersecurity", "cybersecurity-seguranca-digital-e-protecao-de-dados", "tecnologia, profissao"),
}
SAB = "Sábado - 08h às 12h00"
SABH = "Híbrido + Presencial aos sábados das 08h às 12h00"
HIB = "Híbrido: 2 x Presencial e 2 x Online. Presencial das 08h às 11h30 e das 13h30 às 17h"
PRE = "Presencial: Segunda a quinta, sexta: online - 4 horas de duração, manhã: 08h às 12h, tarde: 13h às 17h"
SP, MG = "São Paulo", "Minas Gerais"
# curso, cidade, UF, região, unidade, endereço, modalidade, turno, idade máxima, frase do turno, requisito extra
TURMAS = [
    ("powerbi", "São Paulo", "SP", SP, "Santana", SANTANA, "misto", "Manhã", 29, SAB, ""),
    ("mkt", "São José do Rio Preto", "SP", SP, "Nação Valquírias",
     "R. Paschoal Decrescenzo, 599 · São José do Rio Preto - SP", "presencial", "Manhã, Tarde", 17,
     "3 x na semana de terça a quinta: 3 horas de duração: das 09h às 12h e das 14 às 17h", ""),
    ("ti", "São Paulo", "SP", SP, "Santana", SANTANA, "misto", "Manhã, Tarde", 29, PRE, ""),
    ("ti", "Hortolândia", "SP", SP, "Núcleo Vinde a mim",
     "Rua do Canário, 308 – Jardim Boa Esperança, Hortolândia (SP)", "misto", "Manhã, Tarde", 29,
     "Manhã/Tarde: 2 x Presencial e 2 x Online. Presencial das 08h às 11h30 e das 13h30 às 17h", ""),
    ("web", "São Paulo", "SP", SP, "Santana", SANTANA, "misto", "Manhã, Tarde, Noite", 29,
     "Segunda a quinta, sexta: online - 4 horas de duração, das 18h às 22h", ""),
    ("web", "Porto Alegre", "RS", "Rio Grande do Sul", "Fundação Irmão José Otão (FIJO) / PUCRS",
     "Av. Ipiranga, 6681 – Prédio 2 Campus da PUCRS Bairro Partenon Porto Alegre/RS", "misto", "Manhã, Tarde", 29, PRE, ""),
    ("web", "Carapicuíba", "SP", SP, "Carapicuíba",
     "Rua Flora Rica, n° 11 - 1° andar - CEP 06395-330 - Cidade Ariston - Carapicuíba - SP.", "misto", "Manhã, Tarde",
     17, HIB, ""),
    ("zen", "São Paulo", "SP", SP, "Santana", "Avenida General Ataliba Leonel, 245 - Santana", "misto", "Manhã, Tarde",
     29, HIB, ""),
    ("ia", "São Paulo", "SP", SP, "Santana", SANTANA, "misto", "Manhã", 29, SABH, ""),
    ("ia", "Santo André", "SP", SP, "Parque Tecnológico de Santo André", "R. Visc. de Taunay, 70 - Bangú, Santo André",
     "presencial", "Tarde", 29, "Terça a Quinta das 14h às 17h", ""),
    ("erp", "Recife", "PE", "Pernambuco", "Unicap", "R. do Príncipe, 526 - Boa Vista, Recife - PE", "misto",
     "Manhã, Tarde", 29, HIB, ""),
    ("erp", "Belo Horizonte", "MG", MG, "São Gabriel", "Rua Walter Ianni, 255 - Bairro São Gabriel, Belo Horizonte - MG",
     "misto", "Manhã, Tarde", 29, PRE, ""),
    ("erp", "Belo Horizonte", "MG", MG, "PUC Barreiro", "Av. Afonso Vaz de Melo, 1.200, Barreiro, Belo Horizonte - MG",
     "misto", "Manhã", 17, PRE, ""),
    ("erp", "São Paulo", "SP", SP, "Santana", SANTANA, "misto", "Manhã, Tarde", 17, HIB, ""),
    ("erp", "São Paulo", "SP", SP, "Santos Mártires (Jardim Ângela)",
     "Rua Luís Baldinato, 09 - Jardim Santa Regina, São Paulo - SP", "misto", "Manhã, Tarde", 17, PRE,
     "Morar no município de São Paulo."),
    ("erp", "São Paulo", "SP", SP, "Dom Bosco (Itaquera)", "Rua Álvaro de Mendonça, 456 - Itaquera", "misto",
     "Manhã, Tarde", 29, HIB, ""),
    ("erp", "Rio de Janeiro", "RJ", "Rio de Janeiro", "Celso Lisboa",
     "R. Vinte e Quatro de Maio, 797 - Engenho Novo, Rio de Janeiro - RJ, 20950-092", "misto", "Tarde", 29,
     "2 dias Presencial, 2 dias online, das 13h30 às 17h", ""),
    ("erp", "Santos", "SP", SP, "Parque Tecnológico", "R. Henrique Porchat, 47 - Vila Nova, Santos - SP, 11013-510",
     "presencial", "Tarde", 17, "3 x na semana de terça a quinta: sendo T1 das 13h30 às 17h00 e T2 das 14h às 17h30", ""),
    ("shop", "São Paulo", "SP", SP, "Santana", "Avenida General Ataliba Leonel, 245 - Santana", "misto", "Manhã", 29,
     SABH, ""),
    ("cyber", "São Paulo", "SP", SP, "Santana", "Avenida General Ataliba Leonel, 245 - Santana", "misto", "Manhã", 29,
     SABH, ""),
]
MOD = {"misto": "parte presencial e parte on-line", "presencial": "presencial"}


def montar():
    linhas = []
    for ch, cidade, uf, regiao, unidade, ender, mod, turno, imax, f_turno, extra in TURMAS:
        curso, slug, nec = C[ch]
        pag = f"https://institutopercorre.org.br/curso/{slug}/"
        cid = "C-" + hashlib.sha1(f"percorre|{ch}|{cidade}|{unidade}".lower().encode("utf-8")).hexdigest()[:8]
        desc = (f"Curso gratuito de formação profissional do Instituto Percorre (antigo IOS), na unidade {unidade}, em "
                f"{cidade}, para jovens de 15 a {imax} anos. Curso {MOD[mod]}. As inscrições de 2027 abrem a 19/01 e as "
                f"aulas começam a 09/03. A página não diz a duração nem como é a seleção.")
        como = ("1. O botão abre a página do curso no site do Instituto Percorre. As inscrições de 2027 ainda não "
                "abriram: a página diz que abrem a 19/01.\n"
                f"2. A partir de 19/01, faça a inscrição no site e escolha a unidade «{unidade}».\n"
                "3. O período de matrículas é de 22/02 a 03/03 e as aulas começam a 09/03. A página não diz como é a "
                "seleção.")
        evid = " | ".join([
            f"gratuito: «100% gratuito» ({LISTA}; lido a {HOJE})",
            f"abertura: «19/01 – Abertura das Inscrições» ({LISTA})",
            f"início: «09/03 – Início das Aulas» ({LISTA})",
            f"certificado: «Certificação reconhecida» ({LISTA})",
            f"idade: «Faixa etária: 15 a {imax} anos» ({pag})",
            f"requisitos: «Pré-requisitos: Ensino Médio» ({pag})",
            f"turno: «{f_turno}» ({pag})",
            f"local: «{ender}» ({pag})",
        ])
        req = f"Ter de 15 a {imax} anos.\nEnsino médio (a página não diz se cursando ou concluído)."
        if extra:
            req += "\n" + extra
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": f"{curso} – Instituto Percorre {unidade}", "Entidade": ENTIDADE,
            "Link": pag, "Local": f"BR-{uf}", "Modalidade": mod, "País": "BR", "Região": regiao, "Cidade": cidade,
            "Descrição": desc, "Origem da descrição": DESCRICAO_RESUMO, "Necessidades": nec, "Perfis": "todos",
            "Condição de acesso": "", "Requisitos": req, "Certificado": "sim", "Inscrições até": "", "Início": INICIO,
            "Inscrições abrem em": ABRE, "Duração": "", "Turno": turno, "Idade mínima": "15", "Idade máxima": str(imax),
            "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "percorre",
            "Notas": (f"{HOJE}: criado pelo passo percorre_2027.py a partir do site do instituto ({LISTA}). Endereço: "
                      f"{ender}. Horário na página: {f_turno}. {F13}"),
            "Como me inscrever": como, "Aviso no site": AVISO,
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{HOJE}: lidas a lista de cursos e a página do curso no site do Instituto Percorre.",
            "Situação das inscrições": "Por abrir", "Verificar automaticamente": "FALSE", "Evidência": evid,
            "Campos comprovados": "gratuito, abertura, início, certificado, idade, turno, local",
            "O que falta confirmar": ("A página não diz a duração, o prazo das inscrições nem como é a seleção. "
                                      "Conferir a 19/01, quando as inscrições abrirem."),
            "Página do curso": pag, "Destino do link": "pagina",
        })
    return linhas


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    tabela = base.tabela("Cursos")
    ids = {r.get("ID") for r in tabela}
    feitos = montar()
    assert len({c["ID"] for c in feitos}) == len(feitos)
    novos = [c for c in feitos if c["ID"] not in ids]
    print(f"Cursos: {len(feitos)}. Novos: {len(novos)}.")
    for c in novos:
        print(" ", c["ID"], c["Título"], "|", c["Cidade"], "|", c["Turno"])
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Evidência", "Aviso no site", "Turno")
                   if (r.get(k) or "") != c[k]}
            if mud:
                alteracoes.append((r["_linha"], mud))
    print(f"Linhas já gravadas a atualizar: {len(alteracoes)}.")
    if ensaio:
        print(feitos[0]["Descrição"])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Instituto Percorre", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
