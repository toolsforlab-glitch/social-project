"""Catálogo vazio: fecha o cartão cujo botão abre uma página oficial que diz que não há cursos (regra M43).

Porquê (02/01/2027, falha achada pelo responsável no celular): os 37 cartões gerais das escolas da Fundação Bradesco
tinham a verificação automática desligada (o catálogo era montado com JavaScript) e a última verificação era de
10/12/2026. Na virada do ano a Fundação esvaziou o catálogo: o link abria, mas a página dizia «Não há cursos para a
área de interesse selecionada», e o cartão continuava a prometer 25 cursos e lista de espera.

O que faz, todos os dias, sem Claude:
1. Fonte conhecida (FONTES_CONHECIDAS, conferida no navegador, com leitura própria: na Fundação Bradesco, a API que a
   página chama): catálogo vazio, o cartão passa a Oculto na hora, com a frase e a data nas Notas e a marca MARCA, e
   fica uma linha no Histórico de verificações.
2. Outras páginas de botão que o verificar.py não lê («Verificar automaticamente» FALSE): procura no HTML uma frase
   que diga que não há cursos, turmas ou vagas. Não oculta sozinho, porque a frase pode estar escondida no molde da
   página (SENAI PA, Fundação Bradesco): abre uma pendência por site, para conferir no navegador.
3. Cartão ocultado por este passo cujo catálogo voltou a ter cursos: abre pendência para refazer o cartão (a lista de
   cursos pode ter mudado); não volta a publicar sozinho.
4. Mostra quantos cursos publicados estão sem verificação há mais de DIAS_PARADO dias, por origem, e abre pendência
   para as origens sem leitor próprio (ORIGENS_SEM_LEITOR) com MINIMO_PARADO cursos ou mais.

Página que não abre (erro, tempo esgotado) não muda nada: quem trata links quebrados é o verificar.py e o fontes_links.py.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import collections
import json
import concurrent.futures
import datetime
import os
import re
import sys
import urllib.parse
import urllib.request

from base import HISTORICO, Base, hoje_iso, registar_pendencia, registo_historico, sim, texto_de_html
from comum import AGENTE, baixar

ABA = "Cursos"
MARCA = "[catálogo vazio]"
DIAS_PARADO = 21
MINIMO_PARADO = 5
MAXIMO_PAGINAS = 1500

# Frase explícita de catálogo vazio. Só vale a frase inteira, com o substantivo (cursos, turmas, vagas…).
VAZIO = re.compile(
    r"n[ãa]o\s+h[áa]\s+(?:cursos?|turmas?|vagas|[áa]reas?\s+de\s+interesse|oficinas?)\b[^.!?]{0,80}"
    r"|nenhum(?:a)?\s+(?:curso|turma|vaga|oficina)s?\s+(?:foi\s+|foram\s+)?(?:encontrad|dispon[íi]ve|cadastrad|abert)\w*"
    r"|n[ãa]o\s+existem\s+(?:cursos|turmas|vagas)\b[^.!?]{0,80}"
    r"|sem\s+(?:cursos|turmas)\s+dispon[íi]ve(?:l|is)", re.I)

# Fontes conferidas no navegador, com uma forma segura de saber se o catálogo está vazio: ocultar sem perguntar.
# Atenção: a frase no HTML não serve sozinha. Na Fundação Bradesco e no SENAI PA a frase «Não há cursos…» está sempre
# no HTML, escondida, mesmo com cursos à vista. Por isso cada fonte conhecida tem a sua própria leitura.
def bradesco_fic(url):
    """Catálogo da escola pela API que a própria página chama (POST vazio; p1 = código da escola, o que vem depois do «?»
    no link). Devolve ("vazio", frase), ("cheio", "") ou ("", "") quando não deu para saber."""
    codigo = urllib.parse.urlparse(url).query.split("&")[0]
    if not codigo:
        return "", ""
    api = "https://fundacao.bradesco/fic/AjaxRequest/ObterCatalogoDeCursos?p1=" + urllib.parse.quote(codigo, safe="") + "&p2="
    req = urllib.request.Request(api, data=b"", method="POST", headers={"User-Agent": AGENTE, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            dados = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return "", ""
    if isinstance(dados, list) and not dados:
        return "vazio", "Não há cursos para a área de interesse selecionada."
    if isinstance(dados, list):
        return "cheio", ""
    return "", ""


# (host, pedaço do caminho, função que lê a fonte)
FONTES_CONHECIDAS = [
    ("fundacao.bradesco", "/fic/CatalogoCursos", bradesco_fic),
]

# Sites em que a frase de vazio faz parte do molde da página (está sempre no HTML, escondida): não acusar.
FRASE_NO_MOLDE = ("senaipa.org.br",)

# Origens sem leitor próprio (cartões feitos à mão ou pela tarefa diária): são as que podem ficar paradas sem ninguém ver.
ORIGENS_SEM_LEITOR = ("página oficial", "edital", "navegador (Chrome)", "chatgpt", "notícia oficial", "rotina", "")


def fonte_conhecida(url):
    p = urllib.parse.urlparse(url or "")
    for host, caminho, leitor in FONTES_CONHECIDAS:
        if (p.hostname or "").lower().endswith(host) and caminho.lower() in p.path.lower():
            return leitor
    return None


def ler(url):
    try:
        return url, texto_de_html(baixar(url, timeout=25)), ""
    except Exception as e:  # noqa: BLE001
        return url, "", str(e)[:120]


def dias_desde(valor, hoje):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(valor or ""))
    if not m:
        return None
    return (hoje - datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))).days


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    hoje_txt = hoje_iso()
    hoje = datetime.date.fromisoformat(hoje_txt)
    linhas = base.tabela(ABA)

    publicados = [r for r in linhas if r.get("Estado") in ("Novo", "Publicado")]
    sem_auto = [r for r in publicados if str(r.get("Verificar automaticamente", "")).strip() != ""
                and not sim(r.get("Verificar automaticamente"))]
    marcados = [r for r in linhas if r.get("Estado") == "Oculto" and MARCA in (r.get("Notas") or "")]

    def botao(r):
        return (r.get("Página do curso") or r.get("Link") or "").strip()

    urls = []
    for r in sem_auto:
        u = botao(r)
        if (u.startswith("http") and not u.lower().split("?")[0].endswith(".pdf") and u not in urls
                and not fonte_conhecida(u) and not (urllib.parse.urlparse(u).hostname or "").endswith(FRASE_NO_MOLDE)):
            urls.append(u)
    print(f"Publicados: {len(publicados)}; sem verificação automática: {len(sem_auto)}; ocultos por este passo: "
          f"{len(marcados)}; páginas a ler: {len(urls)}")
    if len(urls) > MAXIMO_PAGINAS:  # roda a lista: cada dia começa noutro ponto, e em poucos dias passa por todas
        inicio = (hoje.toordinal() * MAXIMO_PAGINAS) % len(urls)
        urls = (urls[inicio:] + urls[:inicio])[:MAXIMO_PAGINAS]
        print(f"  (lidas {len(urls)} nesta corrida, a partir da posição {inicio})")

    paginas, falhas = {}, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for u, texto, erro in ex.map(ler, urls):
            if erro:
                falhas += 1
            else:
                paginas[u] = texto
    print(f"Páginas lidas: {len(paginas)}; não abriram: {falhas}")

    alteracoes, historico, pendencias = [], [], []
    por_host = collections.Counter()
    estado_fonte = {}

    def conhecida(u):
        if u not in estado_fonte:
            estado_fonte[u] = fonte_conhecida(u)(u)
        return estado_fonte[u]

    suspeitas = collections.defaultdict(list)
    for r in sem_auto:
        u = botao(r)
        if fonte_conhecida(u):
            situacao, frase = conhecida(u)
            if situacao == "vazio":
                nota = f"{hoje_txt}: {MARCA} ocultado pela rotina (M43): a página do botão diz «{frase}» ({u})."
                depois = {"Estado": "Oculto", "Notas": ((r.get("Notas") or "") + " " + nota).strip()}
                alteracoes.append((r["_linha"], depois))
                historico.append(registo_historico(r, "Catálogo vazio (M43)", "Oculto", depois, frase))
                por_host[urllib.parse.urlparse(u).hostname] += 1
                print(f"  ⨯ {r.get('ID')} {r.get('Título', '')[:70]}")
            continue
        m = VAZIO.search(paginas.get(u) or "")
        if m:
            suspeitas[(urllib.parse.urlparse(u).hostname, m.group(0)[:100])].append((r, u))
    for (host, frase), casos in sorted(suspeitas.items(), key=lambda x: -len(x[1])):
        r, u = casos[0]
        print(f"  ? {host}: {len(casos)} curso(s) com «{frase}» (ex.: {r.get('ID')} {u})")
        pendencias.append((f"{len(casos)} curso(s) de {host} cujo botão abre uma página com a frase «{frase}» "
                           f"(ex.: {r.get('ID')} {r.get('Título', '')[:70]})",
                           "Abrir a página no navegador. Sem cursos à vista: ocultar os cartões e dar leitura própria à "
                           "fonte (FONTES_CONHECIDAS). Frase escondida no molde da página: acrescentar o site a "
                           "FRASE_NO_MOLDE (catalogo_vazio.py).", u))

    for r in marcados:
        u = botao(r)
        if fonte_conhecida(u) and conhecida(u)[0] == "cheio":
            pendencias.append((f"Catálogo voltou a ter cursos: {r.get('ID')} {r.get('Título', '')[:100]}",
                               "Refazer a lista de cursos do cartão pela página oficial e voltar a publicar (tirar a marca "
                               f"{MARCA} das Notas).", u))
            print(f"  ↺ {r.get('ID')} {r.get('Título', '')[:70]}: o catálogo voltou")

    linhas_sem_auto = {r["_linha"] for r in sem_auto}
    parados = collections.Counter()
    for r in publicados:
        d = dias_desde(r.get("Última verificação"), hoje)
        if d is None or d > DIAS_PARADO:
            parados[((r.get("Origem") or "").strip(), "desligada" if r["_linha"] in linhas_sem_auto else "automática")] += 1
    print(f"Publicados sem verificação há mais de {DIAS_PARADO} dias: {sum(parados.values())}")
    for (origem, modo), n in parados.most_common(40):
        print(f"  {n:5d}  {origem}  (verificação {modo})")
        if n >= MINIMO_PARADO and origem in ORIGENS_SEM_LEITOR:
            pendencias.append((f"{n} cursos publicados da origem «{origem}» sem verificação há mais de {DIAS_PARADO} dias "
                               f"(verificação automática {modo})",
                               "Abrir dois ou três no navegador e conferir se o botão ainda leva a cursos abertos; decidir "
                               "se a origem precisa de leitor próprio ou de entrar em FONTES_CONHECIDAS (catalogo_vazio.py).",
                               f"origem:{origem}"))

    print(f"Ocultar agora: {len(alteracoes)} ({dict(por_host)}); pendências: {len(pendencias)}")
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    base.atualizar(ABA, alteracoes)
    if historico:
        base.acrescentar(HISTORICO, historico)
    for problema, verificar, link in pendencias:
        registar_pendencia(base, problema, verificar, link, origem="catalogo_vazio")
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
