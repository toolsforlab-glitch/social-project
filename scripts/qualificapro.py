"""QualificaPro (Ministério do Trabalho): instituições com cursos presenciais que ainda não são fontes do site (22/12/2026).

Só para descobrir (regras F4 e T3): a API pública do portal QualificaPro lista cursos por UF, mas sem datas, sem situação
das inscrições e com muita graduação; os links levam muitas vezes a catálogos gerais. Por isso nada vai para o site a
partir daqui. Uma vez por semana, este passo:
- lê os cursos presenciais de cada UF (GET …/portal-qualificacao/cursos?siglaUf=XX&somenteCursosRemotos=false&
  pageNumber=N&pageSize=100);
- tira graduação, tecnólogos, licenciaturas, especializações e pós;
- junta por instituição e UF e compara o domínio do link com os domínios que o site já usa (Link e «Página do curso» da
  aba Cursos) e com os «Sites de confiança»;
- grava a lista em estado/qualificapro.json e, se houver instituições que não estavam na leitura anterior, abre uma
  pendência com o resumo, para a tarefa diária procurar as páginas oficiais com prazo.
ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
22/12/2026: a primeira corrida no GitHub esgotou os 25 minutos sem escrever nada. Agora cada UF escreve uma linha, há um
limite de tempo (ORCAMENTO_S) e de páginas por UF, e a leitura continua na semana seguinte a partir da UF onde parou
(«proxima_uf» no estado); as UFs não lidas desta vez mantêm o que se leu antes.
"""
import json
import os
import re
import sys
import time
import urllib.parse

from base import Base, carregar_config, registar_pendencia
from comum import baixar, gravar_json, ler_json
from turmas import hoje_ceara

API = "https://mte.api.dataprev.gov.br/apis2/sgqp/api/v1/portal-qualificacao/cursos"
PORTAL = "https://servicos.mte.gov.br/qualificacao/"
ESTADO = "estado/qualificapro.json"
ORCAMENTO_S = 12 * 60      # tempo máximo de leitura da API numa corrida
PAGINAS_MAX = 20           # 20 páginas de 100 cursos por UF
UFS = ("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO").split()
SUPERIOR = re.compile(r"tecnologia em|tecn[óo]logo|bacharel|licenciatura|gradua[çc][ãa]o|especializa|p[óo]s[- ]gradua|mestrado|"
                      r"doutorado|mba\b|/superiores?/|/graduacao/|/pos-graduacao/", re.I)


def dominio(url):
    """Domínio da instituição: «seduc.se.gov.br», «mte.gov.br», «ifs.edu.br», «senac.br»."""
    partes = (urllib.parse.urlparse(url or "").hostname or "").lower().removeprefix("www.").split(".")
    if len(partes) < 2:
        return ""
    if partes[-1] == "br" and len(partes) >= 3 and partes[-2] in ("gov", "edu", "org", "com", "net", "leg", "jus", "mil"):
        n = 4 if partes[-2] == "gov" and len(partes) >= 4 and len(partes[-3]) == 2 else 3
        return ".".join(partes[-n:])
    return ".".join(partes[-2:])


