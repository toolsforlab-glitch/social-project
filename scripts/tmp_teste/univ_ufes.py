"""Temporário (tarefa 5, 18/12/2026): cadastra cursos do Moocqueca (UFES). Apagar depois de usar."""
import hashlib, html, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import requests
from base import Base

HOJE = "2026-12-18"
SEL = {  # slug: necessidades
 "a-virada-do-endividamento-ao-consumo-consciente": "dinheiro",
 "a-voz-do-outro-pratica-de-fluencia-e-ritmo-libras-portugues": "linguas, profissao",
 "boas-praticas-de-manipulacao-de-alimentos": "profissao, emprego",
 "brincando-de-horta-na-educacao-infantil-aprender-com-a-natureza": "profissao",
 "comunicacao-em-midias-digitais": "digital, profissao",
 "comunicacao-em-tempos-de-emergencias-em-saude-estrategias-para-os-territorios": "profissao",
 "comunicacao-na-area-da-saude": "profissao",
 "conexao-com-o-projeto-politico-pedagogico": "profissao",
 "google-planilhas-online-e-excel": "digital, emprego",
 "gramatica-basica-do-ingles": "linguas",
 "introducao-a-libras": "linguas",
 "mapas-conceituais-na-representacao-e-construcao-de-conhecimento": "materias",
 "marketing-e-empreendedorismo-para-pequenos-megocios": "negocio",
 "obesidade-abordagem-multiprofissional": "profissao",
 "preparatorio-para-o-exame-de-suficiencia-do-conselho-federal-de-contabilidade-cfc": "profissao",
 "probabilidade-para-nao-estatisticos": "materias",
 "saude-mental-relacionada-ao-trabalho": "emprego, mudar",
}
HOME = "https://mooc.ufes.br/"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (EstudarDeGraca)"

def texto(u):
    r = S.get(u, timeout=40); r.raise_for_status()
    t = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", r.text)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))).strip()

def cid(url, t): return "C-" + hashlib.sha1((url + "|" + t.strip().lower()).encode()).hexdigest()[:8]

def main():
    home = texto(HOME)
    f1 = "Um ambiente virtual autoinstrucional com diversas oportunidades de cursos gratuitos com certificação."
    f2 = "Tendo aproveitamento mínimo de 70%, você poderá emitir seu certificado online e gratuito (O certificado não registra qualquer tipo de nota)."
    f3 = "Sim! Aqui no Moocqueca você não paga nada nem para fazer o curso, nem para emitir o certificado."
    for f in (f1, f2, f3):
        assert f in home, "mudou: " + f
    b = Base()
    existentes = {r.get("Link", "") for r in b.tabela("Cursos")}
    novos = []
    for slug, nec in SEL.items():
        link = f"https://mooc.ufes.br/cursos/{slug}/"
        try:
            t = texto(link)
        except Exception as e:  # noqa: BLE001
            print("ERRO", slug, e); continue
        m = re.search(r"Curso ?(.*?) ?Proponente .*? Categoria (.*?) Carga Horária (\d+) horas .*?Prazo de Conclusão ?(\d+) dias", t)
        if not m:
            print("SEM PADRÃO", slug, t[:300]); continue
        titulo, horas, prazo = m.group(1).strip(), int(m.group(3)), m.group(4)
        ap = re.search(r"Apresentação do Curso ?(.*?) ?A quem se destina ?(.*?) ?Trilha de conteúdo", t)
        if not ap:
            print("SEM APRESENTAÇÃO", slug); continue
        desc = re.sub(r"\s*Este curso (contribui|fortalece)[^.]*ODS[^.]*\.", "", ap.group(1)).strip()
        if len(desc) > 900:
            desc = desc[:900].rsplit(". ", 1)[0] + "."
        quem = ap.group(2).strip()
        if link in existentes:
            print("JÁ EXISTE", slug); continue
        r = {"ID": cid(link, titulo), "Estado": "Publicado", "Título": titulo, "Entidade": "UFES (Moocqueca, cursos livres de extensão)",
             "Link": link, "Local": "online", "Modalidade": "online", "País": "BR", "Descrição": desc, "Necessidades": nec,
             "Perfis": "todos", "Requisitos": quem, "Certificado": "gratuito", "Duração": f"{horas} horas", "Link verificado": "SIM",
             "Primeiro visto": HOJE, "Última verificação": HOJE, "Origem": "ufes_moocqueca",
             "Notas": "Moocqueca da UFES (tarefa 5 de 18/12/2026, universidades bem avaliadas). Seleção dos cursos ligados ao trabalho, às línguas e às matérias da escola, por decisão do responsável; ficaram fora os de pesquisa científica, os de saúde pessoal e os culturais. «A quem se destina» da página copiado em Requisitos.",
             "Como me inscrever": f"1. Na página do curso, clique em \"Inscreva-se no Curso\".\n2. Crie uma conta gratuita na plataforma Moocqueca da UFES.\n3. Faça o curso em até {prazo} dias; com aproveitamento mínimo de 70%, você emite o certificado gratuito na própria plataforma.",
             "Nota da verificação": HOJE + ": publicado por Claude com aprovação do responsável (tarefa 5, universidades); gratuidade e certificado conferidos na página oficial do Moocqueca",
             "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Falhas seguidas do link": 0,
             "Evidência": f"gratuito: «{f1}» | certificado: «{f2}» | «{f3}» ({HOME}) | página do curso: «Carga Horária {horas} horas», «Prazo de Conclusão {prazo} dias» ({link})",
             "Campos comprovados": "gratuito, certificado, situação", "Mudança a rever": "FALSE", "Precisa de internet": "sim",
             "Destino do link": "curso | conta: conta na plataforma Moocqueca da UFES", "Origem da descrição": "Texto da página",
             "Aviso no site": f"Depois da inscrição, há {prazo} dias para concluir. O certificado pede aproveitamento mínimo de 70%."}
        novos.append(r); print("OK", horas, prazo, "|", titulo, "|", desc[:80], "| QUEM:", quem[:120])
    print("total", len(novos))
    if "--gravar" in sys.argv and novos:
        b.acrescentar("Cursos", novos); print("GRAVADO", len(novos))

main()
