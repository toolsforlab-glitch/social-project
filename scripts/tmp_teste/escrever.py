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


ED = "https://www.ifsc.edu.br/documents/d/campus-cacador/edital_proeja_desc_cacador_-2027-1-docx_assinado"
PAG = "https://www.ifsc.edu.br/web/campus-cacador/eja"
FORM = "https://forms.gle/zRmXCJGPQEMGxW8a9"
Fe = {"data": "03/11/2026 a 16/02/2027",
      "gratuito": "Os cursos oferecidos pelos Câmpus do IFSC são gratuitos e não há cobrança de taxa de inscrição.",
      "idade": "o candidato deve ter a idade mínima de 18 anos até a data da matrícula",
      "vagas": "A seleção para provimento das vagas ocorre por meio de Sorteio Público."}
T = "Operador de Computador integrado ao ensino médio – EJA (Proeja/FIC) – IFSC Caçador 2027/1"
i = id_curso(ED, T)
if i not in ids:
    ve = conferir(ED, Fe)
    ev = [f"{k}: «{x}» ({ED}; Edital DG CDR nº 14/2026; {ve})" for k, x in Fe.items()]
    base.acrescentar("Cursos", [{"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Instituto Federal de Santa Catarina (IFSC) – Câmpus Caçador",
        "Link": ED, "Página do curso": PAG, "Destino do link": "curso", "Local": "BR-SC", "Modalidade": "presencial", "País": "BR",
        "Região": "Santa Catarina", "Cidade": "Caçador",
        "Descrição": ("Curso para jovens e adultos a partir de 18 anos que querem terminar o ensino médio e, ao mesmo tempo, fazer uma "
                      "qualificação profissional em Operador de Computador, no IFSC de Caçador. São 40 vagas, gratuitas. As inscrições vão "
                      "de 3 de novembro de 2026 a 16 de fevereiro de 2027 (pela internet ou na secretaria do câmpus). As vagas são "
                      "sorteadas no dia 16 de fevereiro de 2027, às 19h30, no câmpus, e é preciso estar presente; as aulas começam nesse dia."),
        "Origem da descrição": "Resumo", "Necessidades": "escola, digital", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": ("Idade mínima de 18 anos até a data da matrícula. Na matrícula: certificado de conclusão do ensino fundamental "
                       "(quem não tiver faz uma declaração sobre a sua trajetória escolar e a matrícula fica condicionada a uma avaliação)."),
        "Idade mínima": 18, "Certificado": "desconhecido", "Inscrições até": "2027-02-16", "Início": "2027-02-16", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Não",
        "Documentos": "Na inscrição: documento de identidade e CPF. Na matrícula: identidade, certificado do ensino fundamental (ou declaração), comprovante de residência; título de eleitor; serviço militar (homens); vacina contra a rubéola (mulheres até 40 anos).",
        "Notas": f"{hoje}: criado à mão pelo Claude (EJA dos institutos federais do Sul).",
        "Como me inscrever": (f"1. Até 16/02/2027 (às 19h), inscreva-se pelo formulário on-line ({FORM}) ou na Secretaria Acadêmica do câmpus "
                              "(Av. Fahdo Thomé, 3000, Champagnat, Caçador), com identidade e CPF.\n"
                              "2. No dia 16/02/2027, às 19h30, vá ao câmpus (prédio 2, sala 2.009) para o sorteio das vagas. Quem não for fica na lista de espera.\n"
                              "3. Se for sorteado, faça a matrícula logo a seguir, com os documentos.\n"
                              "4. Se sobrarem vagas depois, é possível pedir a vaga diretamente no câmpus (por ordem de chegada)."),
        "Nota da verificação": f"{hoje}: edital lido pelo Claude ({ve}).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "data, gratuito, idade, vagas", "Mudança a rever": "FALSE",
        "O que falta confirmar": "Seleção por sorteio presencial no dia 16/02/2027."}])
    base.guardar(); print("+", i, T)
else:
    print("já existe", i)
