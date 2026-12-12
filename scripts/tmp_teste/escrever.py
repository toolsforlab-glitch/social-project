"""Passo temporário (T8, 12/12/2026): cursos do Qualifica Paraná (SENAI PR, Escolas Móveis), um por curso e cidade
(M8, M28). Lê a lista pública que a página senaipr.org.br/qualifica-parana/ usa (o vigia já a lê do GitHub).
Decisão do responsável (12/12/2026, numa conversa): o botão «Cadastre-se agora» da página de cada turma vale como prova
de inscrição aberta (I3, «botão marcado por uma pessoa»); o prazo é a véspera do início das aulas.
As frases da página da turma (sobre o curso, idade, vagas, datas e horários, carga horária) foram conferidas no Chrome
contra a lista (Umuarama e outras). Com SECO=1 só mostra o que faria. Apagar logo a seguir."""
import json
import os
import re
import sys
import urllib.request
from collections import OrderedDict
from datetime import date, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

HOJE = "2026-12-12"
API = "https://back-projetoseducacionais.azurewebsites.net/courses/details"
PAGINA = "https://www.senaipr.org.br/qualifica-parana/"
GRATIS = "Sim. Os cursos oferecidos pelo Qualifica Paraná, são totalmente gratuitos."
RESIDIR = "Residir no Paraná."
UM_SO = ("Por enquanto é possível participar apenas de um curso do Qualifica Paraná e caso você já tenha participado de "
         "algum curso do projeto em anos anteriores não é possível se inscrever.")
TEC = re.compile(r"informática|computa|dados|programa|robótica|automação|eletrônica|digital|web|software|redes", re.I)


def baixar():
    req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0 (estudardegraca.com.br)"})
    j = json.load(urllib.request.urlopen(req, timeout=60))
    return j if isinstance(j, list) else (j.get("data") or j.get("courses") or j.get("items") or [])


def ddmm(iso):
    return iso[8:10] + "/" + iso[5:7]


def turno(h):
    m = re.match(r"\s*(\d{1,2})", h or "")
    if not m:
        return ""
    n = int(m.group(1))
    return "Manhã" if n < 12 else ("Tarde" if n < 18 else "Noite")


def limpa(s):
    return re.sub(r"\s+", " ", (s or "").replace("\r", " ")).strip()


