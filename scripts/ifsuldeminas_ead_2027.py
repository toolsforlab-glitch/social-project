"""IFSULDEMINAS, Edital 246/2026: cursos técnicos subsequentes EaD do 1.º semestre de 2027, por sorteio (31/12/2026).

Edital (Retificação 1) lido no Chrome com scripts/navegador/ler_pdf.js; os Quadros 1 a 6 (vagas por polo) estão em
estado/ifsuldeminas_ead_2027_1.txt, conferidos por soma de verificação. 13 ofertas em 6 campi, 6.010 vagas em 99 polos
(MG e 4 polos em SP). Um curso por campus e curso (M8); o de Recursos Humanos do Campus Carmo de Minas fica em dois, um
com os polos de Minas e outro com os de São Paulo, porque a cidade do cartão é procurada no estado do curso.
Regras: instituto federal (F6; frase da LDB, art. 3.º, VI); sorteio (I5); taxa de R$ 10,00 com pedido de isenção até
08/01/2027 (E12: o curso fica até esse dia, com o valor e a isenção no cartão).
Idempotente (não repete IDs). ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import json
import os
import re
import unicodedata

from base import Base

HOJE = "2026-12-31"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "estado", "ifsuldeminas_ead_2027_1.txt")
HASH = 872105004
PAGINA = "https://vestibular.ifsuldeminas.edu.br/edital/412"
EDITAL = ("https://portal.ifsuldeminas.edu.br/attachments/article/7715/Edital%20246_2026%20-%20T%C3%A9cnicos%20"
          "Subsequentes%20EaD%20-%201%C2%BA%20sem%202027%20-%20Retifica%C3%A7%C3%A3o%201.pdf")
LDB = "https://www.planalto.gov.br/ccivil_03/leis/l9394.htm"
ENTIDADE = "Instituto Federal do Sul de Minas Gerais (IFSULDEMINAS)"
PRAZO_ISENCAO = "2027-01-08"

FRASE_SORTEIO = "Neste edital serão ofertadas vagas para ingresso por meio de Sorteio Eletrônico."
FRASE_DATAS = ("As inscrições estarão abertas e poderão ser realizadas no período de 23 de novembro de 2026, a partir das "
               "14h, até 20 de janeiro de 2027, às 17h59")
FRASE_ISENCAO = ("O período para solicitação de isenção da taxa de inscrição será de 23 de novembro de 2026, a partir das "
                 "14h, até 08 de janeiro de 2027, às 17h59.")
# Auditoria de 01/01/2027 (itens 8.1, 8.2, 8.3.1 e 8.9 do edital, conferidos no Chrome): bolsa integral, documentos que
# também valem, a isenção depende de aprovação e a taxa paga não é devolvida.
AVISO = ("A inscrição custa R$ 10,00. Até 08/01/2027 dá para pedir isenção: quem tem renda familiar de até 1,5 salário "
         "mínimo por pessoa e fez o ensino fundamental em escola pública, ou em escola particular com bolsa integral. "
         "Quem paga a taxa pode se inscrever até 20/01/2027.")
FRASE_ISENCAO_QUEM = ("ter concluído ou estar cursando o Ensino Fundamental em escola da rede pública ou com bolsa integral "
                      "em escola da rede privada")
FRASE_NAO_DEVOLVE = ("O valor referente ao pagamento da taxa de inscrição realizado antes da divulgação dos resultados de "
                     "pedidos de isenção não será devolvido pelo IFSULDEMINAS")
FRASE_TAXA = "O valor da taxa de inscrição deste edital é de R$10,00 (dez reais)"
FRASE_ESC = ("Para ingressar nos cursos técnicos subsequentes deste edital, é obrigatório ter concluído o Ensino Médio "
             "até a data da solicitação de matrícula.")
FRASE_EAD = "ofertados na modalidade à distância - EaD"
FRASE_PRESENCIAL = ("Todos os cursos possuem 20% (vinte por cento) das notas das disciplinas distribuídos em atividades "
                    "avaliativas a serem executadas de modo presencial, por meio de encontros formativos realizados nos "
                    "Polos de Apoio Presencial")

# Quadros 7, 8 e item 5.6 do edital: sorteio, matrícula da 1.ª chamada e início das aulas, por campus.
CAMPUS = {
    "CARMO DE MINAS": ("Carmo de Minas", "19/02/2027, às 10h", "de 26/02 a 08/03/2027", "2027-04-26"),
    "INCONFIDENTES": ("Inconfidentes", "02/02/2027, às 10h", "de 03/02 a 15/02/2027", "2027-03-15"),
    "MACHADO": ("Machado", "10/02/2027, às 10h", "de 15/02 a 26/02/2027", "2027-04-05"),
    "MUZAMBINHO": ("Muzambinho", "10/02/2027, às 10h", "de 15/02 a 22/02/2027", ""),
    "PASSOS": ("Passos", "03/02/2027, às 10h", "de 11/02 a 22/02/2027", "2027-04-01"),
    "POÇOS DE CALDAS": ("Poços de Caldas", "02/02/2027, às 10h", "de 03/02 a 15/02/2027", "2027-03-15"),
}
POLOS_SP = {"Bragança Paulista", "Botucatu", "Diadema", "São João da Boa Vista"}
NECESSIDADES = {"Desenvolvimento de Sistemas": "tecnologia, profissao", "Informática": "tecnologia, profissao",
                "Manutenção e Suporte de Informática": "tecnologia, profissao",
                "Geoprocessamento": "tecnologia, profissao"}
NUMEROS = {2: "dois", 3: "três", 4: "quatro", 5: "cinco", 6: "seis", 7: "sete", 8: "oito", 9: "nove", 10: "dez", 11: "onze", 12: "doze", 13: "treze"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().replace("'", " ").replace("-", " ")
    return " ".join(re.sub(r"[^A-Z ]", "", s).split())


def ler_dados():
    corpo = [l.rstrip("\n") for l in open(DADOS, encoding="utf-8") if l.strip() and not l.startswith("# ")]
    h = 5381
    for ch in "\n".join(corpo):
        h = ((h * 33) ^ ord(ch)) & 0xFFFFFFFF
    if h != HASH:
        raise SystemExit(f"Soma de verificação diferente ({h}); o ficheiro mudou.")
    ofertas = []
    for l in corpo:
        campus, curso, meses, polos = l.split("|")
        ofertas.append((campus, curso, int(meses), [(p.split(":")[0], int(p.split(":")[1])) for p in polos.split(";")]))
    return ofertas


def milhar(n):
    return f"{n:,}".replace(",", ".")


def texto_vagas(polos):
    total = sum(v for _, v in polos)
    if len(polos) == 1:
        return f"São {milhar(total)} vagas, com o polo em {polos[0][0]}"
    vs = {v for _, v in polos}
    if len(vs) == 1:
        return f"São {milhar(total)} vagas, {vs.pop()} em cada um dos {NUMEROS.get(len(polos), len(polos))} polos"
    maior = max(polos, key=lambda p: p[1])
    outros = [v for p, v in polos if p != maior[0]]
    if len(set(outros)) == 1 and maior[1] > 3 * outros[0]:
        return (f"São {milhar(total)} vagas: {milhar(maior[1])} no polo de {maior[0]} e {outros[0]} em cada um dos "
                f"outros {NUMEROS.get(len(outros), len(outros))} polos")
    return f"São {milhar(total)} vagas em {NUMEROS.get(len(polos), len(polos))} polos (de {min(vs)} a {max(vs)} por polo)"


def montar():
    munis = json.load(open(os.path.join(RAIZ, "docs", "dados", "municipios.json"), encoding="utf-8"))
    cursos = []
    for campus, curso, meses, polos in ler_dados():
        nome_campus, sorteio, matricula, inicio = CAMPUS[campus]
        grupos = [("MG", [p for p in polos if p[0] not in POLOS_SP]), ("SP", [p for p in polos if p[0] in POLOS_SP])]
        for uf, ps in grupos:
            if not ps:
                continue
            for p, _ in ps:
                if norm(p) not in {norm(n) for n in munis[uf]}:
                    raise SystemExit(f"Polo sem município no IBGE ({uf}): {p}")
            sufixo = " (polos em São Paulo)" if uf == "SP" else ""
            titulo = (f"Técnico em {curso} a distância (para quem já tem o ensino médio) – IFSULDEMINAS Campus "
                      f"{nome_campus}{sufixo}")
            cid = "C-" + hashlib.sha1((PAGINA + "|" + titulo.lower()).encode("utf-8")).hexdigest()[:8]
            cidades = ", ".join(p for p, _ in ps)
            desc = (f"Curso técnico gratuito em {curso}, a distância, para quem já terminou o ensino médio, do Instituto "
                    f"Federal do Sul de Minas (Campus {nome_campus}). Uma parte das notas (20%) vem de atividades nos "
                    f"encontros presenciais do polo. {texto_vagas(ps)}. Dura {meses} meses. "
                    f"As vagas são preenchidas por sorteio eletrônico, sem prova.")
            como = ("1. Na página do edital, clique em «Iniciar Inscrição» e entre com a sua conta gov.br (com o seu "
                    "próprio CPF). O curso e o polo escolhem-se durante a inscrição.\n"
                    "2. A inscrição custa R$ 10,00 (Pix, cartão ou boleto GRU). Quem paga a taxa pode se inscrever até "
                    "20/01/2027, às 17h59.\n"
                    "3. Para não pagar, peça a isenção até 08/01/2027, às 17h59, no próprio sistema de inscrição. Pode "
                    "pedir quem tem renda familiar de até 1,5 salário mínimo por pessoa (R$ 2.431,50) e fez ou faz o "
                    "ensino fundamental em escola pública, ou em escola particular com bolsa integral.\n"
                    "4. Para o pedido, envie dois documentos em PDF. Um da escola: histórico escolar, ou declaração de que "
                    "fez todo o ensino fundamental em escola pública, ou comprovante da bolsa integral. Um do CadÚnico: "
                    "Folha Resumo ou Comprovante de Cadastro, atualizado nos últimos 2 anos.\n"
                    "5. Não pague a taxa enquanto espera a resposta: o valor pago não é devolvido. Se o pedido for negado, "
                    "pode recorrer. Se continuar negado, é preciso pagar para participar.\n"
                    f"6. Só entram no sorteio as inscrições «Confirmadas». O sorteio do Campus {nome_campus} é a "
                    f"{sorteio}; a matrícula da 1.ª chamada é {matricula}, pela internet.")
            evid = " | ".join([
                f"gratuito: «gratuidade do ensino público em estabelecimentos oficiais» ({LDB}, art. 3.º, VI; instituto "
                f"federal, F6)",
                f"data: «{FRASE_DATAS}» ({EDITAL}, item 5.2; lido no Chrome a {HOJE})",
                f"taxa: «{FRASE_TAXA}» (item 7.1); isenção: «{FRASE_ISENCAO}» (item 5.2); «{FRASE_ISENCAO_QUEM}» (item "
                f"8.1, b); «{FRASE_NAO_DEVOLVE}» (item 8.9)",
                f"vagas: «{FRASE_SORTEIO}» (item 1.4)",
                f"escolaridade: «{FRASE_ESC}» (item 4.1)",
                f"internet: «{FRASE_EAD}» (item 1.1); presencial: «{FRASE_PRESENCIAL}» (item 1.5)",
            ])
            cursos.append({
                "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENTIDADE, "Link": PAGINA,
                "Local": f"BR-{uf}", "Modalidade": "misto", "País": "BR",
                "Região": "São Paulo" if uf == "SP" else "Minas Gerais", "Cidade": cidades, "Descrição": desc,
                "Necessidades": NECESSIDADES.get(curso, "profissao"), "Perfis": "todos",
                "Requisitos": ("Ter concluído o ensino médio até a data da solicitação de matrícula.\n"
                               "Ter CPF próprio e conta gov.br.\n"
                               "Ir aos encontros presenciais no polo escolhido (20% das notas)."),
                "Inscrições até": PRAZO_ISENCAO, "Duração": f"{meses} meses", "Início": inicio,
                "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE,
                "Origem": "navegador (Chrome)",
                "Notas": (f"{HOJE}: criado pelo passo ifsuldeminas_ead_2027.py a partir do Edital 246/2026 (Retificação 1) "
                          f"do IFSULDEMINAS ({EDITAL}), lido no Chrome (quadros em estado/ifsuldeminas_ead_2027_1.txt). "
                          "As inscrições vão até 20/01/2027, mas pela E12 o cartão fica só até 08/01, último dia do "
                          "pedido de isenção da taxa."),
                "Como me inscrever": como,
                "Nota da verificação": f"{HOJE}: verificado no Chrome: página do edital ({PAGINA}) e edital em PDF.",
                "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                "Falhas seguidas do link": "0", "Evidência": evid,
                "Campos comprovados": "gratuito, data, vagas, escolaridade, internet", "Mudança a rever": "FALSE",
                "O que falta confirmar": "O edital não diz em que dias são os encontros presenciais no polo.",
                "Escolaridade mínima": "Ensino médio completo", "Precisa de internet": "Sim",
                "Página do curso": PAGINA, "Destino do link": "pagina",
                "Aviso no site": AVISO,
            })
    return cursos


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    cursos = montar()
    print(f"Lista: {len(cursos)} cursos, {sum(len(c['Cidade'].split(', ')) for c in cursos)} polos.")
    base = Base()
    ids = {r.get("ID") for r in base.tabela("Cursos")}
    novos = [c for c in cursos if c["ID"] not in ids]
    print(f"Novos: {len(novos)}.")
    for c in novos:
        print(" ", c["ID"], c["Título"], "|", c["Cidade"][:60])
    # Linhas já gravadas: os textos da taxa e da isenção seguem a versão atual (auditoria de 01/01/2027).
    por_id = {c["ID"]: c for c in cursos}
    alteracoes = []
    for r in base.tabela("Cursos"):
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Como me inscrever", "Aviso no site", "Evidência") if (r.get(k) or "") != c[k]}
            if mud:
                alteracoes.append((r["_linha"], mud))
    print(f"Textos da taxa e da isenção a atualizar em {len(alteracoes)} curso(s) já gravado(s).")
    if ensaio:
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
