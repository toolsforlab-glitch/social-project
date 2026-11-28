"""Cursos on-line gratuitos do Senar Play (EaD do Serviço Nacional de Aprendizagem Rural), sem Claude (28/11/2026).

Entram pela regra I10 (decisão do responsável, 28/11/2026: cursos só para quem trabalha no campo entram).

Fonte: a página «Matrículas abertas» (https://ead.senar.org.br/matriculas-abertas) tem o botão «Baixar lista de cursos»
(https://ead.senar.org.br/cursos-pdf), um PDF com todos os cursos abertos e, em cada um, a ligação para a página do
curso (/cursos/… ou /curso-whatsapp/…). Tudo abre a partir do GitHub. A página de cada curso diz, com estas palavras:
«Matricule-se gratuitamente», «Carga horária N horas», «Duração N Dias», «Próxima turma Início imediato» (ou «Em breve»),
«Com Certificado», «Curso Sem tutoria», «Público a que o curso é destinado …» e «Condições prévias para matrícula …».

Regras:
- gratuidade: «Matricule-se gratuitamente» na página do curso (conferida por código a cada leitura); a CNA diz também,
  na página da formação profissional do Senar, «Todas as ofertas são gratuitas»;
- inscrição: «Próxima turma Início imediato» = curso sob demanda, matrícula imediata, sem seleção → Aberto;
  «Em breve» ou fora da lista → Encerrado;
- certificado «desconhecido»: a página diz «Com Certificado», mas não diz se tem custo;
- público: copiado para «Condição de acesso» (o cartão mostra «Exclusivo para…») quando fala só de pessoas do meio rural;
  fica vazio quando inclui «qualquer pessoa»;
- condições prévias (idade, «Se você mora no estado de Goiás, realize a matrícula no portal EaD do estado…», formação
  ou ser produtor rural) copiadas para «Requisitos»; fora só os que exigem formação na área sem a alternativa de ser
  produtor rural (E4);
- o mesmo curso em versão WhatsApp e em versão normal conta uma vez (fica a página /cursos/).
"""
import hashlib
import html as _html
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from base import DESCRICAO_PAGINA, HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, citacao_valida, registar_pendencia
from comum import baixar
from turmas import hoje_ceara, necessidades

SITE = "https://ead.senar.org.br"
LISTA = SITE + "/matriculas-abertas"
PDF = SITE + "/cursos-pdf"
ENTIDADE = "Senar – Serviço Nacional de Aprendizagem Rural (Senar Play, cursos on-line)"
ORIGEM = "senar_play"
FRASE_GRATIS = "Matricule-se gratuitamente"
FRASE_ABERTO = "Próxima turma Início imediato"


def texto(h):
    h = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", h)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def normal(s):
    n = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in n if not unicodedata.combining(c))).strip()


def campo(t, padrao):
    m = re.search(padrao, t)
    return m.group(1).strip() if m else ""


def ler_curso(url):
    h = baixar(url, timeout=60).decode("utf-8", "replace")
    t = texto(h)
    titulo = campo(h, r"<title>\s*(.*?)\s*-\s*Senar Play\s*</title>")
    titulo = _html.unescape(re.sub(r"\s+", " ", titulo)).strip()
    descricao = ""
    # a descrição vem logo a seguir ao título no cabeçalho do curso («Faça sua matrícula. Matricule-se Curso … <título>»),
    # antes de «Tópicos relacionados»; a primeira ocorrência do título depois desse cabeçalho (a descrição pode repeti-lo)
    fim = t.find("Tópicos relacionados")
    cab = t.find("Faça sua matrícula")
    ini = t.find(titulo, cab if cab >= 0 else 0, fim) if titulo and fim > 0 else -1
    if ini >= 0 and 20 < fim - ini - len(titulo) < 1200:
        descricao = t[ini + len(titulo):fim].strip()
    return {
        "url": url, "titulo": titulo, "whatsapp": "/curso-whatsapp/" in url, "descricao": descricao,
        "gratis": citacao_valida(FRASE_GRATIS, t),
        "aberto": citacao_valida(FRASE_ABERTO, t),
        "turma": campo(t, r"Pr[óo]xima turma (.{0,40}?) Aulas"),
        "horas": campo(t, r"Carga hor[áa]ria (\d+) horas"),
        "dias": campo(t, r"Dura[çc][ãa]o (\d+) Dias"),
        "certificado": "Com Certificado" in t,
        "tutoria": campo(t, r"Curso (Sem tutoria|Com tutoria)"),
        "publico": campo(t, r"P[úu]blico a que o curso [ée] destinado (.{3,300}?) Condi[çc][õo]es pr[ée]vias"),
        "condicoes": campo(t, r"Condi[çc][õo]es pr[ée]vias para matr[íi]cula (.{3,400}?) (?:Conte[úu]do program|Certificado de|Exig[êe]ncias)"),
    }


