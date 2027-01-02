"""Plataforma PROA (Instituto PROA): curso on-line gratuito de preparação para o primeiro emprego, para jovens de 12 estados.

Achado na varredura de coletivos por estado (02/01/2027). Entra pela F3 e F12, com a checagem de reputação F13 sem sinais
(resultado nas Notas) e o OK do responsável («Pode prosseguir com outros», depois de «Continua, faz tudo»). Páginas lidas a
01/01/2027 (hora do Brasil) a partir do computador do responsável: a página do curso e a página de pré-inscrição de 2027. A
página do curso diz «3 meses» no topo e, nas perguntas frequentes, quatro módulos de duas semanas (oito semanas): o cartão diz
as duas coisas. ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
URL = "https://www.proa.org.br/plataformaproa/"
PRE = "https://conteudo.proa.org.br/plataforma-2027-pre-inscricao"
ESTADOS = ("São Paulo, Rio de Janeiro, Minas Gerais, Goiás, Distrito Federal, Mato Grosso do Sul, Santa Catarina, Rio "
           "Grande do Sul, Paraná, Bahia, Pernambuco e Pará")
F_GRATIS = ("A Plataforma PROA é um curso 100% EAD e gratuito desenvolvido pelo Instituto PROA para apoiar jovens em sua "
            "capacitação profissional e desenvolvimento pessoal")
F_QUEM = ("Jovens que têm entre 17 e 22 anos, que concluíram ou estão concluindo o 3º ano do Ensino Médio em escola pública "
          "e que residam nos seguintes estados: São Paulo, Rio de Janeiro, Minas Gerais, Rio Grande do Sul, Santa Catarina, "
          "Paraná, Mato Grosso do Sul, Distrito Federal, Goiás, Bahia, Pernambuco e Pará.")
F13 = ("Checagem de reputação (F13) a 01/01/2027, sem sinais de problema: CNPJ 08.172.505/0001-45 (Associação Instituto "
       "PROA) ativo desde 28/06/2006; sem sanções na página do Portal da Transparência; no Reclame Aqui a página da "
       "organização mostra zero reclamações nos últimos seis meses e «Sem reputação definida» (menos de dez avaliadas); "
       "busca no Google sem notícias de problema.")


def montar():
    cid = "C-" + hashlib.sha1(b"proa|plataforma proa").hexdigest()[:8]
    return [{
        "ID": cid, "Estado": "Publicado", "Título": "Plataforma PROA: preparação para o primeiro emprego",
        "Entidade": "Instituto PROA", "Link": URL, "Local": "online", "Modalidade": "online", "País": "BR", "Região": "",
        "Cidade": "",
        "Descrição": ("Curso on-line e gratuito do Instituto PROA que prepara jovens para o início da carreira. Tem quatro "
                      "módulos: autoconhecimento, projeto profissional, raciocínio lógico e comunicação (textos, perfil no "
                      "LinkedIn, trabalho em equipe). As aulas são gravadas, com cerca de 20 minutos de dedicação por dia "
                      "e um encontro ao vivo por semana para tirar dúvidas. Dá certificado gratuito de 100 horas e acesso a "
                      "um portal de vagas. A página fala em 3 meses de curso e, nas perguntas frequentes, em quatro módulos "
                      "de duas semanas."),
        "Origem da descrição": DESCRICAO_RESUMO, "Necessidades": "mudar, profissao", "Perfis": "todos",
        "Condição de acesso": f"Morar em um destes estados: {ESTADOS}",
        "Requisitos": (f"Ter entre 17 e 22 anos.\nEstar cursando ou ter concluído o 3.º ano do ensino médio em escola "
                       f"pública.\nMorar em um destes estados: {ESTADOS}."),
        "Certificado": "gratuito", "Inscrições até": "", "Início": "", "Duração": "3 meses (100 horas)",
        "Idade mínima": "17", "Idade máxima": "22", "Escolaridade mínima": "Ensino médio incompleto",
        "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "plataforma_proa",
        "Notas": (f"{HOJE}: criado pelo passo plataforma_proa.py a partir da página do curso ({URL}) e da pré-inscrição de "
                  f"2027 ({PRE}). {F13}"),
        "Como me inscrever": ("1. O botão abre a página da Plataforma PROA. Clique em «Inscreva-se».\n"
                              "2. Preencha a inscrição (a página diz que leva cerca de 15 minutos). Para 2027 está aberta "
                              "a pré-inscrição.\n"
                              "3. Faça o curso pela internet, no seu horário, e conclua os quatro módulos para receber o "
                              "certificado.\n"
                              "4. Depois do curso, use o portal de vagas do PROA."),
        **VERIFICACAO_INICIAL,
        "Nota da verificação": f"{HOJE}: lidas a página do curso e a página de pré-inscrição de 2027 no site do PROA.",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": (f"gratuito: «{F_GRATIS}»; «Gratuito do início ao fim» ({URL}; lido a {HOJE}) | certificado: "
                      f"«Certificado gratuito de 100 horas» ({URL}) | idade: «{F_QUEM}» ({URL}) | escolaridade: «Estar "
                      f"cursando ou ter concluído o 3º ano do ensino médio em escola pública» ({URL}) | duração: «100% "
                      f"online 3 meses» ({URL}) | situação: «Inscrição PLATAFORMA PROA 2027»; «Fazer inscrição» ({PRE})"),
        "Campos comprovados": "gratuito, certificado, idade, escolaridade, duração, situação",
        "O que falta confirmar": ("As páginas não dizem quando começa a turma de 2027 nem o prazo da pré-inscrição. A "
                                  "duração aparece como 3 meses e como oito semanas."),
        "Página do curso": URL, "Destino do link": "pagina",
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
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Plataforma PROA", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
