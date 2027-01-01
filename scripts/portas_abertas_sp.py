"""Portas Abertas: Português para Imigrantes (Prefeitura de São Paulo, SME e SMDHC): um curso, em 20 escolas municipais.

Achado a 01/01/2027 na varredura de entidades de apoio a refugiados e migrantes (agenda, F12). Fonte pública (F1). Lida a página
oficial do programa no site da Secretaria Municipal de Educação, a partir do computador do responsável. Um só cartão, na cidade
de São Paulo, com a lista de escolas no «Como me inscrever»: a página não dá horários nem turmas por escola, por isso não há
uma linha por escola. A lista de escolas é a de 2026; a de 2027 ainda não saiu. A página não diz como é a inscrição: o cartão
manda procurar a escola (telefone e e-mail da página).
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
ENTIDADE = "Prefeitura de São Paulo (Secretaria Municipal de Educação)"
URL = "https://educacao.sme.prefeitura.sp.gov.br/neer/projeto-portas-abertas-portugues-para-imigrantes/"
TITULO = "Português para Imigrantes (Programa Portas Abertas)"
FRASE_GRATIS = ("com o objetivo de oferecer curso de português gratuito, contínuo e distribuído por várias regiões da cidade "
                "de São Paulo")
FRASE_QUEM = ("Todas as pessoas migrantes, a partir de 16 anos, podem se inscrever no curso. A falta de documentos, a situação "
              "migratória (migrante, refugiado ou apátrida) ou a nacionalidade não são impeditivos para participação.")
FRASE_ONDE = "O curso acontece nas próprias unidades da Rede de Municipal de Ensino (RME)"
FRASE_LISTA = ("Lista das Unidades Educacionais que desenvolvem o Projeto Portas Abertas: Português para Imigrantes – 2026")
# zona, escola, endereço, telefone
ESCOLAS = [
    ("Centro", "CIEJA Paulo Emílio Vanzolini (CIEJA Cambuci)", "Rua Cesário Ramalho, 111, Cambuci", "(11) 3208-7820"),
    ("Centro", "EMEF Duque de Caxias", "Praça Dr. Mário Margarido, Liberdade", "(11) 3209-8283"),
    ("Centro", "EMEF Marechal Deodoro", "Rua dos Italianos, 405, Bom Retiro", "(11) 3337-4014"),
    ("Zona Norte", "EMEI José Robson da Costa (Bombeiro)", "Rua Mons. Paulo Fernandes de Barros, s/n, Jardim Cachoeira",
     "(11) 3983-5772"),
    ("Zona Norte", "EMEF Marcos Mélega", "Rua Monte Blanc, 98, Lauzane Paulista", "(11) 2231-1020"),
    ("Zona Norte", "EMEFM Vereador Antonio Sampaio", "Rua Voluntários da Pátria, 733, Santana", "(11) 2221-4615"),
    ("Zona Sul", "EMEF Des. Paulo Colombo Pereira de Queiroz", "Rua Doutor Abelardo da Cunha Lobo, 348, Parque Arariba",
     "(11) 5511-1640"),
    ("Zona Sul", "CIEJA Clovis Caitano Miquelazzo", "Rua François Bunel, 250, Parque Bristol", "(11) 94490-4590"),
    ("Zona Sul", "EMEF Mal. Eurico Gaspar Dutra", "Rua Jean de La Huerta, 136, Vila Brasilina", "(11) 2947-3336"),
    ("Zona Sul", "EMEF João de Deus Cardoso de Mello", "Rua Manoel Vitorino, 220, Jordanópolis", "(11) 5928-9188"),
    ("Zona Oeste", "EMEF Desembargador Arthur Whitaker", "Rua André Saraiva, 860, Vila Sônia", "(11) 3742-5772"),
    ("Zona Oeste", "EMEF Desembargador Silvio Portugal", "Rua Francisco Savério Orlandi, 141, Jardim Líbano",
     "(11) 3904-8722"),
    ("Zona Leste", "CEU EMEF Jambeiro", "Avenida José Pinheiro Borges, 60, Jardim Helena", "(11) 2960-2034"),
    ("Zona Leste", "CEU EMEF Profa. Nazaré Neri Lima (antigo CEU Água Azul)",
     "Avenida dos Metalúrgicos, 1300, Cidade Tiradentes", "(11) 3396-3545"),
    ("Zona Leste", "EMEF Carlos Chagas", "Avenida Osvaldo Valle Cordeiro, 337, Jardim Brasília", "(11) 2741-1742"),
    ("Zona Leste", "EMEF Julio de Grammont", "Travessa Meiri, 73, Jardim Rodolfo Pirani", "(11) 2751-3175"),
    ("Zona Leste", "EMEF Arthur Azevedo", "Parque Butuí, s/n, Tatuapé", "(11) 2941-9022"),
    ("Zona Leste", "CIEJA Rolando Boldrin", "Rua Sargento Luís Rodrigues Filho, 40, Conj. Hab. Mal. Mascarenhas de Morais",
     "(11) 2919-2069"),
    ("Zona Leste", "EMEF José Maria Whitaker", "Avenida Satélite, 688, Cidade Satélite Santa Bárbara", "(11) 2919-2397"),
    ("Zona Leste", "EMEF Dona Jenny Gomes", "Rua John Neper, 109, Jardim Coimbra, Artur Alvim", "(11) 2280-5121"),
]


def montar():
    cid = "C-" + hashlib.sha1(f"portas-abertas-sp|{TITULO.lower()}".encode("utf-8")).hexdigest()[:8]
    zonas = []
    for zona in ("Centro", "Zona Norte", "Zona Sul", "Zona Oeste", "Zona Leste"):
        linhas = [f"– {e} ({end}), {tel}" for z, e, end, tel in ESCOLAS if z == zona]
        zonas.append(f"{zona}:\n" + "\n".join(linhas))
    como = ("1. Escolha a escola mais perto de você na lista abaixo (lista de 2026; a de 2027 ainda não saiu).\n"
            "2. Vá à escola ou ligue para saber os dias, os horários e como fazer a inscrição. A página do programa não "
            "diz os horários.\n"
            "3. Não é preciso ter documentos brasileiros: a falta de documentos e a situação migratória não impedem a "
            "participação.\n\n" + "\n\n".join(zonas))
    desc = ("Curso gratuito de português para pessoas migrantes, refugiadas ou apátridas a partir de 16 anos, em escolas "
            "municipais de várias regiões da cidade de São Paulo. É contínuo e também recebe familiares de crianças e jovens "
            "que estudam na rede municipal. O programa quer garantir o acesso à língua portuguesa e ajudar na entrada no "
            "mercado de trabalho formal e na regularização migratória.")
    evid = " | ".join([
        f"gratuito: «{FRASE_GRATIS}» ({URL}; lido a {HOJE})",
        f"idade: «{FRASE_QUEM}» ({URL})",
        f"onde: «{FRASE_ONDE}»; «{FRASE_LISTA}» ({URL})",
    ])
    return [{
        "ID": cid, "Estado": "Publicado", "Título": TITULO, "Entidade": ENTIDADE, "Link": URL, "Local": "BR-SP",
        "Modalidade": "presencial", "País": "BR", "Região": "São Paulo", "Cidade": "São Paulo",
        "Descrição": desc, "Origem da descrição": DESCRICAO_RESUMO, "Necessidades": "portugues", "Perfis": "todos",
        "Condição de acesso": "", "Requisitos": "Ser pessoa migrante, refugiada ou apátrida.\nTer 16 anos ou mais.",
        "Certificado": "desconhecido", "Inscrições até": "", "Início": "", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "portas_abertas_sp",
        "Notas": (f"{HOJE}: criado pelo passo portas_abertas_sp.py a partir da página oficial do programa ({URL}), lida a "
                  f"partir do computador do responsável. Achado na varredura de entidades de apoio a migrantes (F12). Lista "
                  f"de escolas de 2026: rever quando sair a de 2027."),
        "Como me inscrever": como,
        **VERIFICACAO_INICIAL,
        "Nota da verificação": f"{HOJE}: lida a página oficial do programa no site da Secretaria Municipal de Educação.",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": evid,
        "Campos comprovados": "gratuito, idade",
        "O que falta confirmar": ("A página não diz como é a inscrição, os dias e horários de cada escola, a duração nem se "
                                  "há certificado. A lista de escolas é a de 2026."),
        "Idade mínima": "16", "Página do curso": URL, "Destino do link": "pagina",
    }]


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    tabela = base.tabela("Cursos")
    ids = {r.get("ID") for r in tabela}
    feitos = montar()
    novos = [c for c in feitos if c["ID"] not in ids]
    print(f"Cursos: {len(feitos)}. Novos: {len(novos)}.")
    alteracoes = []
    por_id = {c["ID"]: c for c in feitos}
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Evidência") if (r.get(k) or "") != c[k]}
            if mud:
                alteracoes.append((r["_linha"], mud))
    print(f"Linhas já gravadas a atualizar: {len(alteracoes)}.")
    if ensaio:
        print(feitos[0]["Como me inscrever"])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Portas Abertas SP", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
