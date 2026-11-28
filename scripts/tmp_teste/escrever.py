"""Temporário (28/11/2026): EJA da rede estadual do Paraná (matrículas 2027 até 11/12/2026).
Frases vistas no navegador pelo Claude a 28/11; conferidas aqui por código quando a página abre a partir do GitHub."""
import sys
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, texto_de_html
from comum import baixar
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}


def conferir(url, frases):
    try:
        t = texto_de_html(baixar(url, timeout=40).decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        print("não abriu:", url, repr(e)[:120]); return f"vista no navegador a {hoje}; a página não abriu a partir do GitHub"
    falta = [k for k, v in frases.items() if not citacao_valida(v, t)]
    print(url, "falta:", falta)
    return f"conferida por código a {hoje}" if not falta else f"vista no navegador a {hoje} (por código faltou: {', '.join(falta)})"


SERV = "https://www.educacao.pr.gov.br/servicos/Educacao/Ensino-Medio/Matricular-se-na-Educacao-de-Jovens-e-Adultos-EJA-4EoVD53n"
AEN = "https://www.parana.pr.gov.br/aen/Noticia/EJA-reune-diferentes-caminhos-para-conclusao-dos-estudos-matriculas-vao-ate-1112"
PORTAL = "https://www.educacao.pr.gov.br/EJA-Seed"
Fs = {"idade": "Para se matricular no Ensino Fundamental é preciso 15 anos completos.",
      "idade2": "Para se matricular no Ensino Médio, 18 anos completos.",
      "onde": "Pessoalmente, em escolas que ofereçam EJA.",
      "gratuito": "Gratuito"}
Fa = {"data": "As matrículas para 2027 na Educação de Jovens e Adultos (EJA) da rede estadual de ensino já estão abertas e seguem até 11 de dezembro."}
T = "Matrícula 2027 na EJA da rede estadual do Paraná (ensino fundamental e médio)"
i = id_curso(SERV, T)
if i not in ids:
    vs, va = conferir(SERV, Fs), conferir(AEN, Fa)
    ev = ([f"{k}: «{x}» ({SERV}; {vs})" for k, x in Fs.items()] + [f"{k}: «{x}» ({AEN}; Agência Estadual de Notícias, 16/11/2026; {va})" for k, x in Fa.items()])
    base.acrescentar("Cursos", [{"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Governo do Estado do Paraná – Secretaria de Estado da Educação (Seed-PR)",
        "Link": SERV, "Página do curso": SERV, "Destino do link": "curso", "Local": "BR-PR", "Modalidade": "presencial", "País": "BR",
        "Região": "Paraná", "Cidade": "Todo o estado do Paraná",
        "Descrição": ("Para jovens e adultos que querem terminar o ensino fundamental (a partir de 15 anos) ou o ensino médio (a partir de "
                      "18 anos) na escola pública estadual do Paraná, em 2027. A matrícula é feita pessoalmente numa escola que ofereça EJA, "
                      "até 11 de dezembro de 2026. O ensino fundamental (6.º ao 9.º ano) leva pelo menos dois anos e o ensino médio pode ser "
                      "concluído em um ano e meio."),
        "Origem da descrição": "Resumo", "Necessidades": "escola", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "Ensino fundamental: 15 anos completos; ensino médio: 18 anos completos",
        "Idade mínima": 15, "Certificado": "desconhecido", "Inscrições até": "2026-12-11", "Início": "", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Não",
        "Notas": f"{hoje}: criado à mão pelo Claude (EJA do Paraná).",
        "Documentos": ("Originais e cópias: certidão de nascimento ou de casamento; fatura de energia elétrica recente (dos últimos dois "
                       "meses); histórico escolar; RG ou RNM / protocolo de refúgio; CPF. Menores de 18 anos: declaração de vacinação e CPF "
                       "da mãe, do pai ou do responsável."),
        "Como me inscrever": ("1. No portal da EJA da Seed-PR, na aba «Quais escolas ofertam», encontre uma escola que ofereça o curso que quer.\n"
                              "2. Até 11/12/2026, vá a essa escola com os documentos (originais e cópias).\n"
                              "3. Na escola, pergunte pelas vagas e pelo horário das aulas."),
        "Nota da verificação": f"{hoje}: página de serviço da Seed-PR e notícia oficial lidas pelo Claude ({vs}; {va}).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "data, idade, gratuito", "Mudança a rever": "FALSE",
        "O que falta confirmar": f"As vagas dependem de cada escola (a notícia oficial diz para consultar a instituição). Lista de escolas: {PORTAL}"}])
    base.guardar(); print("+", i, T)
else:
    print("já existe", i)
