"""Procura, uma vez por semana, links de apostas ou de remédios escondidos nos sites para onde o site manda as pessoas
(regra de 28/11/2026, depois do caso do Moodle do IFRS).

Para cada domínio dos cursos publicados lê a página inicial e um link de curso, e procura palavras típicas de
spam de SEO («slot gacor», «togel», «rajabandot», «viagra»… sempre como palavra inteira: «especialista» não conta como
«cialis»). Se encontrar, abre uma pendência com a página e o trecho, para uma pessoa decidir se os cursos desse site
ficam ocultos. Não muda cursos nem turmas.

Vigia também o Moodle de cursos abertos do IFRS (moodle.ifrs.edu.br), que a 28/11/2026 tinha em todas as páginas um
bloco escondido com 35 links de apostas: quando o bloco desaparecer, abre uma pendência a dizer que o leitor desses
cursos já pode ser criado.
"""
import re
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from base import Base, registar_pendencia
from comum import AGENTE
import urllib.request

SPAM = re.compile(r"\b(slot\s?gacor|slot\s?777|slot88|slot\s?maxwin|slot\s?deposit|togel|rajabandot|judi\s?online|"
                  r"situs\s?toto|bandar\s?togel|sbobet|bokep|casino\s?online|rtp\s?gacor|jogo\s?do\s?tigrinho|"
                  r"fortune\s?tiger|viagra|cialis)\b", re.I)
IFRS = "https://moodle.ifrs.edu.br/course/index.php?categoryid=34"


def ler(url):
    """Lê no máximo 3 MB (algumas páginas têm 40 MB) com 20 s por operação; falha conta como «não abriu»."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read(3_000_000).decode("utf-8", "replace")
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
    with ThreadPoolExecutor(16) as ex:
        resultados = list(ex.map(procurar, sorted(dominios.items())))
    sem_leitura = [h for h, lidas, _ in resultados if not lidas]
    com_spam = [(h, a) for h, _, a in resultados if a]
    print(f"Spam escondido: {len(dominios)} domínios; {len(dominios) - len(sem_leitura)} lidos; {len(com_spam)} com palavras de spam.")
    if sem_leitura:
        print("  não abriram a partir do GitHub: " + ", ".join(sem_leitura))
    for h, achados in com_spam:
        u, n, palavras, escondido = achados[0]
        print(f"  !!! {u}: {n} ocorrências ({palavras}); escondido: {escondido}")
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
            print("Moodle do IFRS: sem palavras de spam nesta leitura.")
            registar_pendencia(
                base, ("O Moodle de cursos abertos do IFRS já não tem o bloco escondido de links de apostas visto a 28/11/2026. "
                       "Pode ser criado o leitor dos cursos gratuitos e abertos do IFRS (peça ao Claude)."),
                "Confirmar no código-fonte que o bloco saiu e decidir se os cursos do IFRS entram.", IFRS + "#limpo",
                origem="vigiar_spam.py")
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
