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


NOT = "https://www.sed.sc.gov.br/governo-de-santa-catarina-abre-inscricoes-para-mais-de-26-mil-vagas-para-cursos-tecnicos-gratuitos-da-rede-estadual/"
Fn = {"gratuito": "todos os cursos são presenciais e totalmente gratuitos, sem cobrança de taxa de inscrição ou mensalidade",
      "abertura": ("A segunda etapa será destinada ao preenchimento das vagas remanescentes, com atendimento aos candidatos da lista "
                   "de espera e também àqueles que procurarem diretamente as unidades escolares. Esse período ocorrerá de 3 a 8 de "
                   "dezembro, até as 18h."),
      "cedup": "Nos Centros de Educação Profissional (CEDUPs), após a convocação de todos os candidatos sorteados, as matrículas poderão continuar presencialmente até 16 de dezembro.",
      "escolaridade": ("Já os cursos subsequentes são voltados a quem já concluiu o Ensino Médio, sendo necessária a apresentação do "
                       "certificado ou histórico escolar de conclusão no ato da matrícula.")}
T = "Cursos técnicos subsequentes gratuitos da rede estadual de Santa Catarina – vagas remanescentes 2027/1"
i = id_curso(NOT, T)
if i not in ids:
    vn = conferir(NOT, Fn)
    ev = [f"{k}: «{x}» ({NOT}; notícia oficial da Secretaria da Educação de SC; {vn})" for k, x in Fn.items()]
    base.acrescentar("Cursos", [{"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Governo do Estado de Santa Catarina – Secretaria de Estado da Educação (Programa Ensino Técnico Gratuito)",
        "Link": NOT, "Página do curso": NOT, "Destino do link": "curso", "Local": "BR-SC", "Modalidade": "presencial", "País": "BR",
        "Região": "Santa Catarina", "Cidade": "Todo o estado de Santa Catarina",
        "Descrição": ("Cursos técnicos presenciais e gratuitos da rede estadual de Santa Catarina para quem já terminou o ensino médio "
                      "(cursos subsequentes), com início das aulas a 15 de fevereiro de 2027. O sorteio já foi feito; de 3 a 8 de dezembro "
                      "de 2026 as vagas que sobraram são para a lista de espera e para quem procurar diretamente as escolas. Nos CEDUPs, "
                      "as matrículas podem continuar até 16 de dezembro."),
        "Origem da descrição": "Resumo", "Necessidades": "profissao", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "Ensino médio concluído (certificado ou histórico escolar de conclusão na matrícula)",
        "Escolaridade": "Ensino médio completo", "Certificado": "desconhecido",
        "Inscrições abrem em": "2026-12-03", "Inscrições até": "2026-12-08", "Início": "2027-02-15", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Não",
        "Notas": (f"{hoje}: criado à mão pelo Claude. Os cursos integrados ao ensino médio e os concomitantes (só para alunos da "
                  "rede estadual) ficam fora; só os subsequentes. A lista de cursos, escolas e vagas está no edital da SED."),
        "Como me inscrever": ("1. Veja no edital da Secretaria da Educação que cursos subsequentes há na sua cidade.\n"
                              "2. De 3 a 8/12/2026 (até às 18h), vá à escola que oferece o curso e pergunte se há vaga remanescente.\n"
                              "3. Leve o certificado ou o histórico escolar de conclusão do ensino médio e os documentos pessoais.\n"
                              "4. Nos CEDUPs, a matrícula pode continuar até 16/12/2026."),
        "Nota da verificação": f"{hoje}: notícia oficial da SED-SC lida pelo Claude ({vn}).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Por abrir", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "abertura, data, gratuito, escolaridade", "Mudança a rever": "FALSE",
        "O que falta confirmar": "Quantas vagas sobraram em cada escola só se sabe na escola."}])
    base.guardar(); print("+", i, T)
else:
    print("já existe", i)
