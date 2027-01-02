"""Mackenzie: cursos on-line gratuitos de extensão (mackenzie.br/cursosgratuitos). Leitor por código (T3).

Catálogo achado na varredura F14 (02/01/2027); ordem e critério aprovados pelo responsável («Ok de acordo», 02/01/2027):
declaração de participação aceita, só cursos ligados ao trabalho (F10).
Lê a lista, abre a página de cada curso e tira título, área, objetivo e carga horária. Uma linha por curso (M8). Só
entra curso com a frase «Curso on-line gratuito» na própria página e com 4 horas ou mais (I11). O botão abre a página
do curso no site do Mackenzie, que tem o «Matricule-se» (M34). Universidade grande: sem checagem F13.
Cursos que saírem do catálogo não são ocultados por este passo: fica o aviso na saída.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import datetime
import hashlib
import html
import os
import re
import urllib.request

from base import Base, DESCRICAO_PAGINA, HISTORICO, VERIFICACAO_INICIAL, registo_historico

SITE = "https://www.mackenzie.br"
LISTA = SITE + "/cursosgratuitos"
ENTIDADE = "Universidade Presbiteriana Mackenzie"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36"
F_GRATIS = "Curso on-line gratuito"
F_DECL = ("Os cursos de extensão gratuitos não geram certificados, e sim declaração de participação na sua conclusão.")
# F10: só os ligados ao trabalho. Ficam fora os acadêmicos, os culturais e os de saúde pessoal (lista conferida com o
# responsável a 02/01/2027). Curso novo no catálogo entra; se for de um destes tipos, acrescentar aqui.
FORA_F10 = {
    "introdução à astronomia", "nanotecnologia",
    "ferramentas de inteligência artificial para pesquisa em administração",
    "desenvolvendo uma base de conhecimento para pesquisa com o software obsidian",
    "criação de assistentes de pesquisa com gpts personalizados no chatgpt e notebooklm",
    "direitos humanos na infoesfera e república digital", "ciência da felicidade",
    "emagrecedores: tudo o que você gostaria de saber e nunca teve para quem perguntar",
    "a importância da atividade física para pessoas com tdah",
    "introdução à fitoterapia: conhecimento natural para a saúde e bem-estar",
    "a epistemologia de karl popper", "mary chamberlain e a escola missionária em são paulo",
    "o brasil na historiografia dos autores esquecidos", "educação ambiental para uma sociedade sustentável",
    "o futuro da energia e da sustentabilidade",
    "capacidade de carga de fundações profundas: método décourt-quaresma",
}
NEC = {"tecnologia e inovação": "tecnologia, profissao", "estratégia e negócios": "negocio, profissao"}


def pedir(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def paragrafos(pagina):
    m = re.search(r"(?s)<main.*?</main>", pagina)
    corpo = m.group(0) if m else pagina
    corpo = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", corpo)
    corpo = re.sub(r"<(p|h\d|li|div|br)[^>]*>", " ¶ ", corpo)
    texto = html.unescape(re.sub(r"<[^>]+>", " ", corpo))
    return [re.sub(r"\s+", " ", p).strip() for p in texto.split("¶") if p.strip()]


def depois_de(ps, rotulo, ate):
    """Parágrafos entre o rótulo e o primeiro dos rótulos de paragem."""
    try:
        i = max(k for k, p in enumerate(ps) if p.lower() == rotulo.lower())
    except ValueError:
        return []
    fim = next((k for k in range(i + 1, len(ps)) if ps[k].lower() in ate), len(ps))
    return ps[i + 1:fim]


def ler_curso(caminho):
    url = SITE + caminho
    pagina = pedir(url)
    ps = paragrafos(pagina)
    t = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", pagina)
    titulo = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t.group(1)))).strip() if t else ""
    texto = " ".join(ps)
    h = re.search(r"O curso tem duração de (\d+) ?horas?", texto)
    paragens = {"conteúdo programático", "métodos de ensino", "carga horária", "área de conhecimento", "certificado"}
    objetivo = " ".join(depois_de(ps, "Objetivo", paragens))
    area = " ".join(depois_de(ps, "Área de conhecimento", paragens))[:60]
    return {"url": url, "titulo": titulo, "horas": int(h.group(1)) if h else 0, "objetivo": objetivo, "area": area,
            "gratis": F_GRATIS in texto, "declaracao": F_DECL in texto,
            "frase_horas": h.group(0) if h else ""}


def linha(c, hoje):
    cid = "C-" + hashlib.sha1(("mackenzie-gratuito|" + c["url"].split("/cursosgratuitos/")[1]).encode("utf-8")).hexdigest()[:8]
    desc = c["objetivo"][:600].rsplit(" ", 1)[0] if len(c["objetivo"]) > 600 else c["objetivo"]
    como = ("1. O botão abre a página do curso no site do Mackenzie.\n"
            "2. Clique em «Matricule-se» e depois em «Curso on-line gratuito».\n"
            "3. Isso abre o ambiente de cursos on-line gratuitos do Mackenzie, onde se faz o curso.\n"
            "4. Não há prazo nem turma: o curso é feito no seu ritmo.")
    evid = [f"gratuito: «{F_GRATIS}» ({c['url']}; lido a {hoje})", f"duração: «{c['frase_horas']}.» ({c['url']})"]
    if c["declaracao"]:
        evid.append(f"certificado: «{F_DECL}» ({c['url']})")
    return {
        "ID": cid, "Estado": "Publicado", "Título": f"{c['titulo']} – Mackenzie", "Entidade": ENTIDADE,
        "Link": c["url"], "Local": "online", "Modalidade": "online", "País": "BR", "Região": "", "Cidade": "",
        "Descrição": desc + (" O curso não dá certificado: dá uma declaração de participação, gratuita, a quem fizer o "
                             "exercício final com nota 7 ou mais." if c["declaracao"] else ""),
        "Origem da descrição": DESCRICAO_PAGINA,
        "Necessidades": NEC.get(c["area"].lower(), "profissao"), "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "", "Certificado": "sem certificado" if c["declaracao"] else "desconhecido",
        "Inscrições até": "", "Início": "", "Duração": f"{c['horas']} horas", "Turno": "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "mackenzie_gratuitos",
        "Notas": (f"{hoje}: criado pelo passo mackenzie_gratuitos.py a partir do catálogo de cursos on-line gratuitos "
                  f"do Mackenzie ({LISTA}). Área no site: {c['area'] or 'não indicada'}. "
                  + ("Não dá certificado; dá declaração de participação a quem fizer o exercício com nota 7 ou mais."
                     if c["declaracao"] else "")),
        "Como me inscrever": como,
        **VERIFICACAO_INICIAL,
        "Nota da verificação": f"{hoje}: lida a página do curso no site do Mackenzie.",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": " | ".join(evid),
        "Campos comprovados": "gratuito, duração" + (", certificado" if c["declaracao"] else ""),
        "O que falta confirmar": "Se o ambiente dos cursos pede cadastro antes de começar.",
        "Página do curso": c["url"], "Destino do link": "pagina",
    }


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    hoje = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).date().isoformat()
    lista = pedir(LISTA)
    caminhos = list(dict.fromkeys(re.findall(r'href="(/cursosgratuitos/[a-z0-9\-]+/[a-z0-9\-]+)"', lista)))
    print(f"Páginas de curso na lista: {len(caminhos)}.")
    if len(caminhos) < 10:
        print("Lista curta demais: o site mudou ou recusou a leitura. Nada gravado.")
        return 0
    feitos, fora, vistos = [], [], set()
    for cam in caminhos:
        try:
            c = ler_curso(cam)
        except Exception as e:  # noqa: BLE001
            fora.append(f"{cam}: erro de leitura ({e})")
            continue
        chave = c["titulo"].lower()
        if not c["titulo"] or not c["gratis"] or c["horas"] < 4 or not c["objetivo"]:
            fora.append(f"{cam}: título «{c['titulo']}», gratuito={c['gratis']}, horas={c['horas']}, "
                        f"objetivo={'sim' if c['objetivo'] else 'não'}")
            continue
        if chave in FORA_F10:
            fora.append(f"{cam}: fora pela F10 («{c['titulo']}»)")
            continue
        if chave in vistos:
            fora.append(f"{cam}: repetido («{c['titulo']}»)")
            continue
        vistos.add(chave)
        feitos.append(linha(c, hoje))
    base = Base()
    tabela = base.tabela("Cursos")
    ids = {r.get("ID") for r in tabela}
    novos = [c for c in feitos if c["ID"] not in ids]
    print(f"Cursos lidos e válidos: {len(feitos)}. Novos: {len(novos)}. Fora: {len(fora)}.")
    for f in fora:
        print("  FORA", f)
    for c in novos:
        print(" ", c["ID"], c["Título"], "|", c["Duração"], "|", c["Necessidades"])
    atuais = {c["ID"] for c in feitos}
    sumidos = [r.get("ID") for r in tabela if r.get("Origem") == "mackenzie_gratuitos" and r.get("ID") not in atuais
               and r.get("Estado") == "Publicado"]
    if sumidos:
        print("Publicados que já não estão no catálogo (ver à mão):", ", ".join(sumidos))
    if ensaio:
        if feitos:
            print(feitos[0]["Descrição"][:300])
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    if novos:
        base.acrescentar("Cursos", novos)
        base.acrescentar(HISTORICO, [registo_historico(c, "Mackenzie", "Publicado", c, c["Link"]) for c in novos])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
