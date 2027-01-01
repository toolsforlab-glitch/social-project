"""EJA-EPT do IFFar 2027 (Edital n.º 419/2026): seis cursos técnicos integrados ao ensino médio, um por campus.

Decisão do responsável (01/01/2027): entra pela I5, porque a classificação é social («maior idade», «maior tempo afastado
da escola», «menor renda familiar», item 6.1), sem prova. O cartão geral C-4774b908, feito de uma notícia, era pobre (título
da notícia, sem descrição nem requisitos) e fica Oculto; no lugar dele entram os seis cursos (M8), com o botão na página do
edital, onde está o formulário de inscrição (M34). Lido no Chrome a 01/01/2027: a notícia oficial do IFFar de 16/11/2026, a de
10/12/2026 (duração de dois anos) e o PDF do edital (itens 1, 3, 4, 5, 6 e Anexos I, II e III).
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base

HOJE = "2027-01-01"
ENTIDADE = "Instituto Federal Farroupilha (IFFar)"
EDITAL = ("https://www.iffar.edu.br/editais-reitoria/item/48907-edital-n%C2%BA-419-2026-processo-seletivo-2027-cursos-"
          "t%C3%A9cnicos-de-n%C3%ADvel-m%C3%A9dio-eja-ept-proeja")
NOTICIA = ("https://www.iffarroupilha.edu.br/ultimas-noticias/item/48908-inscri%C3%A7%C3%B5es-para-cursos-t%C3%A9cnicos-da-"
           "eja-ept-v%C3%A3o-at%C3%A9-29-de-janeiro")
NOTICIA_2ANOS = ("https://www.iffarroupilha.edu.br/ultimas-noticias/item/49248-cursos-eja-ept-do-iffar-ter%C3%A3o-"
                 "dura%C3%A7%C3%A3o-de-dois-anos-a-partir-de-2027")
GERAL = "C-4774b908"
PRAZO = "2027-01-29"
FRASE_GRATIS = "Tanto as inscrições quanto os cursos são gratuitos."
FRASE_DATA = "As inscrições ocorrerão de 16 de novembro de 2026 até 29 de janeiro de 2027."
FRASE_INSCR = ("A inscrição consiste unicamente no preenchimento do formulário de inscrição, disponível no Anexo IV deste "
               "edital, que poderá ser entregue no campus ou ser encaminhado por e-mail.")
FRASE_SEM_PROVA = "Neste processo seletivo não haverá prova."
FRASE_CLASSIF = ("A classificação do candidato considerará os seguintes critérios, observando a seguinte ordem: 1º) Candidato "
                 "de maior idade (ano/mês/dia). 2º) Candidato com maior tempo afastado da escola. 3º) Candidato com menor "
                 "renda familiar.")
FRASE_IDADE = "Ter, no mínimo, 18 anos de idade completos até a data final da confirmação de vaga"
FRASE_ESC = "Ter concluído o Ensino Fundamental ou estudos equivalentes"
FRASE_TURNO = "Todos os cursos são ofertados no turno da noite."
FRASE_2ANOS = "as turmas dos cursos EJA/EPT que iniciarem no próximo ano já terão duração prevista de dois anos"
FRASE_COTAS = ("O IFFar destina 35% das vagas à ampla concorrência, 5% a pessoas com deficiência (PcD) sem vínculo com escola "
               "pública e 60% a candidatos que cursaram integralmente o Ensino Fundamental em escolas públicas ou escolas "
               "comunitárias do campo conveniadas com o poder público.")
DOCUMENTOS = ("carteira de identidade e CPF, certidão de nascimento ou de casamento, comprovante de residência, comprovante "
              "de conclusão do ensino fundamental (histórico completo), requerimento de matrícula (Anexo VII do edital), "
              "laudo médico para quem concorre à cota de pessoas com deficiência")
# campus, cidade, curso, vagas, endereço (Anexo III), e-mail do campus (Anexo III), necessidades
CURSOS = [
    ("Alegrete", "Técnico em Agroindústria", 30, "RS 377, Km 27, Passo Novo", "cra.al@iffarroupilha.edu.br",
     "profissao, alimentacao"),
    ("Jaguari", "Técnico em Comércio", 35, "BR 287, Km 360, Estrada do Chapadão", "cra.ja@iffarroupilha.edu.br",
     "profissao"),
    ("Júlio de Castilhos", "Técnico em Alimentos", 35,
     "RS 527, Estrada de Acesso Secundário a Tupanciretã, Distrito São João do Barro Preto",
     "processo.seletivo.jc@iffarroupilha.edu.br", "profissao, alimentacao"),
    ("Santa Rosa", "Técnico em Alimentos", 35, "Av. Cel. Bráulio de Oliveira, 1400, Bairro Central",
     "cra.sr@iffarroupilha.edu.br", "profissao, alimentacao"),
    ("São Borja", "Técnico em Gastronomia", 30, "Rua Otaviano Castilho Mendes, 355", "sra.sb@iffarroupilha.edu.br",
     "profissao, alimentacao"),
    ("Uruguaiana", "Técnico em Comércio", 35, "Rua Monteiro Lobato, 4442, Bairro Cabo Luís Quevedo",
     "cra.ug@iffarroupilha.edu.br", "profissao"),
]


def montar(necessidades_validas=None):
    linhas = []
    for cidade, curso, vagas, endereco, email, nec in CURSOS:
        titulo = f"{curso} integrado ao ensino médio (EJA) – IFFar Campus {cidade}"
        cid = "C-" + hashlib.sha1((EDITAL + "|" + titulo.lower()).encode("utf-8")).hexdigest()[:8]
        if necessidades_validas is not None:
            nec = ", ".join(n for n in nec.split(", ") if n in necessidades_validas) or "profissao"
        desc = (f"Curso técnico gratuito do IFFar em {cidade} para quem tem 18 anos ou mais e ainda não terminou o ensino "
                f"médio: faz o ensino médio e o curso de {curso} ao mesmo tempo (EJA). São {vagas} vagas, com aulas "
                f"presenciais à noite, no Campus {cidade} ({endereco}). As turmas de 2027 têm duração prevista de dois "
                f"anos. Não há prova: a classificação é por maior idade, depois por mais tempo afastado da escola e "
                f"depois por menor renda familiar. 60% das vagas são para quem fez todo o ensino fundamental em escola "
                f"pública e 5% para pessoas com deficiência.")
        como = (f"1. Até 29/01/2027, preencha o formulário de inscrição (Anexo IV do edital). O botão abre a página do "
                f"edital, onde o formulário está para baixar.\n"
                f"2. Entregue o formulário no Campus {cidade} ({endereco}) ou envie por e-mail para {email}. A inscrição é "
                f"gratuita.\n"
                f"3. A lista de convocados sai em 01/02/2027 em iffarroupilha.edu.br/editais.\n"
                f"4. De 1 a 5/02/2027, leve os documentos ao campus, pessoalmente. Quem não puder ir pode mandar outra "
                f"pessoa com uma procuração simples (modelo no edital).\n"
                f"5. O resultado preliminar sai em 11/02/2027 e o definitivo em 15/02/2027.")
        evid = " | ".join([
            f"gratuito: «{FRASE_GRATIS}» ({NOTICIA}; notícia oficial do IFFar de 16/11/2026, lida no Chrome a {HOJE})",
            f"abertura: «{FRASE_DATA}» ({EDITAL}, item 3.1)",
            f"data: «{FRASE_DATA}» ({EDITAL}, item 3.1)",
            f"inscrição: «{FRASE_INSCR}» ({EDITAL}, item 3.2)",
            f"seleção: «{FRASE_SEM_PROVA}» (item 5.1); «{FRASE_CLASSIF}» (item 6.1)",
            f"idade: «{FRASE_IDADE}» ({EDITAL}, item 1.2)",
            f"escolaridade: «{FRASE_ESC}» ({EDITAL}, item 1.2)",
            f"turno: «{FRASE_TURNO}» ({NOTICIA}); Anexo II do edital: «{curso} - Noturno»",
            f"duração: «{FRASE_2ANOS}» ({NOTICIA_2ANOS}; notícia oficial de 10/12/2026)",
            f"vagas reservadas: «{FRASE_COTAS}» ({NOTICIA}; edital, item 2.1)",
        ])
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENTIDADE, "Link": EDITAL, "Local": "BR-RS",
            "Modalidade": "presencial", "País": "BR", "Região": "Rio Grande do Sul", "Cidade": cidade,
            "Descrição": desc, "Necessidades": nec, "Perfis": "todos",
            "Requisitos": ("Ter concluído o ensino fundamental ou estudos equivalentes.\nNão ter concluído o ensino médio.\n"
                           "Ter, no mínimo, 18 anos de idade completos até a data final da confirmação de vaga."),
            "Inscrições até": PRAZO, "Duração": "2 anos", "Link verificado": "SIM", "Primeiro visto": HOJE,
            "Última verificação": HOJE, "Origem": "navegador (Chrome)",
            "Notas": (f"{HOJE}: criado pelo passo iffar_eja_2027.py a partir do Edital n.º 419/2026 do IFFar ({EDITAL}) e da "
                      f"notícia oficial de 16/11/2026, lidos no Chrome. Substitui o cartão geral {GERAL} (M8). Entra pela "
                      f"I5 por decisão do responsável (01/01/2027): classificação por idade, tempo fora da escola e renda."),
            "Como me inscrever": como, "Documentos pedidos": DOCUMENTOS,
            "Nota da verificação": f"{HOJE}: verificado no Chrome: página do edital, PDF do edital e notícias do IFFar.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
            "Evidência": evid,
            "Campos comprovados": "gratuito, abertura, data, idade, escolaridade, turno, duração, documentos",
            "Mudança a rever": "FALSE",
            "O que falta confirmar": "O edital não diz o dia do início das aulas nem fala de certificado.",
            "Idade mínima": "18", "Escolaridade mínima": "Ensino fundamental completo", "Turno": "Noite",
            "Página do curso": EDITAL, "Destino do link": "pagina",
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
        print(" ", c["ID"], c["Título"], "|", c["Inscrições até"])
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Requisitos", "Como me inscrever", "Documentos pedidos", "Evidência")
                   if (r.get(k) or "") != c[k]}
            if mud:
                alteracoes.append((r["_linha"], mud))
        if r.get("ID") == GERAL and (r.get("Estado") or "") != "Oculto":
            alteracoes.append((r["_linha"], {
                "Estado": "Oculto", "Mudança a rever": "FALSE",
                "Notas": (r.get("Notas") or "") + f"\n{HOJE}: Oculto: substituído pelos seis cursos do Edital 419/2026, "
                                                  f"um por campus (passo iffar_eja_2027.py; M8)."}))
            print(f"  {GERAL}: passa a Oculto (estava «{r.get('Estado')}»).")
    print(f"Linhas já gravadas a atualizar: {len(alteracoes)}.")
    if ensaio:
        print(feitos[0]["Descrição"])
        print(feitos[0]["Como me inscrever"])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    if alteracoes or novos:
        base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
