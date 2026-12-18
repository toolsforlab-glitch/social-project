"""Temporário (tarefa 5, 18/12/2026): cadastra cursos da UNA-SUS para nível médio, técnicos e agentes. Apagar depois de usar."""
import hashlib, html, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import requests
from base import Base

HOJE = "2026-12-18"
IDS = {45664: "profissao", 47057: "profissao", 47040: "profissao", 47115: "profissao", 47041: "profissao",
       47052: "profissao", 47150: "profissao, emprego", 47170: "profissao", 47104: "profissao", 47034: "profissao",
       47053: "profissao, direitos"}
SOBRE = "https://www.unasus.gov.br/cursos/sobre"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (EstudarDeGraca)"

def texto(u):
    r = S.get(u, timeout=40); r.raise_for_status()
    t = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", r.text)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))).strip()

def cid(url, t): return "C-" + hashlib.sha1((url + "|" + t.strip().lower()).encode()).hexdigest()[:8]

def main():
    sobre = texto(SOBRE)
    f1 = "Os cursos da UNA-SUS são totalmente gratuitos, ofertados à distância e possuem enfoque prático, baseado na rotina dos profissionais de saúde e em suas reais necessidades."
    f2 = "Qualquer profissional de saúde pode se inscrever e ser certificado nos cursos oferecidos pelo Sistema UNA-SUS, desde que atenda aos pré-requisitos descritos em cada oferta."
    assert f1 in sobre and f2 in sobre, "página Sobre mudou"
    b = Base()
    existentes = {r.get("Link", "") for r in b.tabela("Cursos")}
    novos = []
    for i, nec in IDS.items():
        link = f"https://www.unasus.gov.br/cursos/curso/{i}"
        try:
            t = texto(link)
        except Exception as e:  # noqa: BLE001
            print("ERRO", i, e); continue
        m = re.search(r"Plataforma AROUCA (.*?) Carga horária: (\d+) horas Público-alvo: (.*?) Formato: (.*?) Nível: .*? Modalidade: (\S+(?: Profissional)?) (.*?) Ofertas ", t)
        mat = re.search(r"Matricule-se até (\d{2})/(\d{2})/(\d{4})", t)
        if not (m and mat):
            print("SEM PADRÃO", i, t[:300]); continue
        cab, horas, pub, desc = m.group(1), int(m.group(2)), m.group(3).strip(), m.group(6).strip()
        titulo = re.sub(r"^(Qualificação Profissional|Qualificação|Atualização|Aperfeiçoamento)\s+", "", cab).strip()
        instit = ""
        for nome in ("Fundação Oswaldo Cruz", "FIOCRUZ Pernambuco", "Universidade Federal"):
            if nome in titulo:
                titulo, instit = titulo.split(nome, 1)[0].strip(), (nome + titulo.split(nome, 1)[1]).strip()
        ate = f"{mat.group(3)}-{mat.group(2)}-{mat.group(1)}"
        if len(desc) > 900:
            desc = desc[:900].rsplit(". ", 1)[0] + "."
        if link in existentes:
            print("JÁ EXISTE", i); continue
        r = {"ID": cid(link, titulo), "Estado": "Publicado", "Título": titulo, "Entidade": "UNA-SUS (Universidade Aberta do SUS)" + (f" – {instit}" if instit else ""),
             "Link": link, "Local": "online", "Modalidade": "online", "País": "BR", "Descrição": desc, "Necessidades": nec,
             "Perfis": "todos", "Requisitos": "Público-alvo: " + pub, "Certificado": "gratuito", "Inscrições até": ate,
             "Duração": f"{horas} horas", "Link verificado": "SIM", "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "unasus",
             "Notas": "UNA-SUS (tarefa 5 de 18/12/2026). Escolhido entre as 157 ofertas abertas por ter público-alvo com profissionais de nível médio, técnicos ou agentes de saúde, como pediu o responsável.",
             "Como me inscrever": f"1. Na página do curso, abra a oferta com matrícula aberta (até {mat.group(1)}/{mat.group(2)}/{mat.group(3)}) e clique em \"Matricule-se\".\n2. Faça o cadastro gratuito na UNA-SUS (Plataforma Arouca), se ainda não tiver.\n3. Faça o curso a distância; quem cumpre os requisitos da oferta recebe o certificado.",
             "Nota da verificação": HOJE + ": publicado por Claude com aprovação do responsável (tarefa 5, universidades); gratuidade e certificado conferidos na página oficial «Sobre os cursos» da UNA-SUS",
             "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": 0,
             "Evidência": f"gratuito: «{f1}» | certificado: «{f2}» ({SOBRE}) | página do curso: «Carga horária: {horas} horas», «Matricule-se até {mat.group(1)}/{mat.group(2)}/{mat.group(3)}» ({link})",
             "Campos comprovados": "gratuito, certificado, situação, inscrições até", "Mudança a rever": "FALSE", "Precisa de internet": "sim",
             "Destino do link": "curso | conta: conta na UNA-SUS", "Origem da descrição": "Texto da página",
             "Aviso no site": "Curso para quem trabalha ou quer trabalhar na saúde; confira o público-alvo."}
        novos.append(r); print("OK", horas, ate, "|", titulo, "|", instit, "|", pub[:90], "|", desc[:60])
    print("total", len(novos))
    if "--gravar" in sys.argv and novos:
        b.acrescentar("Cursos", novos); print("GRAVADO", len(novos))

main()
