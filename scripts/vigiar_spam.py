"""Procura, uma vez por semana, links de apostas ou de remédios escondidos nos sites para onde o site manda as pessoas
(regra de 28/11/2026, depois do caso do Moodle do IFRS).

Para cada domínio dos cursos publicados lê a página inicial e um link de curso, e procura palavras típicas de
spam de SEO («slot gacor», «togel», «rajabandot», «viagra»… sempre como palavra inteira: «especialista» não conta como
«cialis»). Se encontrar, abre uma pendência com a página e o trecho, para uma pessoa decidir se os cursos desse site
ficam ocultos. Não muda cursos nem turmas.

Vigia também o Moodle de cursos abertos do IFRS (moodle.ifrs.edu.br), que a 28/11/2026 tinha em todas as páginas um
bloco escondido com 35 links de apostas. A 29/11/2026 o responsável decidiu que esses cursos entram (`ifrs_moodle.py`):
o domínio está em DECIDIDOS e já não abre pendência; o registo da rotina continua a dizer se o bloco lá está.
"""
import os
import re
import socket
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from base import Base, registar_pendencia
from comum import AGENTE
import urllib.request

SPAM = re.compile(r"\b(slot\s?gacor|slot\s?777|slot88|slot\s?maxwin|slot\s?deposit|togel|rajabandot|judi\s?online|"
                  r"situs\s?toto|bandar\s?togel|sbobet|bokep|casino\s?online|rtp\s?gacor|jogo\s?do\s?tigrinho|"
                  r"fortune\s?tiger|viagra|cialis)\b", re.I)
IFRS = "https://moodle.ifrs.edu.br/course/index.php?categoryid=34"
# domínios com spam já vistos e decididos pelo responsável (os cursos ficam publicados); só se diz no registo da rotina
DECIDIDOS = {"moodle.ifrs.edu.br": "29/11/2026: o responsável decidiu que os cursos do IFRS entram apesar do spam escondido"}


def ler(url):
    """Lê no máximo 3 MB (algumas páginas têm 40 MB) com 20 s por operação; falha conta como «não abriu»."""
    inicio = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=15) as r:
            partes, total = [], 0
            while total < 3_000_000 and time.time() - inicio < 30:  # páginas que chegam a conta-gotas não prendem a rotina
                bloco = r.read(65536)
                if not bloco:
                    break
                partes.append(bloco)
                total += len(bloco)
            return b"".join(partes).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None


def procurar(par):
    host, urls = par
    achados, lidas = [], 0
    for u in ["https://" + host + "/"] + urls[:1]:
        pagina = ler(u)
        if pagina is None:
            continue
        lidas += 1
        ms = list(SPAM.finditer(pagina))
        if ms:
            i = ms[0].start()
            escondido = bool(re.search(r"display\s*:\s*none|visibility\s*:\s*hidden", pagina[max(0, i - 3000):i], re.I))
            palavras = ", ".join(sorted({m.group(0).lower() for m in ms})[:6])
            achados.append((u, len(ms), palavras, escondido))
    return host, lidas, achados


def main():
    socket.setdefaulttimeout(15)
    base = Base()
    dominios = {}
    for r in base.tabela("Cursos"):
        if r.get("Estado") != "Publicado":
            continue
        u = (r.get("Link") or "").strip()
        if not u.startswith("http"):
            continue
        h = urllib.parse.urlparse(u).hostname or ""
        lista = dominios.setdefault(h, [])
        if not lista:
            lista.append(u)
    print(f"Spam escondido: a ler {len(dominios)} domínios…", flush=True)
    ex = ThreadPoolExecutor(16)
    futuros = [ex.submit(procurar, par) for par in sorted(dominios.items())]
    resultados = []
    limite = time.time() + 600  # 10 minutos no total
    for f, (h, _) in zip(futuros, sorted(dominios.items())):
        try:
            resultados.append(f.result(timeout=max(1, limite - time.time())))
        except Exception:  # noqa: BLE001
            resultados.append((h, 0, []))
    ex.shutdown(wait=False, cancel_futures=True)
    sem_leitura = [h for h, lidas, _ in resultados if not lidas]
    com_spam = [(h, a) for h, _, a in resultados if a]
    print(f"Spam escondido: {len(dominios)} domínios; {len(dominios) - len(sem_leitura)} lidos; {len(com_spam)} com palavras de spam.")
    if sem_leitura:
        print("  não abriram a partir do GitHub: " + ", ".join(sem_leitura))
    for h, achados in com_spam:
        u, n, palavras, escondido = achados[0]
        print(f"  !!! {u}: {n} ocorrências ({palavras}); escondido: {escondido}")
        if h in DECIDIDOS:
            print(f"      (já decidido: {DECIDIDOS[h]})")
            continue
        registar_pendencia(
            base, (f"Possível invasão em {h}: a página {u} tem {n} ocorrências de palavras de spam ({palavras})"
                   + (", dentro de um bloco escondido" if escondido else "") + ". Os cursos deste site continuam publicados."),
            "Se o site foi invadido (ver o código-fonte) e se os cursos deste site devem ficar ocultos até ser limpo.",
            u, origem="vigiar_spam.py")
    pagina = ler(IFRS)
    if pagina is not None:
        if SPAM.search(pagina):
            print("Moodle do IFRS: o bloco de links de apostas continua lá.")
        else:
            print("Moodle do IFRS: sem palavras de spam nesta leitura (os cursos já entram desde 29/11, ifrs_moodle.py).")
    base.guardar()
    return 0


if __name__ == "__main__":
    codigo = main()
    sys.stdout.flush()
    os._exit(codigo)  # não esperar por leituras penduradas que passaram do limite
