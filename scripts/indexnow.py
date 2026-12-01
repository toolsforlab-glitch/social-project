"""Avisa os buscadores (Bing, Yandex, Seznam, Naver e outros que usam o IndexNow) das páginas que mudaram na última
publicação do site (1/12/2026, preparação para o Bing). O Google não usa o IndexNow: para ele vale o sitemap.

A chave do IndexNow é pública por definição: fica num ficheiro docs/<chave>.txt servido pelo site, que prova aos
buscadores que o aviso vem do dono do domínio. O endereço vem de docs/CNAME.
Uso (no fluxo «Atualizar o site», só quando houve publicação): python3 scripts/indexnow.py
"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS = os.path.join(RAIZ, "docs")
MAXIMO = 10000  # limite do IndexNow por pedido


def main():
    try:
        host = open(os.path.join(DOCS, "CNAME"), encoding="utf-8").read().strip()
    except OSError:
        print("Sem docs/CNAME: IndexNow não avisado.")
        return 0
    chaves = [os.path.basename(f)[:-4] for f in glob.glob(os.path.join(DOCS, "*.txt"))
              if re.fullmatch(r"[0-9a-f]{32}", os.path.basename(f)[:-4])]
    if not chaves:
        print("Sem ficheiro de chave em docs/: IndexNow não avisado.")
        return 0
    chave = chaves[0]
    mudados = subprocess.run(["git", "diff", "--name-only", "HEAD~1", "HEAD", "--", "docs"], cwd=RAIZ,
                             capture_output=True, text=True).stdout.split()
    urls = []
    for f in mudados:
        if not f.endswith(".html") or not os.path.exists(os.path.join(RAIZ, f)):
            continue
        nome = f[len("docs/"):]
        urls.append(f"https://{host}/" + ("" if nome == "index.html" else nome))
    if not urls:
        print("Nenhuma página mudou: IndexNow não avisado.")
        return 0
    corpo = json.dumps({"host": host, "key": chave, "keyLocation": f"https://{host}/{chave}.txt",
                        "urlList": urls[:MAXIMO]}).encode("utf-8")
    pedido = urllib.request.Request("https://api.indexnow.org/indexnow", data=corpo,
                                    headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r:
            print(f"IndexNow: {len(urls[:MAXIMO])} páginas avisadas (resposta {r.status}).")
    except Exception as e:  # o aviso é um extra: nunca falha a publicação
        print(f"IndexNow não avisado: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
