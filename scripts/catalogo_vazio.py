"""Catálogo vazio: fecha o cartão cujo botão abre uma página oficial que diz que não há cursos (regra M43).

Porquê (02/01/2027, falha achada pelo responsável no celular): os 37 cartões gerais das escolas da Fundação Bradesco
tinham a verificação automática desligada (o catálogo era montado com JavaScript) e a última verificação era de
10/12/2026. Na virada do ano a Fundação esvaziou o catálogo: o link abria, mas a página dizia «Não há cursos para a
área de interesse selecionada», e o cartão continuava a prometer 25 cursos e lista de espera.

O que faz, todos os dias, sem Claude:
1. Lê a página do botão de cada curso Publicado ou Novo que o verificar.py não lê («Verificar automaticamente» FALSE)
   e procura uma frase que diga, com todas as letras, que não há cursos, turmas ou vagas.
2. Fonte conhecida (FONTES_CONHECIDAS, frase escrita depois de abrir a página no navegador): o cartão passa a Oculto
   na hora, com a frase e a data nas Notas e a marca MARCA, e fica uma linha no Histórico de verificações.
3. Outra fonte: não oculta sozinho (a frase pode falar de outra coisa); abre pendência para uma pessoa conferir.
4. Cartão ocultado por este passo cuja página voltou a ter cursos: abre pendência para refazer o cartão (a lista de
   cursos pode ter mudado); não volta a publicar sozinho.
5. Mostra quantos cursos publicados estão sem verificação há mais de DIAS_PARADO dias, por origem, e abre uma
   pendência por origem acima de MINIMO_PARADO cursos.

Página que não abre (erro, tempo esgotado) não muda nada: quem trata links quebrados é o verificar.py e o fontes_links.py.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import collections
import concurrent.futures
import datetime
import os
import re
import sys
import urllib.parse

from base import HISTORICO, Base, hoje_iso, registar_pendencia, registo_historico, sim, texto_de_html
from comum import baixar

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

# Fontes em que a frase foi lida no navegador e quer dizer «este catálogo está vazio»: ocultar sem perguntar.
# (host, pedaço do caminho, expressão da frase de vazio, expressão que prova que há cursos)
FONTES_CONHECIDAS = [
    ("fundacao.bradesco", "/fic/CatalogoCursos", re.compile(r"N[ãa]o h[áa] cursos para a [áa]rea de interesse selecionada", re.I),
     re.compile(r"Mais informa[çc][õo]es", re.I)),
]


def fonte_conhecida(url):
    p = urllib.parse.urlparse(url or "")
    for host, caminho, vazio, cheio in FONTES_CONHECIDAS:
        if (p.hostname or "").lower().endswith(host) and caminho.lower() in p.path.lower():
            return vazio, cheio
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
    for r in sem_auto + marcados:
        u = botao(r)
        if u.startswith("http") and not u.lower().split("?")[0].endswith(".pdf") and u not in urls:
            urls.append(u)
    print(f"Publicados: {len(publicados)}; sem verificação automática: {len(sem_auto)}; ocultos por este passo: "
          f"{len(marcados)}; páginas a ler: {len(urls)}")
    if len(urls) > MAXIMO_PAGINAS:
        conhecidas = [u for u in urls if fonte_conhecida(u)]
        urls = conhecidas + [u for u in urls if u not in conhecidas][:MAXIMO_PAGINAS - len(conhecidas)]
        print(f"  (lidas só {len(urls)} nesta corrida)")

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
    for r in sem_auto:
        u = botao(r)
        texto = paginas.get(u)
        if texto is None:
            continue
        conhecida = fonte_conhecida(u)
        if conhecida:
            m = conhecida[0].search(texto)
            if m and not conhecida[1].search(texto):
                nota = f"{hoje_txt}: {MARCA} ocultado pela rotina (M43): a página do botão diz «{m.group(0)}» ({u})."
                depois = {"Estado": "Oculto", "Notas": ((r.get("Notas") or "") + " " + nota).strip()}
                alteracoes.append((r["_linha"], depois))
                historico.append(registo_historico(r, "Catálogo vazio (M43)", "Oculto", depois, m.group(0)))
                por_host[urllib.parse.urlparse(u).hostname] += 1
                print(f"  ⨯ {r.get('ID')} {r.get('Título', '')[:70]}")
            continue
        m = VAZIO.search(texto)
        if m:
            pendencias.append((f"Página do botão pode estar vazia: «{m.group(0)[:120]}» — {r.get('ID')} {r.get('Título', '')[:90]}",
                               "Abrir a página do botão. Se não houver cursos, ocultar o cartão; se a frase for de outro "
                               "assunto, marcar Feito. Se a fonte se repetir, acrescentar a FONTES_CONHECIDAS (catalogo_vazio.py).", u))
            print(f"  ? {r.get('ID')} {r.get('Título', '')[:60]}: «{m.group(0)[:80]}»")

    for r in marcados:
        u = botao(r)
        texto = paginas.get(u)
        conhecida = fonte_conhecida(u)
        if texto is None or not conhecida:
            continue
        if conhecida[1].search(texto) and not conhecida[0].search(texto):
            pendencias.append((f"Catálogo voltou a ter cursos: {r.get('ID')} {r.get('Título', '')[:100]}",
                               "Refazer a lista de cursos do cartão pela página oficial e voltar a publicar (tirar a marca "
                               f"{MARCA} das Notas).", u))
            print(f"  ↺ {r.get('ID')} {r.get('Título', '')[:70]}: o catálogo voltou")

    linhas_sem_auto = {r["_linha"] for r in sem_auto}
    parados = collections.Counter()
    for r in publicados:
        d = dias_desde(r.get("Última verificação"), hoje)
        if d is None or d > DIAS_PARADO:
            parados[(r.get("Origem") or "(sem origem)", "desligada" if r["_linha"] in linhas_sem_auto else "automática")] += 1
    print(f"Publicados sem verificação há mais de {DIAS_PARADO} dias: {sum(parados.values())}")
    for (origem, modo), n in parados.most_common(40):
        print(f"  {n:5d}  {origem}  (verificação {modo})")
        if n >= MINIMO_PARADO:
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
