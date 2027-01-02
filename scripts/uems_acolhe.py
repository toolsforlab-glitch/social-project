"""UEMS Acolhe: «Português para Migrantes Internacionais: Módulo Acolhimento» (Universidade Estadual de Mato Grosso do Sul).

Fonte pública (F1). Achado na varredura de coletivos por estado (01/01/2027). Uma linha por cidade (M8, M14), com os polos
e horários da página. A página mostra os polos do 2.º semestre de 2026 (aulas desde setembro de 2026) e diz «As inscrições
on-line estão abertas», sem link visível no texto: o cartão manda falar com o programa. Rever quando sair 2027.
Página lida a 01/01/2027 a partir do computador do responsável. ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-01"
URL = "https://www.uems.br/pro-reitoria/proec/UEMS-Acolhe"
ENTIDADE = "Universidade Estadual de Mato Grosso do Sul (UEMS) – Programa UEMS Acolhe"
# cidade: polos (nome, endereço, horário) do 2.º semestre de 2026
POLOS = {
    "Campo Grande": [
        ("Ashabra", "Comunidade Divino Espírito Santo, Rua Coleta Ana de Góis, 46, Rita Vieira", "quarta, 19h às 21h30"),
        ("CAM – Centro de Atendimento ao Migrante", "Rua Padre João Crippa, 3115, São Francisco", "quarta, 19h às 21h30"),
        ("Funsat", "Rua 14 de Julho, 992, Vila Glória", "quarta, 19h às 21h30"),
        ("Guanandi", "Avenida Marechal Deodoro, 1735, Guanandi", "quarta, 19h às 21h30"),
        ("Ministério do Trabalho e Emprego", "Rua Treze de Maio, 3214, Centro", "quarta, 9h às 11h30 e 14h às 16h30"),
        ("Funtrab", "Rua Treze de Maio, 2773, Centro", "quarta, 9h às 11h30 e 14h às 16h30"),
        ("Conexión", "Rua Gen. Bertoldo Klinger, 646, Vila Nossa Senhora das Graças", "quarta, 14h às 16h30"),
    ],
    "Cassilândia": [("Escola Municipal Amin José", "Rua Laudemiro Ferreira de Freitas, 800, Centro", "sábado, 14h às 16h30")],
    "Corumbá": [("Sebrae", "Avenida Rio Branco, 1180, Universitário", "quarta, 19h às 21h30")],
    "Dourados": [
        ("Paróquia São José Operário", "Rua Joaquim Teixeira Alves, 765, Centro", "quarta, 19h às 21h30"),
        ("Paróquia Nossa Senhora de Fátima", "Rua Cel. Ponciano, 3020, Vila Alba", "quarta, 14h às 16h30"),
        ("Escola Estadual Profa. Floriana Lopes", "Travessa S, 2935, Izidro Pedroso", "quarta, 19h às 21h30"),
        ("Central de Atendimento aos Imigrantes", "Rua João Rosa Góes, 395, Centro", "quarta, 9h às 11h30"),
        ("Funtrab", "Av. Weimar Gonçalves Torres, 2548, Centro", "quarta, 9h às 11h30 e 14h às 16h30"),
    ],
    "Naviraí": [("UEMS", "Rua Emílio Mascoli, 275", "quarta, 19h às 21h30")],
    "Nova Andradina": [("UEMS", "Rua Walter Hubacher, 138, Vila Beatriz", "sábado, 14h às 16h30")],
    "Sidrolândia": [("Instituto Cultural e Musical Leão de Judá", "Travessa Três, 65, São Bento",
                     "quarta, 9h às 11h30 e 19h às 21h30")],
}
F_GRATIS = "Não há nenhuma taxa de inscrição ou mensalidade, o curso é completamente gratuito."
F_QUEM = ("Todos os migrantes internacionais podem ter acesso ao curso. Não são impeditivos para inscrição: - A ausência de "
          "documentos; - A situação migratória (migrante, apátrida, refugiado, etc.); - A nacionalidade.")
F_CERT = ("O certificado do curso pode ser usado como certificado oficial de proficiência")
F_INSCR = "A partir do preenchimento de uma ficha de inscrição disponibilizada on-line e também nos Polos de aulas."


def turno(polos):
    t = []
    for _, _, h in polos:
        if h.replace("19h", "") .find("9h") >= 0 and "Manhã" not in t:
            t.append("Manhã")
        if "14h" in h and "Tarde" not in t:
            t.append("Tarde")
        if "19h" in h and "Noite" not in t:
            t.append("Noite")
    return ", ".join(x for x in ("Manhã", "Tarde", "Noite") if x in t)


def montar():
    linhas = []
    for cidade, polos in POLOS.items():
        cid = "C-" + hashlib.sha1(f"uems-acolhe|{cidade.lower()}".encode("utf-8")).hexdigest()[:8]
        lista = "\n".join(f"– {n} ({e}): {h}" for n, e, h in polos)
        como = ("1. Fale com o programa UEMS Acolhe: WhatsApp (67) 3901-1888 ou e-mail uemsacolhe@uems.br, e pergunte pela "
                "próxima turma na sua cidade.\n"
                "2. A inscrição é por uma ficha, on-line ou no próprio polo de aulas. Não ter documentos não impede a "
                "inscrição.\n"
                "3. O botão abre a página do programa, com os polos e as perguntas frequentes.\n\n"
                f"Polos em {cidade} no 2.º semestre de 2026 (os de 2027 ainda não saíram):\n{lista}")
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": f"Português para Migrantes Internacionais – {cidade}",
            "Entidade": ENTIDADE, "Link": URL, "Local": "BR-MS", "Modalidade": "presencial", "País": "BR",
            "Região": "Mato Grosso do Sul", "Cidade": cidade,
            "Descrição": ("Curso gratuito de português como língua de acolhimento para migrantes internacionais, do "
                          "programa UEMS Acolhe. Tem 60 horas, com uma aula por semana, e dá certificado, que pode ser "
                          "usado como prova de proficiência em português. Qualquer migrante pode participar: a falta de "
                          "documentos, a situação migratória e a nacionalidade não impedem a inscrição."),
            "Origem da descrição": DESCRICAO_RESUMO, "Necessidades": "portugues", "Perfis": "todos",
            "Condição de acesso": "Migrantes internacionais", "Requisitos": "Ser migrante internacional.",
            "Certificado": "sim", "Inscrições até": "", "Início": "", "Duração": "60 horas", "Turno": turno(polos),
            "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "uems_acolhe",
            "Notas": (f"{HOJE}: criado pelo passo uems_acolhe.py a partir da página do programa ({URL}), lida a partir do "
                      f"computador do responsável. Polos e horários do 2.º semestre de 2026; a página diz «As inscrições "
                      f"on-line estão abertas». Rever quando saírem as turmas de 2027."),
            "Como me inscrever": como,
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{HOJE}: lida a página do programa UEMS Acolhe no site da UEMS.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
            "Evidência": (f"gratuito: «{F_GRATIS}» ({URL}; lido a {HOJE}) | certificado: «{F_CERT}» ({URL}) | duração: "
                          f"«Carga horária: 60 horas» ({URL}) | situação: «Link das inscrições: As inscrições on-line estão "
                          f"abertas.» ({URL}) | inscrição: «{F_INSCR}» ({URL}) | quem: «{F_QUEM}» ({URL})"),
            "Campos comprovados": "gratuito, certificado, duração, situação",
            "O que falta confirmar": ("Os polos e horários são os do 2.º semestre de 2026; as turmas de 2027 ainda não "
                                      "estão na página."),
            "Página do curso": URL, "Destino do link": "pagina",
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
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in tabela:
        c = por_id.get(r.get("ID"))
        if c:
            mud = {k: c[k] for k in ("Descrição", "Como me inscrever", "Evidência", "Turno") if (r.get(k) or "") != c[k]}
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
        base.acrescentar(HISTORICO, [registo_historico(c, "UEMS Acolhe", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
