import json, time, urllib.request
for q in ["pagina=1", "pagina=1&tamanho=100", "pagina=1&pageSize=100", "pagina=1&itensPorPagina=100", "pagina=1&take=100",
          "pagina=1&limite=100", "pagina=1&quantidade=100", "pagina=1&size=100", "pagina=1&registros=100", "pagina=1&per_page=100",
          "pagina=1&regiao=ER01"]:
    t0 = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request("https://www.sistemafaemg.org.br/requisitar-cursos?" + q,
                                   headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}), timeout=90).read()
        d = json.loads(r); print(q, d["total"], len(d["items"]), f"{time.time()-t0:.1f}s")
    except Exception as e:
        print(q, type(e).__name__, f"{time.time()-t0:.1f}s")
