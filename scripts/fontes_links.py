"""Confere todos os dias se o link da fonte (notícia oficial ou edital) de cada curso ainda abre.

Porquê (28/12/2026, pedido do responsável: «para não dar erro na próxima turma»): desde essa data a página do curso
mostra, por baixo do botão, o link da fonte («Ler a página oficial com as regras» ou «Ver o edital (PDF)») quando o
botão leva a outro lugar (regra M34). A verificação diária (verificar.py) confere o botão, não este link.

O que faz, sem Claude e sem alterar a planilha:
- lê os links da fonte dos cursos visíveis (docs/dados/cursos.json, campo «fonte_url», da última publicação);
- abre cada um (um pedido por endereço). Só 404 e 410 contam como falha: 403, erros de rede e tempo esgotado são
  recusas ao GitHub, comuns em sites de prefeituras, e não dizem que a página saiu do ar;
- com 2 falhas seguidas (dois dias), o endereço entra em «quebrados» (estado/fontes_links.json): construir_site.py
  deixa de mostrar esse link na página e abre-se uma pendência para trocar a notícia pela do ciclo atual;
- quando o endereço volta a abrir, sai da lista sozinho.
SECO=1 só mostra o diagnóstico.
"""
import collections
import json
import os
import sys

from comum import caminho, gravar_json, hoje, ler_json, verificar_link

ESTADO = "estado/fontes_links.json"
FALHAS_PARA_QUEBRADO = 2


def main():
    seco = bool(os.environ.get("SECO") or os.environ.get("ENSAIO_PLANILHA"))
    try:
        cursos = json.load(open(caminho("docs", "dados", "cursos.json"), encoding="utf-8"))["cursos"]
    except (OSError, ValueError, KeyError) as e:
        print(f"Links da fonte: não li docs/dados/cursos.json ({type(e).__name__}); fica para amanhã.")
        return 0
    por_url = collections.defaultdict(list)
    for c in cursos:
        u = str(c.get("fonte_url") or "")
        if u.startswith("http"):
            por_url[u].append(c.get("id", ""))
    estado = ler_json(ESTADO, {}) or {}
    antes = estado.get("links", {})
    ja_quebrados = set(estado.get("quebrados", []))
    dia = hoje().isoformat()
    links, contagem = {}, collections.Counter()
    for u in sorted(por_url):
        codigo = verificar_link(u, timeout=20)
        contagem[codigo] += 1
        if codigo in (404, 410):
            a = antes.get(u, {})
            links[u] = {"falhas": int(a.get("falhas", 0)) + 1, "codigo": codigo, "desde": a.get("desde") or dia,
                        "cursos": sorted(por_url[u])[:20], "n_cursos": len(por_url[u])}
    quebrados = sorted(u for u, x in links.items() if x["falhas"] >= FALHAS_PARA_QUEBRADO)
    novos = [u for u in quebrados if u not in ja_quebrados]
    print(f"Links da fonte: {len(por_url)} endereços em {sum(len(v) for v in por_url.values())} cursos; "
          f"respostas: {dict(sorted(contagem.items()))}; com falha: {len(links)}; quebrados: {len(quebrados)}.")
    for u in novos:
        print(f"  quebrado: {u} ({links[u]['codigo']}, {links[u]['n_cursos']} cursos)")
    if seco:
        return 0
    gravar_json(ESTADO, {"_sobre": "Links da fonte (notícia ou edital) que deixaram de abrir. fontes_links.py; ver o "
                                   "cabeçalho do script. «quebrados» não aparecem nas páginas dos cursos.",
                         "visto_em": dia, "links": links, "quebrados": quebrados})
    if novos:
        try:
            from base import Base, registar_pendencia
            base = Base()
            for u in novos:
                x = links[u]
                registar_pendencia(base, f"Link da fonte fora do ar ({x['codigo']}) em {x['n_cursos']} curso(s): "
                                         f"{', '.join(x['cursos'][:6])}. A página já não mostra esse link.",
                                   "Trocar a coluna «Link» pela notícia oficial ou pelo edital do ciclo em vigor (M34: o "
                                   "botão e a fonte trocam-se juntos) ou, se o curso acabou, encerrá-lo.", u,
                                   origem="fontes_links.py")
            base.guardar()
        except Exception as e:  # noqa: BLE001
            print(f"  ! pendência não registada ({e})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
