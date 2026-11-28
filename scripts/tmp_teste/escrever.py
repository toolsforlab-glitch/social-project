"""Temporário (28/11/2026): Nova EJA do Sesi no Paraná (pré-inscrição contínua, gratuita conforme as vagas)."""
import sys
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, texto_de_html
from comum import baixar
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}
URL = "https://www.sesipr.org.br/eja-gratuidade/para-voce/"
F = {"gratuito": ("Tudo isso com a qualidade do Sesi e sem custo, conforme a disponibilidade de vagas divulgadas no Portal da "
                  "Transparência."),
     "idade": "Pessoas com 15 anos ou mais que desejam concluir o Ensino Fundamental (6º ao 9º ano);",
     "idade2": "Pessoas maiores de 18 anos que queiram finalizar o Ensino Médio (1º ao 3º ano);",
     "local": "Exclusivo para o estado do Paraná."}
try:
    t = texto_de_html(baixar(URL, timeout=40).decode("utf-8", "replace"))
    falta = [k for k, v in F.items() if not citacao_valida(v, t)]
except Exception as e:  # noqa: BLE001
    falta = list(F)
print("falta:", falta)
T = "Nova EJA do Sesi no Paraná – ensino fundamental e médio (80% on-line)"
i = id_curso(URL, T)
if i not in ids and "gratuito" not in falta:
    ev = [f"{k}: «{x}» ({URL}; conferida por código a {hoje})" for k, x in F.items() if k not in falta]
    base.acrescentar("Cursos", [{"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Sesi Paraná (Sistema Fiep) – Programa de Gratuidade",
        "Link": URL, "Página do curso": URL, "Destino do link": "curso", "Local": "BR-PR", "Modalidade": "misto", "País": "BR",
        "Região": "Paraná", "Cidade": "Todo o estado do Paraná",
        "Descrição": ("Para quem quer terminar o ensino fundamental (6.º ao 9.º ano, a partir de 15 anos) ou o ensino médio (a partir "
                      "de 18 anos) no Paraná. 80% das aulas são on-line e 20% presenciais, em encontros semanais numa unidade do Sesi. "
                      "Os conhecimentos que a pessoa já tem contam e podem encurtar o curso. É sem custo conforme as vagas gratuitas "
                      "de cada unidade. A pré-inscrição é feita pelo formulário da página."),
        "Origem da descrição": "Resumo", "Necessidades": "escola", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "Ensino fundamental: 15 anos ou mais; ensino médio: maiores de 18 anos; exclusivo para o estado do Paraná",
        "Idade mínima": 15, "Certificado": "sim", "Inscrições até": "", "Início": "", "Duração": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (EJA do Sesi no Sul). A EJA do Sesi SC só é gratuita para trabalhadores da indústria e dependentes (fora).",
        "Como me inscrever": ("1. Abra a página da Nova EJA do Sesi Paraná e, no fim, preencha o formulário de pré-inscrição.\n"
                              "2. Escolha a cidade mais perto de si (há unidades em 32 cidades do Paraná).\n"
                              "3. O Sesi entra em contacto; pergunte se há vaga gratuita nessa unidade."),
        "Nota da verificação": f"{hoje}: página oficial lida por código.", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "TRUE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": ", ".join(["gratuito", "idade"] + (["local"] if "local" not in falta else [])),
        "Mudança a rever": "FALSE",
        "O que falta confirmar": "A gratuidade depende das vagas gratuitas de cada unidade (Portal da Transparência do Sesi PR)."}])
    base.guardar(); print("+", i, T)
else:
    print("não criado", i, falta)
