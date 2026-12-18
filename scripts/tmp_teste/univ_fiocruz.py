"""Temporário (tarefa 5, 18/12/2026): cadastra cursos autoinstrucionais do Campus Virtual Fiocruz. Apagar depois de usar."""
import hashlib, html, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import requests
from base import Base

HOJE = "2026-12-18"
B1 = "https://cursosqualificacao.campusvirtual.fiocruz.br/hotsite/"
B2 = "https://campusvirtual.fiocruz.br/gestordecursos/"
SEL = [  # (url, necessidades)
 (B1 + "letramentoracialsus2oferta", "profissao, direitos"), (B1 + "introducaosus", "profissao, direitos"),
 (B1 + "enfrentamento-mpox", "profissao"), (B1 + "literaciaidadismo", "profissao, direitos"),
 (B1 + "introsaudedigital", "profissao, digital"), (B1 + "infoparaosus", "profissao"),
 (B1 + "umasosaude", "profissao"), (B1 + "formavsus", "direitos"),
 (B1 + "prevdiabetessus", "profissao"), (B1 + "psmjovensindigenas", "profissao"),
 (B1 + "autocuidado_literacia_3ed", "profissao"), (B1 + "estigmadiscriminacao", "profissao, direitos"),
 (B1 + "divulgacao-cientifica-mooc", "profissao"), (B1 + "EDL", "profissao"),
 (B1 + "ultradiag2ed", "profissao"), (B1 + "acessibilidade_sus", "profissao, direitos"),
 (B1 + "ensinoremoto", "profissao, digital"),
]
TIT = {
 "letramentoracialsus2oferta": "Letramento racial para trabalhadores do SUS",
 "introducaosus": "Introdução ao Sistema Único de Saúde - SUS",
 "enfrentamento-mpox": "Mpox: Vigilância, Informação e Educação em Saúde",
 "literaciaidadismo": "Literacia em idadismo estrutural e discriminação por idade",
 "introsaudedigital": "Introdução à Saúde Digital",
 "infoparaosus": "Informação para o SUS: políticas e sistemas",
 "umasosaude": "Introdução à Uma Só Saúde",
 "formavsus": "Formação em Monitoramento e Avaliação para o Controle Social no SUS",
 "prevdiabetessus": "Diabetes Mellitus no SUS: promoção, prevenção e fortalecimento do autocuidado",
 "psmjovensindigenas": "Promoção da Saúde Mental de Jovens Indígenas",
 "autocuidado_literacia_3ed": "Autocuidado em saúde e a literacia para a promoção da saúde e a prevenção de doenças crônicas na Atenção Primária à Saúde (APS)",
 "estigmadiscriminacao": "Enfrentamento ao estigma e discriminação de populações em situação de vulnerabilidade nos serviços de saúde",
}
CAT = "https://campusvirtual.fiocruz.br/portal/sites/default/files/catalogo_cursos_CVF_nov-2025.2.pdf"
FG = "O Campus Virtual Fiocruz oferece cursos online, gratuitos e em grande escala por meio de plataforma própria."
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (EstudarDeGraca)"

def pagina(u):
    r = S.get(u, timeout=40); r.raise_for_status()
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", r.text)
    return r.url, re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))).strip()

def cid(url, t): return "C-" + hashlib.sha1((url + "|" + t.strip().lower()).encode()).hexdigest()[:8]

