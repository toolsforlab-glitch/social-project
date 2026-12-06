"""Ajuda de custo, transporte ou alimentação lida da página oficial de cada curso, por código (6/12/2026, pedido do
responsável). Para cada curso visível no site, presencial ou misto, com a coluna «Ajuda de custo ou transporte» vazia,
lê o Link e a Página do curso e procura uma frase que diga que o aluno recebe a ajuda (ajuda.frase_da_ajuda). Se
encontrar, grava a frase tal como está na página (no site, a etiqueta diz só o tipo de ajuda e a frase aparece por
baixo), «ajuda: «…» (url)» na Evidência e «ajuda» em Campos comprovados. Sem frase, nada.

Cada curso é lido no máximo uma vez a cada 30 dias (estado/ajuda_custo.json). O passo para sozinho aos 4 minutos,
gravando o que já achou; o resto fica para a corrida seguinte. Ficam de fora os cursos com Origem «turmas» (os leitores
próprios já leem a ajuda, como o do Senac BA) e os 100% on-line.
"""
import datetime
import json
import os
import sys
import time

from ajuda import frase_da_ajuda
from base import Base, carregar_config, citacao_valida, curso_no_site, texto_de_html
from comum import baixar, caminho
from turmas import hoje_ceara

COLUNA = "Ajuda de custo ou transporte"
ESTADO = caminho("estado", "ajuda_custo.json")
DIAS = 30


def texto_de(url, cache):
    if url in cache:
        return cache[url]
    t = ""
    try:
        t = texto_de_html(baixar(url, timeout=25))
    except Exception as e:  # noqa: BLE001
        print(f"  ! {url[:90]}: {type(e).__name__}")
    cache[url] = t
    return t


def main():
    base = Base()
    cfg = carregar_config(base)
    hoje = hoje_ceara()
    corte = (datetime.date.fromisoformat(hoje) - datetime.timedelta(days=DIAS)).isoformat()
    try:
        vistos_antes = json.load(open(ESTADO, encoding="utf-8"))
    except (OSError, ValueError):
        vistos_antes = {}
    cache, alteracoes, lidos = {}, [], 0
    inicio = time.time()
    for r in base.tabela("Cursos"):
        if time.time() - inicio > 4 * 60:
            print("Ajuda de custo: 4 minutos passados; o resto fica para a próxima corrida.", flush=True)
            break
        cid = (r.get("ID") or "").strip()
        if not cid or (r.get("Origem") or "").strip() == "turmas" or (r.get("Modalidade") or "") == "online":
            continue
        if (r.get(COLUNA) or "").strip() or not curso_no_site(r, cfg) or (r.get("Situação das inscrições") or "") == "Encerrado":
            continue
        if vistos_antes.get(cid, "") >= corte:
            continue
        urls = [u for u in [r.get("Página do curso"), r.get("Link")] if u and u.startswith("http")]
        lidos += 1
        vistos_antes[cid] = hoje
        for u in dict.fromkeys(urls):
            texto = texto_de(u, cache)
            frase = frase_da_ajuda(texto)
            if not frase or not citacao_valida(frase, texto):
                continue
            ev = ((r.get("Evidência") or "") + f" | ajuda: «{frase}» ({u})").strip(" |")
            comp = ", ".join(dict.fromkeys([c.strip() for c in (r.get("Campos comprovados") or "").split(",") if c.strip()] + ["ajuda"]))
            alteracoes.append((r["_linha"], {COLUNA: frase[:400], "Evidência": ev[:3000], "Campos comprovados": comp}))
            print(f"  + {r.get('Título', '')[:60]} ({r.get('Cidade', '')}): «{frase[:160]}»")
            break
    base.atualizar("Cursos", alteracoes)
    base.guardar()
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(vistos_antes.items())), f, ensure_ascii=False, indent=0)
    print(f"\nAjuda de custo: {lidos} cursos lidos, {len(alteracoes)} com ajuda escrita na página oficial.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
