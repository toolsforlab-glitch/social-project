"""Temporário (tarefa 5, 18/12/2026): cadastra os cursos selecionados do PoCA (UFSCar). Apagar depois de usar."""
import hashlib, html, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import requests
from base import Base

HOJE = "2026-12-18"
IDS = [2,6,12,82,9,10,17,62,69,71,72,84,88,101,1836,1839,3127,15,19,21,27,28,44,55,99,547,627,633,635,1842,2241,
       3124,3126,3128,23,35,43,81,85,48,53,54,56,629,41,93,96,2090,39,103,112,3284,3286,3287,3488,3521,40,49,70,546,
       65,79,104,636,1877,2088,2948,3389,115,105,109,110,111,632,1840,3280,3281,3282,3422,74,87,95,1803,1838,3129,11]
NEC = {}
for i in [2,6,82,88,101,1839,109,110]: NEC[i] = "digital, profissao"
for i in [12,62,69,71,1836,3127,3284,3286,3287]: NEC[i] = "tecnologia, profissao"
for i in [105,111]: NEC[i] = "negocio, profissao"
for i in [74,87,95,1803,1838,3129,11]: NEC[i] = "materias"
for i in [1840,632]: NEC[i] = "direitos"
for i in [3521,3488,39,103,112,115]: NEC[i] = "profissao, emprego"
DEF = "profissao"
FAQ = "https://poca.ufscar.br/pt-br/faq"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (EstudarDeGraca)"

def texto(u):
    r = S.get(u, timeout=40); r.raise_for_status()
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", r.text)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))).strip()

def cid(url, t): return "C-" + hashlib.sha1((url + "|" + t.strip().lower()).encode()).hexdigest()[:8]

def main():
    faq = texto(FAQ)
    f1 = "O Portal de Cursos Abertos - PoCA é uma plataforma de cursos a distância, abertos e gratuitos, disponibilizados no Ambiente Virtual de Aprendizagem Moodle."
    f2 = "Sim, todos os cursos dão direito à certificado de extensão pela UFSCar, desde que o aluno atenda os requisitos mínimos determinados em cada curso."
    assert f1 in faq and f2 in faq, "FAQ mudou"
    b = Base()
    existentes = {r.get("Link", "") for r in b.tabela("Cursos")}
    novos = []
    for i in IDS:
        link = f"https://cursos.poca.ufscar.br/local/staticpage/view.php?page={i}&lang=pt_br"
        try:
            t = texto(link)
        except Exception as e:  # noqa: BLE001
            print("ERRO", i, e); continue
        m = re.search(r"^(.*?) Descrição do curso (.*?) (\d+) ?h Carga Hor[aá]ria (Certificação Disponível|Certificado)", t)
        if not m:
            print("SEM PADRÃO", i, t[:200]); continue
        titulo, desc, horas = m.group(1).strip(), m.group(2).strip(), int(m.group(3))
        if "pt_br" in titulo:
            titulo = titulo.rsplit("pt_br", 1)[1]
        titulo = re.sub(r"^[\s\)\u200e\u200f]+", "", titulo).strip()
        titulo = re.sub(r"^Acessar PoCA - UFSCar Página inicial\s*", "", titulo)
        titulo = re.sub(r"^\d+\s+", "", titulo).strip()
        if titulo == "Introdução ao Programa":
            titulo = "Introdução ao Programa R"
        if horas < 4:
            print("CURTO", i, titulo); continue
        if link in existentes:
            print("JÁ EXISTE", i); continue
        if len(desc) > 900:
            desc = desc[:900].rsplit(". ", 1)[0] + "."
        r = {"ID": cid(link, titulo), "Estado": "Publicado", "Título": titulo, "Entidade": "UFSCar (Portal de Cursos Abertos – PoCA)",
             "Link": link, "Local": "online", "Modalidade": "online", "País": "BR", "Descrição": desc,
             "Necessidades": NEC.get(i, DEF), "Perfis": "todos", "Certificado": "gratuito", "Duração": f"{horas} horas",
             "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "ufscar_poca",
             "Notas": "PoCA da UFSCar (tarefa 5 de 18/12/2026, universidades bem avaliadas). Seleção dos cursos ligados ao trabalho e às matérias da escola, por decisão do responsável; ficaram fora os acadêmicos (matemática de nível superior, pesquisa científica, ensino superior) e os culturais.",
             "Como me inscrever": "1. Abra a página do curso e clique em \"Acessar curso\".\n2. Crie uma conta gratuita no PoCA (Portal de Cursos Abertos da UFSCar) e confirme o cadastro pelo e-mail.\n3. Faça o curso no seu ritmo; quem cumpre os requisitos mínimos do curso recebe o certificado de extensão da UFSCar.",
             "Nota da verificação": HOJE + ": publicado por Claude com aprovação do responsável (tarefa 5, universidades); gratuidade e certificado conferidos nas perguntas frequentes oficiais do PoCA",
             "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": 0,
             "Evidência": f"gratuito: «{f1}» | certificado: «{f2}» ({FAQ}) | a página do curso diz «{m.group(4)}» e «{horas}h Carga Horária» ({link})",
             "Campos comprovados": "gratuito, certificado, situação", "Revisto por pessoa": "", "Mudança a rever": "FALSE",
             "Precisa de internet": "sim", "Destino do link": "curso | conta: conta no PoCA da UFSCar", "Origem da descrição": "Texto da página",
             "Aviso no site": "O certificado depende de cumprir os requisitos mínimos de cada curso. Alguns cursos são voltados a professores e educadores."}
        novos.append(r); print("OK", i, horas, "|", titulo, "|", desc[:90])
    print("total", len(novos))
    if "--gravar" in sys.argv and novos:
        b.acrescentar("Cursos", novos); print("GRAVADO", len(novos))

main()