def main():
    from base import Base
    from cursos import id_curso
    lista = [x for x in baixar() if not x.get("isDeleted")]
    grupos = OrderedDict()
    for x in sorted(lista, key=lambda x: (x["courseCity"], x["courseName"], x["registrationStart"], x.get("classSchedule") or "")):
        grupos.setdefault((limpa(x["courseName"]), limpa(x["courseCity"])), []).append(x)
    base = Base()
    linhas = {r.get("ID"): r for r in base.tabela("Cursos")}
    novas = []
    for (nome, cidade), ts in grupos.items():
        t0 = ts[0]
        url = t0["courseUrl"].split("?")[0]
        sobre = limpa(t0.get("about"))
        idade = re.search(r"Idade M[íi]nima:\s*(\d+)\s*anos", t0.get("about") or "", re.I)
        idade_n = idade.group(1) if idade else str(t0.get("minAge") or "")
        vagas = re.search(r"Vagas ofertadas:\s*\d+\s*por turno", t0.get("about") or "", re.I)
        servidor = re.search(r"Não serão aceitas pré-inscrições[^.]*\.", t0.get("about") or "")
        inicio = min(x["registrationStart"][:10] for x in ts)
        ultimo_inicio = max(x["registrationStart"][:10] for x in ts)
        ate = (date.fromisoformat(ultimo_inicio) - timedelta(days=1)).isoformat()
        carga = str(t0.get("courseWorkload") or "")
        turmas = []
        for x in ts:
            turmas.append(f"{turno(x.get('classSchedule'))}, das {limpa(x.get('classSchedule')).replace(' ás ', ' às ')}, "
                          f"de {ddmm(x['registrationStart'])} a {ddmm(x['registrationEnd'])}")
        turnos = [t for t in ("Manhã", "Tarde", "Noite") if any(turno(x.get("classSchedule")) == t for x in ts)]
        primeira = sobre.split(". ")[0].rstrip(".") + "." if sobre else ""
        desc = (f"Curso gratuito do SENAI Paraná pelo Qualifica Paraná, em {cidade}, nas Escolas Móveis (carretas). "
                f"{primeira} São {carga} horas. " + ("Turmas: " if len(turmas) > 1 else "Turma: ") + "; ".join(turmas) +
                f". A partir de {idade_n} anos, para quem mora no Paraná. A inscrição é pela internet, no site do SENAI PR, "
                "e a confirmação chega por e-mail.")
        req = [idade.group(0) if idade else f"Idade mínima: {idade_n}", RESIDIR]
        if servidor:
            req.append(servidor.group(0))
        req.append(UM_SO)
        datas_ev = " | ".join(f"data: «Datas e Horários das aulas: {ddmm(x['registrationStart'])} a {ddmm(x['registrationEnd'])} - "
                              f"{limpa(x.get('classSchedule'))}» ({x['courseUrl'].split('?')[0]})" for x in ts)
        ev = (f"gratuito: «{GRATIS}» ({PAGINA}) | {datas_ev} | idade: «{idade.group(0) if idade else idade_n}» ({url})"
              + (f" | vagas: «{vagas.group(0)}» ({url})" if vagas else "")
              + f" | público: «{RESIDIR}» ({PAGINA}) | duração: «Carga Horária do Curso: {carga} Horas» ({url})"
              + f" | cidade: «Cidade Escolhida: {cidade}» ({url})")
        nec = ["profissao", "emprego"] + (["tecnologia"] if TEC.search(nome) else [])
        d = {
            "Estado": "Publicado", "Título": nome, "Entidade": "SENAI Paraná (Qualifica Paraná)", "Link": url,
            "Local": "BR-PR", "Modalidade": "presencial", "País": "BR", "Região": "Paraná", "Cidade": cidade,
            "Descrição": desc[:1500], "Origem da descrição": "Resumo", "Necessidades": ", ".join(nec), "Perfis": "todos",
            "Requisitos": "\n".join(req), "Idade mínima": idade_n, "Turno": ", ".join(turnos),
            "Duração": f"{carga} horas" if carga else "", "Certificado": "desconhecido",
            "Inscrições até": ate, "Início": inicio, "Link verificado": "SIM", "Primeiro visto": HOJE,
            "Última verificação": HOJE, "Origem": "página oficial",
            "Notas": f"{HOJE}: criado pelo Claude (pedido do responsável numa conversa); fonte: lista pública do Qualifica "
                     f"Paraná ({API}), {len(ts)} turma(s); pendência 163 (vigiar.py).",
            "Como me inscrever": ("1. Abra a página da turma e clique em «Cadastre-se agora» (é preciso criar um cadastro no "
                                  "site do SENAI PR).\n2. Escolha a cidade, o curso e o turno e preencha a pré-inscrição.\n"
                                  "3. Aguarde por e-mail a confirmação: convocação, início das aulas, local e documentos.\n"
                                  "4. Só se pode fazer um curso do Qualifica Paraná; quem já fez um em anos anteriores não "
                                  "pode se inscrever."),
            "Nota da verificação": f"{HOJE}: verificado no Chrome (página da turma e página do programa); a inscrição aberta "
                                   "vale pelo botão «Cadastre-se agora», confirmado pelo responsável (I3).",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": ev[:2500],
            "Campos comprovados": "gratuito, data, idade, vagas, público, duração, cidade", "Mudança a rever": "FALSE",
            "O que falta confirmar": ("A página não diz o prazo de inscrição nem como as vagas são preenchidas (só que a "
                                      "confirmação da seleção chega por e-mail e que pode haver convocação até 6 dias "
                                      "depois do início das aulas). O prazo usado é a véspera do início das aulas, pelo "
                                      "botão «Cadastre-se agora» (decisão do responsável, 12/12/2026). Não se sabe se o "
                                      "certificado é gratuito."),
            "Página do curso": url, "Destino do link": "curso",
        }
        d["ID"] = id_curso(d["Link"], d["Título"])
        novas.append(d)
    ids = [d["ID"] for d in novas]
    assert len(set(ids)) == len(ids), "IDs repetidos"
    ja = [i for i in ids if i in linhas]
    if ja:
        print("já existem:", ja)
    novas = [d for d in novas if d["ID"] not in linhas]
    print(len(lista), "turmas;", len(grupos), "cursos por cidade;", len(novas), "novos;",
          len({c for _, c in grupos}), "cidades")
    if os.environ.get("SECO") or "--seco" in sys.argv:
        for d in novas[:2]:
            print(json.dumps({k: d[k] for k in ("ID", "Título", "Cidade", "Turno", "Inscrições até", "Início", "Duração",
                                                "Descrição", "Requisitos", "Evidência")}, ensure_ascii=False, indent=1))
        return
    base.acrescentar("Cursos", novas)
    base.guardar()
    print(len(novas), "cursos novos do Qualifica Paraná")


if __name__ == "__main__":
    main()
