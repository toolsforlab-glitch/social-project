"""IFNMG, Programa Acredita no Primeiro Passo, Montes Claros (MG): três cursos FIC gratuitos para quem está no CadÚnico (31/12/2026).

Editais da FADETEC (https://fadetec.org.br/editais-2026/), lidos no Chrome com scripts/navegador/ler_pdf_xy.js:
- n.º 1866/2026, Eletricista Instalador Predial e Fotovoltaico, 4 turmas de 40 vagas, inscrições prorrogadas até 01/02/2027
  (retificação de 28/12/2026 na mesma página);
- n.º 1930/2026, Mecânico de Manutenção de Ar-Condicionado, vagas remanescentes (turma 3: 22; turma 4: 40), até 04/01/2027;
- n.º 1948/2026, Pedreiro de Alvenaria, vagas remanescentes (turma 2: 16; turmas 3 e 4: 40), até 04/01/2027.
Os três: «Os cursos serão GRATUITOS», 160 horas, de segunda a quinta das 18h30 às 21h30, polo Village do Lago (IFNMG Campus
Montes Claros), ensino fundamental I completo, 18 anos ou mais, inscrição no CadÚnico, vagas por ordem de inscrição (I5),
60% das vagas de cada turma para mulheres, lanche nos dias de aula. Início previsto: janeiro de 2027 (sem dia).
Idempotente (não repete IDs). ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import hashlib
import os

from base import Base

HOJE = "2026-12-31"
PAGINA = "https://fadetec.org.br/editais-2026/"
ENTIDADE = "Instituto Federal do Norte de Minas Gerais (IFNMG) – Programa Acredita no Primeiro Passo"
FRASE_GRATIS = "Os cursos serão GRATUITOS e terão carga horária de 160h"
FRASE_ORDEM = "O preenchimento das vagas será por ordem de inscrição."
# O edital 1866 escreve no singular e com outro verbo:
FRASE_GRATIS_1866 = "O curso será GRATUITO e terá carga horária de 160h"
FRASE_ORDEM_1866 = "O preenchimento das vagas ocorrerá por ordem de inscrição"
FRASE_HORARIO = "As aulas serão realizadas presencialmente, de segunda a quinta-feira, das 18h30 às 21h30."
FRASE_LANCHE = "Será fornecido lanche aos estudantes nos dias de realização das aulas."
FRASE_IDADE = "tiverem idade igual ou superior a 18 (dezoito) anos na data da matrícula"
FRASE_ESC = "possuírem, no mínimo, o Ensino Fundamental I completo"
FRASE_MULHERES = ("serão reservados 60% (sessenta por cento) das vagas para candidatas do sexo feminino, considerando o "
                  "total de vagas ofertadas em cada turma")
CURSOS = [
    {"titulo": "Eletricista Instalador Predial e Fotovoltaico", "edital": "1866/2026",
     "pdf": "https://fadetec.org.br/wp-content/uploads/2026/11/Edital-1866-Selecao-de-discentes_-Eletricista-Instalador-Predial-e-Fotovoltaico.pdf",
     "form": "https://forms.gle/H23qyQRjRyPUXY8k7", "prazo": "2027-02-01", "prazo_txt": "01/02/2027",
     "prazo_frase": "Prorrogação do prazo de inscrição até o dia 01 de fevereiro de 2027",
     "gratis": FRASE_GRATIS_1866, "ordem": FRASE_ORDEM_1866,
     "vagas": "4 turmas de 40 vagas", "sobre": "instalação, montagem e manutenção de instalações elétricas prediais de baixa "
                                              "tensão e de sistemas fotovoltaicos", "nec": "profissao"},
    {"titulo": "Mecânico de Manutenção de Ar-Condicionado", "edital": "1930/2026",
     "pdf": "https://fadetec.org.br/wp-content/uploads/2026/12/SEI_2796479_Edital___REITORIA_1930.pdf",
     "form": "https://forms.gle/JKwp6mF3VL7hwrpX8", "prazo": "2027-01-04", "prazo_txt": "04/01/2027",
     "prazo_frase": "PERÍODO DE INSCRIÇÕES: 09/12/2026 a 04/01/2027",
     "vagas": "vagas que sobraram: 22 na turma 3 e 40 na turma 4", "sobre": "instalação e manutenção preventiva e corretiva "
                                                                         "de aparelhos de ar-condicionado", "nec": "profissao"},
    {"titulo": "Pedreiro de Alvenaria", "edital": "1948/2026",
     "pdf": "https://fadetec.org.br/wp-content/uploads/2026/12/SEI_2802660_Edital___REITORIA_1948.pdf",
     "form": "https://forms.gle/bz5e3Gs47cZxZi7X9", "prazo": "2027-01-04", "prazo_txt": "04/01/2027",
     "prazo_frase": "PERÍODO DE INSCRIÇÕES: 14/12/2026 a 04/01/2027",
     "vagas": "vagas que sobraram: 16 na turma 2 e 40 em cada uma das turmas 3 e 4", "sobre": "construção, reforma e "
                                                                                          "manutenção de edificações em alvenaria",
     "nec": "profissao"},
]

def montar():
    linhas = []
    for c in CURSOS:
        titulo = f"{c['titulo']} – IFNMG (Acredita no Primeiro Passo), Montes Claros"
        cid = "C-" + hashlib.sha1((PAGINA + "|" + titulo.lower()).encode("utf-8")).hexdigest()[:8]
        desc = (f"Curso de qualificação profissional gratuito de 160 horas, presencial, em Montes Claros: {c['sobre']}. "
                f"Para quem tem 18 anos ou mais, pelo menos o ensino fundamental I e está no CadÚnico. Aulas de segunda a "
                f"quinta, das 18h30 às 21h30, no polo Village do Lago (IFNMG Campus Montes Claros), com lanche. "
                f"{c['vagas'][:1].upper() + c['vagas'][1:]}, por ordem de inscrição; 60% das vagas de cada turma são para "
                f"mulheres. Início previsto em janeiro de 2027.")
        como = (f"1. Até {c['prazo_txt']}, inscreva-se no formulário on-line do edital (o botão abre o formulário) ou "
                f"presencialmente nos polos e nos CRAS de Montes Claros listados no edital n.º {c['edital']} (Quadro 3).\n"
                "2. Tenha à mão: documento com foto, CPF, histórico escolar ou declaração de conclusão do ensino "
                "fundamental I e o comprovante do CadÚnico (emitido nos últimos 12 meses, com o NIS).\n"
                "3. As vagas são preenchidas pela ordem da inscrição. A lista de classificação sai em "
                f"{PAGINA}; depois a equipe do curso entra em contato por e-mail ou WhatsApp para confirmar a matrícula.")
        evid = " | ".join([
            f"gratuito: «{c.get('gratis', FRASE_GRATIS)}» ({c['pdf']}, item 3.1; lido no Chrome a {HOJE})",
            f"abertura: «{c['prazo_frase']}» ({PAGINA})",
            f"data: «{c['prazo_frase']}» ({PAGINA})",
            f"vagas: «{c.get('ordem', FRASE_ORDEM)}» ({c['pdf']}, item 4.6); «{FRASE_MULHERES}» (item 3.2)",
            f"idade: «{FRASE_IDADE}» ({c['pdf']}, item 4.1.2)",
            f"escolaridade: «{FRASE_ESC}» ({c['pdf']}, item 4.1.1)",
            f"turno: «{FRASE_HORARIO}» ({c['pdf']}, item 3.7.1)",
            f"ajuda: «{FRASE_LANCHE}» ({c['pdf']}, item 3.4)",
        ])
        linhas.append({
            "ID": cid, "Estado": "Publicado", "Título": titulo, "Entidade": ENTIDADE, "Link": PAGINA, "Local": "BR-MG",
            "Modalidade": "presencial", "País": "BR", "Região": "Minas Gerais", "Cidade": "Montes Claros",
            "Descrição": desc, "Necessidades": c["nec"], "Perfis": "todos",
            "Condição de acesso": "Só para quem está inscrito no CadÚnico (ou recebe benefício dele)",
            "Requisitos": ("Ter pelo menos o ensino fundamental I completo.\nTer 18 anos ou mais na data da matrícula.\n"
                           "Ser beneficiário ou estar inscrito no Cadastro Único para Programas Sociais (CadÚnico)."),
            "Inscrições até": c["prazo"], "Duração": "160 horas", "Link verificado": "SIM", "Primeiro visto": HOJE,
            "Última verificação": HOJE, "Origem": "navegador (Chrome)",
            "Notas": (f"{HOJE}: criado pelo passo ifnmg_acredita_moc.py a partir do edital n.º {c['edital']} da FADETEC/IFNMG "
                      f"({c['pdf']}), lido no Chrome. Pedido na agenda (Montes Claros, 05/01/2027)."),
            "Como me inscrever": como,
            "Nota da verificação": f"{HOJE}: verificado no Chrome (VPN do Brasil): página de editais da FADETEC e edital em PDF.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": "0",
            "Evidência": evid, "Campos comprovados": "gratuito, abertura, data, vagas, idade, escolaridade, turno, ajuda",
            "Mudança a rever": "FALSE",
            "O que falta confirmar": "O edital não diz o dia do início (só «janeiro/2027») nem se dá certificado.",
            "Idade mínima": "18", "Escolaridade mínima": "5º ano do Ensino Fundamental", "Turno": "Noite",
            "Ajuda de custo ou transporte": "Lanche nos dias de aula", "Página do curso": c["form"],
            "Destino do link": "formulario",
        })
    return linhas


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    ids = {r.get("ID") for r in base.tabela("Cursos")}
    feitos = montar()
    novos = [c for c in feitos if c["ID"] not in ids]
    print(f"Cursos: {len(CURSOS)}. Novos: {len(novos)}.")
    # Linhas já gravadas: a evidência segue a versão atual (frases literais dos editais, 31/12/2026).
    por_id = {c["ID"]: c for c in feitos}
    alteracoes = []
    for r in base.tabela("Cursos"):
        c = por_id.get(r.get("ID"))
        if c and r.get("Evidência") != c["Evidência"]:
            alteracoes.append((r["_linha"], {"Evidência": c["Evidência"]}))
    print(f"Evidência a atualizar em {len(alteracoes)} curso(s) já gravado(s).")
    for c in novos:
        print(" ", c["ID"], c["Título"], c["Inscrições até"])
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if alteracoes:
        base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
