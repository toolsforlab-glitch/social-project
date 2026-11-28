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


NOT = "https://www.estado.rs.gov.br/aberto-periodo-de-inscricoes-para-ingresso-na-rede-estadual-de-educacao"
MAT = "https://escola.rs.gov.br/matriculas"
LDB = "https://legis.senado.gov.br/norma/551270/publicacao/34619663"
Fn = {"abertura": ("Haverá ainda uma segunda chamada para a EJA entre 13 de dezembro de 2026 e 6 de janeiro de 2027, com efetivação "
                   "das matrículas de 18 a 22 de janeiro de 2027."),
      "idade": "Para a EJA do Ensino Fundamental, é necessário ter 15 anos completos na data da matrícula.",
      "idade2": "No caso da EJA do Ensino Médio, o candidato precisa ter 18 anos completos na data da matrícula.",
      "onde": "pelo site de matrícula"}
Fl = {"gratuito": "assegurarão gratuitamente aos jovens e aos adultos"}
T = "Matrícula 2027 na EJA da rede estadual do Rio Grande do Sul (2.ª chamada, ensino fundamental e médio)"
i = id_curso(MAT, T)
if i not in ids:
    vn, vl = conferir(NOT, Fn), conferir(LDB, Fl)
    ev = ([f"{k}: «{x}» ({NOT}; notícia oficial do Governo do RS, 02/10/2026; {vn})" for k, x in Fn.items()]
          + [f"{k}: «{x}» ({LDB}; LDB art. 37, regra F6; {vl})" for k, x in Fl.items()])
    base.acrescentar("Cursos", [{"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Governo do Estado do Rio Grande do Sul – Secretaria da Educação (Seduc)",
        "Link": MAT, "Página do curso": MAT, "Destino do link": "curso", "Local": "BR-RS", "Modalidade": "presencial", "País": "BR",
        "Região": "Rio Grande do Sul", "Cidade": "Todo o estado do Rio Grande do Sul",
        "Descrição": ("Para jovens e adultos que querem terminar o ensino fundamental (15 anos completos) ou o ensino médio (18 anos "
                      "completos) na escola pública estadual do Rio Grande do Sul, em 2027. A primeira fase de inscrições já terminou; a "
                      "segunda chamada da EJA é de 13 de dezembro de 2026 a 6 de janeiro de 2027, pelo site de matrículas, e a matrícula "
                      "confirma-se de 18 a 22 de janeiro de 2027. O ano letivo começa a 15 de fevereiro de 2027."),
        "Origem da descrição": "Resumo", "Necessidades": "escola", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "Ensino fundamental: 15 anos completos na data da matrícula; ensino médio: 18 anos completos na data da matrícula",
        "Idade mínima": 15, "Certificado": "desconhecido", "Inscrições abrem em": "2026-12-13", "Inscrições até": "2027-01-06",
        "Início": "2027-02-15", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (EJA do Rio Grande do Sul). Gratuidade pela LDB (regra F6, rede pública).",
        "Como me inscrever": ("1. De 13/12/2026 a 06/01/2027, entre no site de matrículas da Seduc-RS e faça a inscrição na EJA.\n"
                              "2. Escolha o ensino fundamental ou o ensino médio.\n"
                              "3. De 18 a 22/01/2027, confirme a matrícula como o site indicar."),
        "Nota da verificação": f"{hoje}: notícia oficial do Governo do RS lida pelo Claude ({vn}).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Por abrir", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "abertura, data, idade, gratuito", "Mudança a rever": "FALSE",
        "O que falta confirmar": "A notícia não diz se a 2.ª chamada é por ordem de inscrição."}])
    base.guardar(); print("+", i, T)
else:
    print("já existe", i)
