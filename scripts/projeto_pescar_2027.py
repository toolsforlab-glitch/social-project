"""Projeto Pescar: turmas com inscrição aberta em janeiro de 2027 (projetopescar.org.br/inscreva-se).

Fundação Projeto Pescar (Porto Alegre, CNPJ de 1995). Entra pela F3 e F12, com a checagem de reputação F13 (resultado nas
Notas) e o OK do responsável («Projeto Pescar: verifique e publique», 02/01/2027). Uma linha por curso e unidade (M8). O botão
abre a lista oficial de turmas, onde cada unidade tem o seu «Inscreva-se» (M34). Página lida a 01/01/2027 (hora do Brasil) a
partir do computador do responsável. As turmas de Maracanaú e Parauapebas já tinham o prazo vencido e ficaram de fora.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
ENTIDADE = "Fundação Projeto Pescar"
LISTA = "https://www.projetopescar.org.br/inscreva-se"
INICIO = "https://www.projetopescar.org.br"
F_GRATIS = "Inscrições abertas para os cursos gratuitos de formações socioprofissionalizantes do Projeto Pescar."
F_REQ = ("Ter idade de acordo com a faixa etária indicada no curso Estar cursando a partir do 7° ano do Ensino Fundamental "
         "(ou ter concluído o Ensino Médio). Adolescentes e jovens pertencentes a famílias com renda per capita de até meio "
         "salário mínimo. Não estar cursando ou ter concluído curso técnico ou profissionalizante.")
F13 = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema contra a fundação: CNPJ 00.932.411/0001-15 ativo "
       "desde 22/11/1995; sem sanções na página do Portal da Transparência; reportagens favoráveis (Justiça do Trabalho, "
       "Tribunal de Justiça do RS). Lidos no Chrome a pedido do responsável: uma reclamação de 2022 no Reclame Aqui contra "
       "outra empresa de Porto Alegre, acusada de usar o nome do projeto para atrair jovens e vender cursos; e o resumo de "
       "uma apelação no TRF-4 em que a União recorreu de sentença que reconheceu a validade dos cursos da fundação.")
AVISO = ("Inscreva-se só pelo site oficial do Projeto Pescar (projetopescar.org.br). O curso é gratuito. Já houve queixa de "
         "outra empresa que usava o nome do projeto para atrair jovens e vender cursos.")
# cidade, UF, região, unidade, curso, idade mínima, turno, prazo (AAAA-MM-DD ou ""), frase do prazo
TURMAS = [
    ("Porto Alegre", "RS", "Rio Grande do Sul", "HUB", "Serviços de Comércio", 16, "Manhã", "", "Inscrições Abertas"),
    ("Porto Alegre", "RS", "Rio Grande do Sul", "HUB", "Serviços de Logística", 16, "Tarde", "", "Inscrições Abertas"),
    ("Porto Alegre", "RS", "Rio Grande do Sul", "HUB", "Tecnologia da Informação", 16, "Tarde", "", "Inscrições Abertas"),
    ("Porto Alegre", "RS", "Rio Grande do Sul", "Santa Teresinha", "Assistente Administrativo", 15, "", "2027-01-08",
     "Inscrições: Até 08/01/2027"),
    ("Porto Alegre", "RS", "Rio Grande do Sul", "Ilha da Pintada", "Tecnologia da Informação", 16, "", "2027-01-18",
     "Inscrições: Até 18/01/2027"),
    ("Canoas", "RS", "Rio Grande do Sul", "Midea Carrier", "Assistente Administrativo", 16, "", "2027-01-11",
     "Inscrições: Até 11/01/2027"),
    ("Caçador", "SC", "Santa Catarina", "Frameport", "Produção Madeireira", 16, "", "2027-01-24",
     "Inscrições: Até 24/01/2027"),
    ("Blumenau", "SC", "Santa Catarina", "Fritz Müller", "Assistente Administrativo", 15, "", "2027-01-17",
     "Inscrições: Até 17/01/2027"),
    ("Santa Rita", "PB", "Paraíba", "Grupo Multigiro/Inst. Federal", "Serviços de Logística", 16, "", "2027-02-02",
     "Inscrições: Até 02/02/2027"),
]
NEC = {"Tecnologia da Informação": "tecnologia, profissao"}


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[0:4]}"


def montar():
    linhas = []
    for cidade, uf, regiao, unidade, curso, imin, turno, prazo, frase in TURMAS:
        chave = f"pescar|{cidade}|{unidade}|{curso}".lower()
        cid = "C-" + hashlib.sha1(chave.encode("utf-8")).hexdigest()[:8]
        quando = f"Inscrições até {br(prazo)}." if prazo else "As inscrições estão abertas, sem data de fim na página."
        desc = (f"Curso gratuito de formação socioprofissionalizante do Projeto Pescar, na unidade {unidade}, em {cidade}, "
                f"para jovens de {imin} a 19 anos de famílias com renda por pessoa de até meio salário mínimo. "
                f"Área: {curso}." + (f" Aulas de {turno.lower()}." if turno else "") + f" {quando}")
        como = (f"1. O botão abre a lista oficial de turmas do Projeto Pescar. Procure «{cidade}», unidade «Projeto Pescar "
                f"{unidade}», e clique em «Inscreva-se».\n"
                f"2. Preencha a inscrição. {quando}\n"
                f"3. Aguarde o contato da unidade. A página não diz como é a seleção, o endereço nem a data de início.")
        evid = " | ".join([
            f"gratuito: «{F_GRATIS}» ({INICIO}; lido a {HOJE})",
            *([f"data: «{frase}» ({LISTA})"] if prazo else [f"situação: «{frase}» ({LISTA})"]),
            f"idade: «Para jovens de {imin} a 19 anos» ({LISTA})",
            f"requisitos: «{F_REQ}» ({LISTA})",
            *([f"turno: «{curso} ({turno})» ({LISTA})"] if turno else []),
        ])
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": f"{curso} – Projeto Pescar {unidade}", "Entidade": ENTIDADE,
            "Link": LISTA, "Local": f"BR-{uf}", "Modalidade": "presencial", "País": "BR", "Região": regiao,
            "Cidade": cidade, "Descrição": desc, "Origem da descrição": DESCRICAO_RESUMO,
            "Necessidades": NEC.get(curso, "profissao"), "Perfis": "todos", "Condição de acesso": "",
            "Requisitos": (f"Ter de {imin} a 19 anos.\nEstar cursando a partir do 7.º ano do ensino fundamental, ou ter "
                           f"concluído o ensino médio.\nRenda familiar por pessoa de até meio salário mínimo.\nNão estar "
                           f"cursando nem ter concluído curso técnico ou profissionalizante."),
            "Certificado": "desconhecido", "Inscrições até": prazo, "Início": "", "Duração": "", "Turno": turno,
            "Idade mínima": str(imin), "Idade máxima": "19",
            "Renda máxima": "Renda familiar por pessoa de até meio salário mínimo",
            "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "projeto_pescar",
            "Notas": f"{HOJE}: criado pelo passo projeto_pescar_2027.py a partir da lista oficial ({LISTA}). {F13}",
            "Como me inscrever": como, "Aviso no site": AVISO,
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{HOJE}: lidas a página inicial e a lista de turmas no site do Projeto Pescar.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": evid,
            "Campos comprovados": "gratuito, idade" + (", data" if prazo else ", situação") + (", turno" if turno else ""),
            "O que falta confirmar": ("A página não diz como é a seleção, o endereço da unidade, a duração, a data de "
                                      "início nem se há certificado."),
            "Página do curso": LISTA, "Destino do link": "pagina",
        })
    return linhas


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    tabela = base.tabela("Cursos")
    ids = {r.get("ID") for r in tabela}
    feitos = montar()
    novos = [c for c in feitos if c["ID"] not in ids]
    print(f"Cursos: {len(feitos)}. Novos: {len(novos)}.")
    for c in novos:
        print(" ", c["ID"], c["Título"], "|", c["Cidade"], "|", c["Inscrições até"])
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Evidência", "Aviso no site")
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
        base.acrescentar(HISTORICO, [registo_historico(c, "Projeto Pescar", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
