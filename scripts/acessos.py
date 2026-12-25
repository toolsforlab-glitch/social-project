"""Números de acessos para a página Números (11/12/2026, pedido do responsável).

Lê o contador anônimo do servidor da busca (Workers Analytics Engine, conjunto «estudar_acessos», preenchido por
POST /visto) e grava docs/dados/acessos.json com:
  - hoje: os 10 cursos mais abertos no dia (horário de Brasília);
  - por_estado e estados: por estado do curso (e on-line), os cursos mais abertos em 7 dias e o total, para o bloco
    «Mais procurados no seu estado» (o estado vem do curso, não da pessoa);
  - inscricoes: os 10 cursos com mais cliques no botão da inscrição nos últimos 7 dias.
Desde 12/12/2026 grava também estado/visitas.json (só para nós, não vai para o site): por dia, as visitas ao site
(uma por sessão, com a escolha no aviso de cookies: sim, nao ou pendente) e os cliques em «Aceitar» e «Não aceitar»,
para estimar que parte das visitas o Google Analytics vê.
Um curso só entra nas listas com pelo menos MINIMO registos. Cursos que já saíram do site não aparecem.
Precisa dos Secrets CLOUDFLARE_ANALYTICS_TOKEN (só leitura das estatísticas) e CLOUDFLARE_ACCOUNT_ID.
Sem a chave, avisa e sai sem erro. Rotina: .github/workflows/acessos.yml (de hora em hora).
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(RAIZ, "docs")
SAIDA = os.path.join(DOCS, "dados", "acessos.json")
MINIMO = 3
TOPO = 10
TOPO_ESTADO = 5
BRASILIA = dt.timezone(dt.timedelta(hours=-3))


def consultar(sql):
    conta, chave = os.environ.get("CF_CONTA", "").strip(), os.environ.get("CF_TOKEN", "").strip()
    pedido = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{conta}/analytics_engine/sql",
        data=(sql + " FORMAT JSON").encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {chave}", "Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(pedido, timeout=60) as r:
            return json.load(r).get("data", [])
    except urllib.error.HTTPError as e:
        # mostra a resposta do Cloudflare (nunca a chave) para se saber porque recusou
        print(f"Cloudflare recusou a consulta: HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
        diagnosticar(chave)
        raise


def diagnosticar(chave):
    """Diz se a chave em si é válida (sem mostrar a chave): /user/tokens/verify."""
    try:
        p = urllib.request.Request("https://api.cloudflare.com/client/v4/user/tokens/verify",
                                   headers={"Authorization": f"Bearer {chave}"})
        with urllib.request.urlopen(p, timeout=30) as r:
            d = json.load(r)
        print("Verificação da chave:", json.dumps(d.get("result", {}), ensure_ascii=False), d.get("errors"))
    except urllib.error.HTTPError as e:
        print(f"Verificação da chave: HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")
    print(f"(tamanho da chave: {len(chave)} caracteres)")


def por_curso(acao, desde_utc, limite):
    desde = desde_utc.strftime("%Y-%m-%d %H:%M:%S")
    linhas = consultar(
        "SELECT blob2 AS curso, SUM(_sample_interval) AS n FROM estudar_acessos "
        f"WHERE blob1 = '{acao}' AND timestamp >= toDateTime('{desde}') "
        f"GROUP BY curso ORDER BY n DESC LIMIT {limite}")
    return [(x["curso"], int(float(x["n"]))) for x in linhas if re.fullmatch(r"C-[0-9a-f]{8}", x.get("curso", ""))]


VISITAS = os.path.join(RAIZ, "estado", "visitas.json")


def visitas(agora):
    """Visitas por dia (horário de Brasília), últimos 14 dias (a soma «sete_dias» é dos 7 últimos), a parte que o Google
    Analytics vê (estimativa) e, desde 25/12/2026 (pergunta do responsável sobre quantas visitas chegam à inscrição),
    as páginas de curso abertas («acesso») e os cliques nos botões de inscrição ou edital dos cursos («inscricao»).
    Os cliques não são visitas: uma visita pode clicar em vários cursos."""
    hoje = agora.astimezone(BRASILIA).replace(hour=0, minute=0, second=0, microsecond=0)
    dias, soma = [], {"visitas": 0, "ja_aceitavam": 0, "ja_recusavam": 0, "sem_resposta": 0, "aceitaram": 0, "recusaram": 0,
                      "paginas_de_curso": 0, "cliques_inscricao": 0}
    for k in range(13, -1, -1):
        ini = (hoje - dt.timedelta(days=k)).astimezone(dt.timezone.utc)
        fim = ini + dt.timedelta(days=1)
        linhas = consultar(
            "SELECT blob1 AS a, blob3 AS e, SUM(_sample_interval) AS n FROM estudar_acessos "
            "WHERE blob1 IN ('visita', 'cookies-sim', 'cookies-nao', 'acesso', 'inscricao') "
            f"AND timestamp >= toDateTime('{ini:%Y-%m-%d %H:%M:%S}') AND timestamp < toDateTime('{fim:%Y-%m-%d %H:%M:%S}') "
            "GROUP BY a, e")
        n = {(x["a"], x["e"]): int(float(x["n"])) for x in linhas}
        d = {"dia": (hoje - dt.timedelta(days=k)).strftime("%Y-%m-%d"),
             "visitas": sum(v for (a, _), v in n.items() if a == "visita"),
             "ja_aceitavam": n.get(("visita", "sim"), 0), "ja_recusavam": n.get(("visita", "nao"), 0),
             "sem_resposta": n.get(("visita", "pendente"), 0),
             "aceitaram": n.get(("cookies-sim", "-"), 0), "recusaram": n.get(("cookies-nao", "-"), 0),
             "paginas_de_curso": sum(v for (a, _), v in n.items() if a == "acesso"),
             "cliques_inscricao": sum(v for (a, _), v in n.items() if a == "inscricao")}
        if k <= 6:
            for c in soma:
                soma[c] += d[c]
        dias.append(d)
    for d in dias + [soma]:
        # o Google Analytics vê quem já tinha aceitado e quem aceita durante a visita
        d["parte_no_ga"] = round(min(1.0, (d["ja_aceitavam"] + d["aceitaram"]) / d["visitas"]), 3) if d["visitas"] else None
    return {"atualizado": agora.astimezone(BRASILIA).strftime("%Y-%m-%dT%H:%M:%S-03:00"),
            "nota": "Contador próprio, sem cookies (desde 12/12/2026). parte_no_ga = (ja_aceitavam + aceitaram) / visitas.",
            "sete_dias": soma, "dias": dias}


def main():
    if not os.environ.get("CF_TOKEN") or not os.environ.get("CF_CONTA"):
        print("Sem CLOUDFLARE_ANALYTICS_TOKEN ou CLOUDFLARE_ACCOUNT_ID: nada a fazer.")
        return 0
    with open(os.path.join(DOCS, "dados", "cursos.json"), encoding="utf-8") as f:
        cursos = {c["id"]: c for c in json.load(f)["cursos"]}
    with open(os.path.join(DOCS, "dados", "site.json"), encoding="utf-8") as f:
        nomes = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l["rotulo"]) for l in json.load(f).get("locais", [])}
    nomes["online"] = "On-line"
    paginas = {}
    for p in glob.glob(os.path.join(DOCS, "curso-*.html")):
        m = re.search(r"-c-([0-9a-f]{8})\.html$", p)
        if m:
            paginas["C-" + m.group(1)] = os.path.basename(p)

    def item(cid, n):
        c = cursos[cid]
        lugar = c.get("cidade") or nomes.get(c.get("local", ""), "")
        return {"id": cid, "titulo": c.get("titulo", ""), "entidade": c.get("entidade", ""), "lugar": lugar,
                "local": c.get("local", ""), "pagina": paginas.get(cid, ""), "n": n}

    agora = dt.datetime.now(dt.timezone.utc)
    inicio_dia = agora.astimezone(BRASILIA).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(dt.timezone.utc)
    sete_dias = agora - dt.timedelta(days=7)

    hoje = [item(c, n) for c, n in por_curso("acesso", inicio_dia, 200) if n >= MINIMO and c in cursos][:TOPO]
    # «Mais procurados no seu estado» (11/12/2026): por estado (e on-line), os cursos com MINIMO registos ou mais nos
    # últimos 7 dias (até TOPO_ESTADO), e o total de cada estado para os links «Ver os cursos de …»
    estados, por_estado = {}, {}
    for c, n in por_curso("acesso", sete_dias, 10000):
        if c in cursos:
            loc = cursos[c].get("local", "")
            if loc in nomes:
                estados[loc] = estados.get(loc, 0) + n
                if n >= MINIMO and len(por_estado.setdefault(loc, [])) < TOPO_ESTADO:
                    por_estado[loc].append(item(c, n))
    inscricoes = [item(c, n) for c, n in por_curso("inscricao", sete_dias, 200) if n >= MINIMO and c in cursos][:TOPO]

    dados = {"atualizado": agora.astimezone(BRASILIA).strftime("%Y-%m-%dT%H:%M:%S-03:00"), "minimo": MINIMO,
             "hoje": hoje, "por_estado": por_estado,
             "estados": sorted(({"id": k, "estado": nomes[k], "n": v} for k, v in estados.items()), key=lambda x: -x["n"]),
             "inscricoes": inscricoes}
    with open(SAIDA, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
    v = visitas(agora)
    with open(VISITAS, "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False, indent=1)
    print(f"Visitas em 7 dias: {v['sete_dias']['visitas']}; parte no Google Analytics: {v['sete_dias']['parte_no_ga']}.")
    print(f"Acessos: {len(hoje)} cursos hoje, {len(estados)} estados, {len(inscricoes)} cursos com inscrições.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