def main():
    b = Base()
    existentes = {r.get("Link", "").rstrip("/") for r in b.tabela("Cursos")}
    novos = []
    for u, nec in SEL:
        try:
            link, t = pagina(u)
        except Exception as e:  # noqa: BLE001
            print("ERRO", u, e); continue
        fg = re.search(r"O Campus Virtual Fiocruz oferece cursos online, gratuitos e em (grande|larga) escala por meio de plataforma própria\.", t)
        m = re.search(r"Voltar Login (.*?) Apresentação Organização", t)
        pub = re.search(r"Público-alvo (.*?) Organização ", t)
        org = re.search(r"Organização (Curso [^.]*?carga horária de (\d+) ?h[^.]*)", t) or re.search(r"Organização (Curso .{0,160}? (\d+) ?h de carga horária)", t)
        cert = re.search(r"Certificado (.*?) Apresentação ", t)
        vag = re.search(r"Inscritos: (\d+) Total de vagas: (\d+)", t)
        ap = re.search(r"Total de vagas: \d+ Apresentação (.*?)( Organização | Coordenação | Público-alvo |$)", t)
        if not (m and pub and org and cert):
            print("SEM PADRÃO", link, t[:300]); continue
        horas = int(org.group(2))
        slug = link.rstrip("/").rsplit("/", 1)[1]
        titulo = TIT.get(slug)
        if not titulo or not m or not m.group(1).lower().startswith(titulo[:25].lower()):
            print("TÍTULO NÃO CONFERE", slug, (m.group(1)[:80] if m else "")); continue
        if "autoinstrucional" not in org.group(1):
            print("NÃO AUTOINSTRUCIONAL", titulo); continue
        if vag and int(vag.group(1)) >= int(vag.group(2)):
            print("VAGAS ESGOTADAS", titulo, vag.groups()); continue
        if link.rstrip("/") in existentes:
            print("JÁ EXISTE", titulo); continue
        desc = (ap.group(1).strip() if ap else "")
        desc = desc.split("O Campus Virtual Fiocruz")[0].strip()
        if len(desc) > 900:
            desc = desc[:900].rsplit(". ", 1)[0] + "."
        frase_cert = cert.group(1).strip()
        vag_txt = f"{vag.group(1)} inscritos de {vag.group(2)} vagas em {HOJE}" if vag else "sem número de vagas na página"
        r = {"ID": cid(link, titulo), "Estado": "Publicado", "Título": titulo, "Entidade": "Fiocruz (Campus Virtual Fiocruz)",
             "Link": link, "Local": "online", "Modalidade": "online", "País": "BR", "Descrição": desc, "Necessidades": nec,
             "Perfis": "todos", "Requisitos": "Público-alvo: " + pub.group(1).strip(), "Certificado": "gratuito",
             "Duração": f"{horas} horas", "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE,
             "Origem": "fiocruz_cvf",
             "Notas": f"Campus Virtual Fiocruz (tarefa 5 de 18/12/2026). Curso do catálogo oficial de cursos online e gratuitos (nov/2025), escolhido entre os abertos a qualquer interessado e ligados ao trabalho; ficaram fora os de pesquisa e pós-graduação, os clínicos especializados e os de covid. Vagas: {vag_txt}.",
             "Como me inscrever": "1. Na página do curso, clique em \"Inscrição\" e faça o cadastro gratuito no Campus Virtual Fiocruz.\n2. Faça o curso on-line no seu ritmo (curso autoinstrucional).\n3. Faça a avaliação on-line; quem é aprovado recebe o certificado de conclusão.",
             "Nota da verificação": HOJE + ": publicado por Claude com aprovação do responsável (tarefa 5, universidades); gratuidade e certificado conferidos na página oficial do curso",
             "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": 0,
             "Evidência": (f"gratuito: «{fg.group(0)}» ({link}) | " if fg else "") + f"certificado: «{frase_cert}» ({link}) | gratuito: catálogo oficial do Campus Virtual Fiocruz que lista este curso, «CONHEÇA OS CURSOS ONLINE E GRATUITOS DO CAMPUS VIRTUAL FIOCRUZ» ({CAT})",
             "Campos comprovados": "gratuito, certificado, situação", "Mudança a rever": "FALSE", "Precisa de internet": "sim",
             "Destino do link": "curso | conta: conta no Campus Virtual Fiocruz", "Origem da descrição": "Texto da página",
             "Aviso no site": "O certificado é para quem é aprovado na avaliação on-line. As vagas são limitadas."}
        novos.append(r); print("OK", horas, vag_txt, "|", titulo, "|", pub.group(1)[:80], "| CERT:", frase_cert[:80], "|", desc[:60])
    print("total", len(novos))
    if "--gravar" in sys.argv and novos:
        b.acrescentar("Cursos", novos); print("GRAVADO", len(novos))

main()