def exige_area(c):
    """Fora (E4): exige formação na área sem a alternativa de ser produtor ou trabalhador rural (I10)."""
    cond = c["condicoes"]
    if re.search(r"forma[çc][ãa]o (?:t[ée]cnica|superior)|registro (?:profissional|no conselho)", cond, re.I) \
            and not re.search(r"produtor|trabalhador rural", cond, re.I):
        return cond
    return ""


def condicao_acesso(publico):
    """O público só de pessoas do meio rural vira «Exclusivo para…»; com «qualquer pessoa» fica aberto a todos."""
    if not publico or re.search(r"qualquer pessoa|todas as pessoas interessadas|p[úu]blico em geral", publico, re.I):
        return ""
    if re.search(r"rura|produtor|campo|agro|agricult|pecuar", publico, re.I):
        return publico[:300]
    return ""


def id_linha(c):
    slug = c["url"].rstrip("/").rsplit("/", 1)[-1]
    return "C-" + hashlib.sha1(f"senarplay|{slug}".encode()).hexdigest()[:8]


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    try:
        pdf = baixar(PDF, timeout=90)
        urls = list(dict.fromkeys(u.decode() for u in re.findall(rb"/URI\s*\(([^)]+)\)", pdf)
                                  if re.match(rb"https://ead\.senar\.org\.br/(cursos|curso-whatsapp)/", u)))
        if len(urls) < 20:
            raise ValueError(f"só {len(urls)} ligações no PDF")
    except Exception as e:  # noqa: BLE001
        print(f"Senar Play: a lista de cursos (PDF) não foi lida ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"Senar Play: a lista de cursos em PDF não foi lida ({type(e).__name__}).",
                           "Se o botão «Baixar lista de cursos» ainda existe na página Matrículas abertas.", LISTA, origem="senar_play.py")
        return 0
    lidos, falhas = [], 0
    with ThreadPoolExecutor(6) as ex:
        for u, r in zip(urls, ex.map(lambda u: _seguro(ler_curso, u), urls)):
            if r is None:
                falhas += 1
            else:
                lidos.append(r)
    # o mesmo curso em versão WhatsApp e normal conta uma vez (fica a /cursos/)
    por_titulo = {}
    for c in sorted(lidos, key=lambda c: c["whatsapp"]):
        if c["titulo"]:
            por_titulo.setdefault(normal(c["titulo"]), c)
    cursos = list(por_titulo.values())
    abertos = {id_linha(c): c for c in cursos if c["gratis"] and c["aberto"] and not exige_area(c)}
    print(f"Senar Play: {len(urls)} ligações no PDF, {len(lidos)} páginas lidas ({falhas} falharam), {len(cursos)} cursos "
          f"distintos; abertos e gratuitos: {len(abertos)}; fora por exigirem formação na área: "
          f"{sum(1 for c in cursos if exige_area(c))}.")
    if falhas > len(urls) / 3:
        print("Senar Play: muitas páginas falharam; os cursos já publicados não mudam hoje.")
        registar_pendencia(base, f"Senar Play: {falhas} de {len(urls)} páginas de curso não abriram; nada mudou.",
                           "Se o Senar Play está a funcionar.", LISTA, origem="senar_play.py")
        return 0
    linhas = base.tabela("Cursos")
    por_id = {r.get("ID"): r for r in linhas}
    titulos_online = {normal(r.get("Título")) for r in linhas if r.get("Modalidade") == "online"
                      and r.get("Estado") == "Publicado" and r.get("Origem") != ORIGEM}
    alteracoes, novos, historico = [], [], []
    for r in linhas:
        if r.get("Origem") != ORIGEM or r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        situacao = "Aberto" if r.get("ID") in abertos else "Encerrado"
        mud = {"Última verificação": hoje} if situacao == "Aberto" else {}
        c = abertos.get(r.get("ID"))
        if c and c["descricao"] and c["descricao"][:600] != (r.get("Descrição") or ""):
            mud["Descrição"] = c["descricao"][:600]
        if situacao != r.get("Situação das inscrições"):
            mud.update({"Situação das inscrições": situacao, "Última verificação": hoje})
            print(f"  = {r.get('Título', '')[:60]} | {situacao}")
        if mud:
            alteracoes.append((r["_linha"], mud))
    for k, c in abertos.items():
        if k in por_id or normal(c["titulo"]) in titulos_online:
            continue
        acesso = condicao_acesso(c["publico"])
        ev = [f"gratuito: «{FRASE_GRATIS}» ({c['url']}; página do curso, conferida por código a cada leitura)",
              f"situação: «{FRASE_ABERTO}» ({c['url']}; curso sob demanda, matrícula imediata, sem seleção)"]
        if c["publico"]:
            ev.append(f"público: «Público a que o curso é destinado {c['publico'][:250]}» ({c['url']})")
        if c["condicoes"]:
            ev.append(f"requisitos: «Condições prévias para matrícula {c['condicoes'][:300]}» ({c['url']})")
        if c["certificado"]:
            ev.append(f"certificado: «Com Certificado» ({c['url']}; não diz se tem custo)")
        linha = {
            "ID": k, "Estado": "Publicado", "Título": c["titulo"][:200], "Entidade": ENTIDADE,
            "Link": c["url"], "Local": "online", "Modalidade": "online", "País": "BR", "Região": "", "Cidade": "",
            "Descrição": c["descricao"][:600], "Origem da descrição": DESCRICAO_PAGINA if c["descricao"] else "",
            "Necessidades": necessidades("", c["titulo"]), "Perfis": "todos", "Condição de acesso": acesso,
            "Requisitos": c["condicoes"][:400], "Certificado": "desconhecido",
            "Inscrições até": "", "Início": "", "Duração": f"{c['horas']} horas" if c["horas"] else "",
            "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": ORIGEM,
            "Notas": ("Catálogo do Senar Play (lista oficial em PDF da página Matrículas abertas). Regra I10 (cursos para "
                      "quem trabalha no campo, decisão do responsável de 28/11/2026)."
                      + (" Curso feito pelo WhatsApp." if c["whatsapp"] else "")
                      + (f" {c['tutoria']}." if c["tutoria"] else "")
                      + (f" Duração: {c['dias']} dias." if c["dias"] else "")),
            "Como me inscrever": ("1. Abra a página do curso no Senar Play.\n"
                                  "2. Clique em «Matricule-se gratuitamente».\n"
                                  "3. Entre na sua conta do Senar Play ou crie uma em «Cadastrar».\n"
                                  + ("4. Depois da matrícula, clique em «Acessar sala de aula»: o curso continua no WhatsApp."
                                     if c["whatsapp"] else "4. O curso começa logo a seguir à matrícula (início imediato).")),
            **VERIFICACAO_INICIAL,
            "Nota da verificação": f"{hoje}: publicado automaticamente: curso do Senar Play com «{FRASE_GRATIS}» e "
                                   f"«{FRASE_ABERTO}» na página oficial, conferidos por código.",
            "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": " | ".join(ev)[:1500],
            "Campos comprovados": ", ".join(x for x in ["gratuito", "situação", "requisitos" if c["condicoes"] else "",
                                                        "público" if c["publico"] else ""] if x),
            "Página do curso": c["url"],
            "O que falta confirmar": "A página diz «Com Certificado», mas não diz se o certificado tem custo." if c["certificado"] else "",
        }
        novos.append(linha)
        print(f"  + {c['titulo'][:60]} | {c['horas']}h | {'WhatsApp' if c['whatsapp'] else 'EaD'} | {acesso[:50]}")
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    if historico and HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    print(f"\nSenar Play: {len(novos)} cursos novos publicados, {len(alteracoes)} atualizados.")
    return 0


def _seguro(f, *a):
    try:
        return f(*a)
    except Exception as e:  # noqa: BLE001
        print(f"  ! {a[0] if a else ''}: {type(e).__name__}: {e}")
        return None


if __name__ == "__main__":
    sys.exit(main())
