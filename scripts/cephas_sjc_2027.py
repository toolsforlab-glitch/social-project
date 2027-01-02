"""Cephas (Fundhas, Prefeitura de São José dos Campos): quatro cursos gratuitos a distância, 1.º semestre de 2027.

Fonte pública (não precisa de F13). Achado na varredura F14 e publicado com o OK do responsável («Concordo com as tuas
sugestões de publicações», 02/01/2027). Uma linha por curso (M8). O botão abre a notícia oficial do Cephas, que tem a
ligação para a inscrição no Qualifica São José (M34). Notícia lida a 02/01/2027 (hora de Lisboa) a partir do computador
do responsável. Só para moradores da cidade (decisão de 02/01/2027, a partir de páginas oficiais da Prefeitura). ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base, DESCRICAO_RESUMO, HISTORICO, VERIFICACAO_INICIAL, registo_historico

HOJE = "2027-01-02"
ENTIDADE = "Cephas – Colégio de Educação Profissional Hélio Augusto de Souza (Fundhas, Prefeitura de São José dos Campos)"
NOTICIA = "https://cephas.org.br/index.php/2026/12/14/cephas-oferece-2-mil-vagas-em-cursos-gratuitos-a-distancia/"
F_GRATIS = ("abre no dia 15 de dezembro as inscrições para 2 mil vagas em quatro cursos gratuitos de qualificação "
            "profissional na modalidade de Educação a Distância (EaD)")
F_PRAZO = "As inscrições ficam abertas até 31 de janeiro de 2027, ou enquanto houver vagas"
F_INICIO = "As aulas começam no dia 3 de fevereiro de 2027"
# curso, horas, idade mínima, escolaridade, necessidades, frase
CURSOS = [
    ("Cuidador de Idoso", 160, 18, "Ensino fundamental completo", "profissao",
     "O curso de Cuidador de Idoso possui carga horária de 160 horas e é destinado a pessoas com 18 anos ou mais e "
     "ensino fundamental completo"),
    ("Canva Básico", 40, 16, "Ensino fundamental completo", "digital, profissao",
     "Já o curso de Canva Básico, com 40 horas, é voltado a pessoas a partir de 16 anos com ensino fundamental completo"),
    ("Segurança e Medicina do Trabalho", 40, 18, "Ensino médio completo", "profissao",
     "Também com 40 horas, o curso de Segurança e Medicina do Trabalho é destinado a maiores de 18 anos com ensino "
     "médio completo"),
    ("Gestão de Qualidade", 40, 16, "Ensino fundamental completo", "profissao",
     "A quarta opção é Gestão de Qualidade, também com 40 horas, para pessoas a partir de 16 anos com ensino "
     "fundamental completo"),
]


def montar():
    linhas = []
    for curso, horas, imin, esc, nec, frase in CURSOS:
        cid = "C-" + hashlib.sha1(f"cephas|2027.1|{curso}".lower().encode("utf-8")).hexdigest()[:8]
        desc = (f"Curso gratuito a distância do Cephas, colégio da Prefeitura de São José dos Campos, com {horas} horas. "
                f"Para moradores de São José dos Campos que têm {imin} anos ou mais e {esc.lower()}. Inscrições até 31/01/2027 ou enquanto houver vagas "
                f"(500 vagas). As aulas começam a 03/02/2027.")
        como = ("1. O botão abre a notícia oficial do Cephas sobre os quatro cursos.\n"
                "2. Na notícia, clique em «Qualifica São José» para abrir a inscrição, no site da Prefeitura.\n"
                f"3. Escolha o curso «{curso}» e faça a inscrição até 31/01/2027 ou enquanto houver vagas. "
                "A inscrição é para moradores de São José dos Campos.\n"
                "4. As aulas começam a 03/02/2027.")
        evid = " | ".join([
            f"gratuito: «{F_GRATIS}» ({NOTICIA}; lido a {HOJE})",
            f"data: «{F_PRAZO}» ({NOTICIA})",
            f"início: «{F_INICIO}» ({NOTICIA})",
            f"duração: «{frase}» ({NOTICIA})",
            f"idade: «{frase}» ({NOTICIA})",
            f"vagas: «São 500 vagas para cada curso» ({NOTICIA})",
        ])
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": f"{curso} (a distância) – Cephas", "Entidade": ENTIDADE,
            "Link": NOTICIA, "Local": "BR-SP", "Modalidade": "online", "País": "BR", "Região": "São Paulo",
            "Cidade": "São José dos Campos", "Descrição": desc, "Origem da descrição": DESCRICAO_RESUMO,
            "Necessidades": nec, "Perfis": "todos", "Condição de acesso": "Morar em São José dos Campos (SP)",
            "Requisitos": f"Morar em São José dos Campos.\nTer {imin} anos ou mais.\n{esc}.", "Certificado": "desconhecido",
            "Inscrições até": "2027-01-31", "Início": "2027-02-03", "Duração": f"{horas} horas", "Turno": "",
            "Idade mínima": str(imin), "Escolaridade mínima": esc,
            "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "cephas_sjc",
            "Notas": (f"{HOJE}: criado pelo passo cephas_sjc_2027.py a partir da notícia oficial do Cephas, de 14/12/2026 "
                      f"({NOTICIA}). Fonte pública (Prefeitura de São José dos Campos). A inscrição é em "
                      "servicos.sjc.sp.gov.br/qualifica/inscricao.aspx (página não aberta)."),
            "Como me inscrever": como,
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{HOJE}: lida a notícia oficial no site do Cephas.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": evid,
            "Campos comprovados": "gratuito, data, início, duração, idade, vagas",
            "O que falta confirmar": ("A notícia não diz se há certificado. Falta ler o pré-requisito de morador na "
                                      "página de inscrição de cada curso desta rodada."),
            "Página do curso": NOTICIA, "Destino do link": "pagina",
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
        print(" ", c["ID"], c["Título"], "|", c["Duração"])
    if ensaio:
        print(feitos[0]["Descrição"])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Cephas", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
