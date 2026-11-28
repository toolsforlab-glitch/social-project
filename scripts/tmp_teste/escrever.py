"""Temporário (28/11/2026): Prepara+ do Sesi RS (preparação gratuita e EAD para Encceja/Neeja/Enem; acesso a 01/02/2027)."""
import sys
sys.path.insert(0, ".")
from base import VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, texto_de_html
from comum import baixar
from cursos import id_curso
from turmas import hoje_ceara
hoje = hoje_ceara()
base = Base(); carregar_config(base)
ids = {r.get("ID") for r in base.tabela("Cursos")}
URL = "https://educacao.sesirs.org.br/preparamais"
INSC = "https://portaldoaluno.fiergs.org.br/FrameHTML/web/app/Edu/PortalProcessoSeletivo/?c=2&f=10001&ct=120&ps=1613#/eb/informacoes"
F = {"gratuito": ("O PREPARA+ é um curso 100% online e gratuito para jovens e adultos a partir dos 15 anos que desejam concluir "
                  "etapas da Educação Básica (Ensino Fundamental ou Ensino Médio) ou se preparar para exames como o ENCCEJA, NEEJA e ENEM.")}
G = {"gratuito2": "O Prepara+ é um curso totalmente gratuito e 100% a distância (EAD)",
     "inicio": "A partir de 01/02/2027, você poderá acessar o ambiente"}
try:
    t = texto_de_html(baixar(URL, timeout=40).decode("utf-8", "replace"))
    v = "conferida por código a " + hoje if citacao_valida(F["gratuito"], t) else f"vista no navegador a {hoje} (por código não bateu)"
except Exception as e:  # noqa: BLE001
    v = f"vista no navegador a {hoje}; a página não abriu a partir do GitHub ({type(e).__name__})"
print(v)
T = "Prepara+ do Sesi RS – preparação gratuita e on-line para o Encceja, o Neeja e o Enem"
i = id_curso(URL, T)
if i not in ids:
    ev = ([f"gratuito: «{F['gratuito']}» ({URL}; {v})"]
          + [f"{k}: «{x}» (Portal do Processo Seletivo do Sesi RS, oferta de Porto Alegre; vista no navegador a {hoje})" for k, x in G.items()])
    base.acrescentar("Cursos", [{"ID": i, "Estado": "Publicado", "Título": T,
        "Entidade": "Sesi Rio Grande do Sul (Sistema Fiergs)",
        "Link": URL, "Página do curso": URL, "Destino do link": "curso", "Local": "BR-RS", "Modalidade": "online", "País": "BR",
        "Região": "Rio Grande do Sul", "Cidade": "",
        "Descrição": ("Curso gratuito e 100% a distância para jovens e adultos a partir de 15 anos que querem estudar para o Encceja ou o "
                      "Neeja (exames que dão o diploma do ensino fundamental ou médio) ou para o Enem. Há três ritmos: intensivo (3–4 "
                      "meses), semi-intensivo (6–8 meses) e extensivo (10–12 meses), por áreas (Linguagens, Matemática, Ciências, "
                      "Ciências Humanas). O curso não dá diploma: prepara para os exames. O acesso ao ambiente de estudo abre a 1 de "
                      "fevereiro de 2027."),
        "Origem da descrição": "Resumo", "Necessidades": "materias", "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "A partir de 15 anos", "Idade mínima": 15, "Certificado": "desconhecido", "Inscrições até": "",
        "Início": "2027-02-01", "Duração": "3 a 12 meses, conforme o ritmo",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "página oficial", "Precisa de internet": "Sim",
        "Notas": f"{hoje}: criado à mão pelo Claude (Sesi RS). O formulário pede escolher uma unidade do Sesi RS (lista de cidades do RS).",
        "Como me inscrever": ("1. Abra a página do Prepara+ e clique em «Quero me inscrever».\n"
                              "2. Escolha o nível (ensino fundamental ou médio), o ritmo e a unidade do Sesi RS mais perto.\n"
                              "3. No formulário que abre, escreva o nome e o CPF, escolha a área e clique em «Continuar».\n"
                              "4. A partir de 01/02/2027, entre no ambiente de estudo com as orientações que o Sesi dá no fim da inscrição."),
        "Nota da verificação": f"{hoje}: página do Prepara+ e formulário do processo seletivo lidos pelo Claude ({v}).", **VERIFICACAO_INICIAL,
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
        "Evidência": " | ".join(ev)[:1800], "Campos comprovados": "gratuito, idade", "Mudança a rever": "FALSE",
        "O que falta confirmar": "Se pessoas de fora do Rio Grande do Sul podem inscrever-se (o formulário pede uma unidade do RS)."}])
    base.guardar(); print("+", i, T)
else:
    print("já existe", i)