def cursos_da_uf(uf, limite):
    cursos, pagina = [], 1
    while pagina <= PAGINAS_MAX and time.time() < limite:
        q = urllib.parse.urlencode({"siglaUf": uf, "somenteCursosRemotos": "false", "pageNumber": pagina, "pageSize": 100})
        dados = json.loads(baixar(f"{API}?{q}", timeout=40).decode("utf-8", "replace"))
        cursos += dados.get("content") or []
        if dados.get("last") or not dados.get("content"):
            break
        pagina += 1
        time.sleep(0.5)
    return cursos


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    conhecidos = set()
    for r in base.tabela("Cursos"):
        for c in ("Link", "Página do curso"):
            if r.get(c):
                conhecidos.add(dominio(r[c]))
    try:
        for r in base.tabela("Sites de confiança"):
            for v in r.values():
                if isinstance(v, str) and re.match(r"https?://|[a-z0-9-]+\.[a-z.]+$", v.strip()):
                    conhecidos.add(dominio(v.strip() if "://" in v else "https://" + v.strip()))
    except Exception:  # noqa: BLE001
        pass
    conhecidos.discard("")
    estado_ant = ler_json(ESTADO, {})
    anterior = estado_ant.get("instituicoes", {})
    inicio = estado_ant.get("proxima_uf") if estado_ant.get("proxima_uf") in UFS else UFS[0]
    ordem = UFS[UFS.index(inicio):] + UFS[:UFS.index(inicio)]
    limite = time.time() + ORCAMENTO_S
    por_inst, lidas, falhas, lidas_ufs, seguidas = {}, 0, [], set(), 0
    proxima = inicio
    for uf in ordem:
        if time.time() >= limite:
            proxima = uf
            print(f"  · tempo esgotado ({ORCAMENTO_S // 60} min): a leitura continua na próxima semana a partir de {uf}.")
            break
        t0 = time.time()
        try:
            cursos = cursos_da_uf(uf, limite)
        except Exception as e:  # noqa: BLE001
            falhas.append(f"{uf} ({type(e).__name__})")
            print(f"  ! {uf}: a API não respondeu ({type(e).__name__}).", flush=True)
            seguidas += 1
            if seguidas >= 3:
                proxima = uf
                print("  ! três UFs seguidas sem resposta: paro aqui.")
                break
            continue
        seguidas = 0
        lidas += 1
        lidas_ufs.add(uf)
        print(f"  · {uf}: {len(cursos)} cursos ({time.time() - t0:.0f} s)", flush=True)
        for c in cursos:
            titulo = (c.get("tituloCurso") or "").strip()
            if c.get("cursoRemoto") or (c.get("modalidade") or "").lower() != "presencial":
                continue
            if SUPERIOR.search(titulo) or SUPERIOR.search(c.get("url") or ""):
                continue
            inst = (c.get("instituicao") or {})
            nome = (inst.get("nomeInstituicao") or "").strip()
            dom = dominio(c.get("url"))
            if not nome or not dom or dom in conhecidos:
                continue
            k = f"{uf}|{nome}"
            item = por_inst.setdefault(k, {"uf": uf, "instituicao": nome, "sigla": inst.get("sigla") or "", "dominio": dom,
                                            "cursos": 0, "exemplos": [], "link": c.get("url") or ""})
            item["cursos"] += 1
            if len(item["exemplos"]) < 5 and titulo not in item["exemplos"]:
                item["exemplos"].append(titulo)
    else:
        proxima = UFS[0]
    # UFs que não foram lidas desta vez: fica o que se leu antes (não são «novas» nem desaparecem)
    for k, v in anterior.items():
        if v.get("uf") not in lidas_ufs and k not in por_inst:
            por_inst[k] = v
    if not lidas:
        print(f"QualificaPro: a API não respondeu em nenhuma UF ({', '.join(falhas[:3])}…). Nada alterado.")
        return 0
    novas = {k: v for k, v in por_inst.items() if k not in anterior}
    print(f"QualificaPro: {lidas} de {len(UFS)} UFs lidas{' (falharam: ' + ', '.join(falhas) + ')' if falhas else ''}; "
          f"{len(por_inst)} instituições com cursos presenciais (sem graduação) cujo site ainda não é fonte; {len(novas)} novas.")
    for v in sorted(novas.values(), key=lambda x: -x["cursos"])[:15]:
        print(f"   + {v['uf']} | {v['instituicao'][:60]} | {v['dominio']} | {v['cursos']} cursos | {', '.join(v['exemplos'][:3])[:90]}")
    if ensaio:
        print("ENSAIO: nada gravado.")
        return 0
    gravar_json(ESTADO, {"lido_em": hoje, "ufs_lidas": lidas, "falhas": falhas, "proxima_uf": proxima,
                        "instituicoes": por_inst})
    if novas:
        ufs = sorted({v["uf"] for v in novas.values()})
        maiores = ", ".join(f"{v['instituicao'][:40]} ({v['uf']}, {v['cursos']})"
                            for v in sorted(novas.values(), key=lambda x: -x["cursos"])[:6])
        registar_pendencia(
            base, f"QualificaPro ({hoje}): {len(novas)} instituições novas com cursos presenciais que ainda não são fontes do site, "
                  f"em {len(ufs)} UFs. Maiores: {maiores}.",
            "Só para descobrir (F4): para cada instituição, achar a página oficial com cursos gratuitos e prazo; só então criar "
            "os cursos. Lista completa em estado/qualificapro.json no repositório.",
            f"https://github.com/toolsforlab-glitch/social-project/blob/main/{ESTADO}#{hoje}", PORTAL, origem="qualificapro.py")
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
