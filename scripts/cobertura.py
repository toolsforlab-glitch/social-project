"""Cobertura das maiores cidades: quantos cursos presenciais abertos tem cada uma das 100 cidades mais populosas do país.

Porquê (1/12/2026): o responsável viu que Guarulhos, a segunda maior cidade de SP, não tinha nenhum curso, e ninguém o
tinha avisado. Este script corre depois de cada geração do site (site.yml) e:
1. lê a população dos municípios no Censo 2022 do IBGE (API SIDRA, tabela 4709) e guarda as 300 maiores em
   estado/populacao_municipios.json (só volta a pedir ao IBGE se o ficheiro faltar);
2. conta os cursos presenciais abertos de cada cidade com a mesma regra das páginas por cidade
   (paginas_lugar.cidades_do_curso, sobre docs/dados/cursos.json);
3. grava estado/cobertura.json e abre (ou atualiza) uma pendência com as cidades entre as 100 maiores que têm menos de
   LIMIAR cursos presenciais — a pendência aparece no relatório da tarefa diária do trabalho manual.
Os cursos on-line para todo o Brasil não contam aqui (servem a todos, mas a falha que se quer ver é a presencial).
4. (27/12/2026, plano de cobertura do Brasil) grava a matriz estado × tipo de fonte em estado/matriz_cobertura.json e,
   para ler, em estado/MATRIZ_COBERTURA.md: fichas presenciais abertas por estado, por 100 mil habitantes, por tipo de
   fonte (Senac, SENAI, Senar, governo do estado, prefeituras, institutos federais, outros) e quantas faltam para o
   estado chegar ao ALVO por 100 mil. Guarda uma fotografia por semana para comparar.
"""
import datetime
import json
import os
import re
import sys
import unicodedata
import urllib.request

import paginas_lugar

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
POP = os.path.join(RAIZ, "estado", "populacao_municipios.json")
SAIDA = os.path.join(RAIZ, "estado", "cobertura.json")
SIDRA = "https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022"
UF_SIGLA = {"Acre": "AC", "Alagoas": "AL", "Amapá": "AP", "Amazonas": "AM", "Bahia": "BA", "Ceará": "CE",
            "Distrito Federal": "DF", "Espírito Santo": "ES", "Goiás": "GO", "Maranhão": "MA", "Mato Grosso": "MT",
            "Mato Grosso do Sul": "MS", "Minas Gerais": "MG", "Pará": "PA", "Paraíba": "PB", "Paraná": "PR",
            "Pernambuco": "PE", "Piauí": "PI", "Rio de Janeiro": "RJ", "Rio Grande do Norte": "RN",
            "Rio Grande do Sul": "RS", "Rondônia": "RO", "Roraima": "RR", "Santa Catarina": "SC", "São Paulo": "SP",
            "Sergipe": "SE", "Tocantins": "TO"}
SIGLAS = set(UF_SIGLA.values())
SIDRA_UF = "https://apisidra.ibge.gov.br/values/t/4709/n3/all/v/93/p/2022"
POP_UF = os.path.join(RAIZ, "estado", "populacao_uf.json")
ONDE = os.path.join(RAIZ, "docs", "dados", "onde.json")
CAPITAIS = {"AC": "Rio Branco", "AL": "Maceió", "AP": "Macapá", "AM": "Manaus", "BA": "Salvador", "CE": "Fortaleza",
            "DF": "Brasília", "ES": "Vitória", "GO": "Goiânia", "MA": "São Luís", "MT": "Cuiabá", "MS": "Campo Grande",
            "MG": "Belo Horizonte", "PA": "Belém", "PB": "João Pessoa", "PR": "Curitiba", "PE": "Recife", "PI": "Teresina",
            "RJ": "Rio de Janeiro", "RN": "Natal", "RS": "Porto Alegre", "RO": "Porto Velho", "RR": "Boa Vista",
            "SC": "Florianópolis", "SP": "São Paulo", "SE": "Aracaju", "TO": "Palmas"}
TOP = 100
LIMIAR = 3
LINK = "https://estudardegraca.com.br/#cobertura"


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).replace("-", " ").replace("'", " ").split())


def populacao():
    if os.path.exists(POP):
        return json.load(open(POP, encoding="utf-8"))
    req = urllib.request.Request(SIDRA, headers={"User-Agent": "Mozilla/5.0 (estudardegraca.com.br)"})
    dados = json.load(urllib.request.urlopen(req, timeout=60))
    out = []
    for r in dados[1:]:
        # o nome do município vem como «Guarulhos - SP» (normalmente em D1N; procura-se nas outras colunas por segurança)
        nome = next((v for k, v in r.items() if k.endswith("N") and re.search(r" - [A-Z]{2}$", str(v))), "")
        if " - " not in nome or not str(r.get("V", "")).isdigit():
            continue
        cidade, uf = nome.rsplit(" - ", 1)
        if uf in SIGLAS:
            out.append({"cidade": cidade.strip(), "uf": uf, "populacao": int(r["V"])})
    out.sort(key=lambda x: -x["populacao"])
    # todas as cidades com 100 mil habitantes ou mais (319 no Censo 2022): além da matriz de cobertura, que usa as
    # TOP maiores, a lista serve ao piloto das páginas «perto de» (paginas_lugar.py, regra M38; 28/12/2026)
    out = [x for x in out if x["populacao"] >= 100000]
    with open(POP, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


def populacao_uf():
    """População de cada estado no Censo 2022 (IBGE, SIDRA 4709), guardada em estado/populacao_uf.json (12/12/2026)."""
    if os.path.exists(POP_UF):
        return json.load(open(POP_UF, encoding="utf-8"))
    req = urllib.request.Request(SIDRA_UF, headers={"User-Agent": "Mozilla/5.0 (estudardegraca.com.br)"})
    dados = json.load(urllib.request.urlopen(req, timeout=60))
    out = {}
    for r in dados[1:]:
        nome = next((v for k, v in r.items() if k.endswith("N") and v in UF_SIGLA), "")
        if nome and str(r.get("V", "")).isdigit():
            out[UF_SIGLA[nome]] = int(r["V"])
    if len(out) != 27:
        raise ValueError(f"o IBGE devolveu {len(out)} estados")
    with open(POP_UF, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    return out


def gravar_onde(pop, conta, hoje, cursos_df=0):
    """docs/dados/onde.json para «Onde há mais e menos cursos gratuitos» na página Números (12/12/2026)."""
    try:
        estados = populacao_uf()
    except Exception as e:  # noqa: BLE001
        print(f"Onde: não consegui ler a população dos estados ({type(e).__name__}); onde.json não mudou.")
        return
    popm = {(m["uf"], norm(m["cidade"])): m["populacao"] for m in pop}
    # Brasília: o Distrito Federal inteiro é o município (Gama, Taguatinga… são regiões administrativas); conta-se cada
    # curso do DF uma vez (cursos_df), não a soma por região
    capitais = [{"cidade": c, "uf": uf, "populacao": popm.get((uf, norm(c)), 0),
                 "cursos": cursos_df if uf == "DF" else conta.get((uf, norm(c)), 0)}
                for uf, c in sorted(CAPITAIS.items())]
    with open(ONDE, "w", encoding="utf-8") as f:
        json.dump({"atualizado": hoje, "fonte": "IBGE, Censo Demográfico 2022", "estados": estados, "capitais": capitais},
                  f, ensure_ascii=False, separators=(",", ":"))
    print(f"Onde: {len(estados)} estados e {sum(1 for c in capitais if c['populacao'])} capitais com população.")


MATRIZ = os.path.join(RAIZ, "estado", "matriz_cobertura.json")
MATRIZ_MD = os.path.join(RAIZ, "estado", "MATRIZ_COBERTURA.md")
ALVO = 2.2  # meta de trabalho: fichas presenciais abertas por 100 mil habitantes (PR e SC estão perto disso; PA, DF e RR acima)
TIPOS = ["Senac", "SENAI", "Senar", "Governo do estado", "Prefeituras", "Institutos federais", "Outros"]


def tipo_fonte(entidade):
    e = norm(entidade)
    for chave, tipo in (("senac", "Senac"), ("senai", "SENAI"), ("senar", "Senar"), ("instituto federal", "Institutos federais"),
                        ("prefeitura", "Prefeituras"), ("governo", "Governo do estado"), ("secretaria", "Governo do estado")):
        if chave in e:
            return tipo
    return "Outros"


def medidas(conta, pop_mun, pop_uf):
    """As quatro medidas de cobertura (27/12/2026): estados, municípios e população com cursos presenciais abertos.
    A população só é conhecida para os 300 maiores municípios: dos outros municípios com curso sabe-se quantos são,
    não quantas pessoas têm; por isso a população é um mínimo («pelo menos»)."""
    brasil = sum(pop_uf.values())
    com1 = {k for k, n in conta.items() if n >= 1}
    com3 = {k for k, n in conta.items() if n >= 3}
    g1 = [m for m in pop_mun if (m["uf"], norm(m["cidade"])) in com1]
    g3 = [m for m in pop_mun if (m["uf"], norm(m["cidade"])) in com3]
    return {"estados_com_curso": len({uf for uf, _ in com1}), "municipios_com_curso": len(com1),
            "municipios_com_3_ou_mais": len(com3), "municipios_do_brasil": 5570,
            "maiores_municipios_vistos": len(pop_mun), "maiores_com_curso": len(g1),
            "populacao_minima_com_curso_pct": round(sum(m["populacao"] for m in g1) / brasil * 100, 1),
            "populacao_minima_com_3_ou_mais_pct": round(sum(m["populacao"] for m in g3) / brasil * 100, 1),
            "municipios_menores_com_curso": len(com1) - len(g1)}


def gravar_matriz(cursos, hoje, med=None):
    """Matriz estado × tipo de fonte (fichas presenciais abertas), com uma fotografia por semana para comparar."""
    try:
        pop = populacao_uf()
    except Exception as e:  # noqa: BLE001
        print(f"Matriz: não consegui ler a população dos estados ({type(e).__name__}).")
        return
    m = {uf: dict.fromkeys(TIPOS, 0) for uf in pop}
    for c in cursos:
        if paginas_lugar.janela.so_por_abrir(c, paginas_lugar.janela.hoje()) or paginas_lugar.online_nacional(c) \
                or not str(c.get("local", "")).startswith("BR-"):
            continue
        uf = c["local"][3:5]
        if uf in m:
            m[uf][tipo_fonte(c.get("entidade", ""))] += 1
    linhas = []
    for uf, p in pop.items():
        total = sum(m[uf].values())
        linhas.append({"uf": uf, "populacao": p, "fichas": total, "por_100_mil": round(total / p * 1e5, 1),
                       "faltam": max(0, round(ALVO * p / 1e5 - total)), "tipos": m[uf]})
    linhas.sort(key=lambda x: -x["faltam"])
    antes = {}
    try:
        antes = json.load(open(MATRIZ, encoding="utf-8"))
    except (OSError, ValueError):
        pass
    fotos = [f for f in antes.get("fotografias", []) if f.get("dia") != hoje]
    semana = datetime.date.fromisoformat(hoje).isocalendar()[:2]
    if not any(datetime.date.fromisoformat(f["dia"]).isocalendar()[:2] == semana for f in fotos):
        fotos.append({"dia": hoje, "fichas": {x["uf"]: x["fichas"] for x in linhas}, "medidas": med or {}})
    fotos = fotos[-26:]
    with open(MATRIZ, "w", encoding="utf-8") as f:
        json.dump({"atualizado": hoje, "alvo_por_100_mil": ALVO, "medidas": med or {}, "estados": linhas, "fotografias": fotos}, f,
                  ensure_ascii=False, indent=1)
    ref = next((f for f in reversed(fotos) if f["dia"] < hoje), None)
    br = lambda n: f"{n:,}".replace(",", ".")  # noqa: E731
    md = ["# Matriz de cobertura do Brasil", "",
          f"Refeita sozinha a cada geração do site (`cobertura.py`). Atualizada em {hoje[8:]}/{hoje[5:7]}/{hoje[:4]}.", "",
          "Fichas presenciais abertas por estado e por tipo de fonte. «Faltam» é quanto falta para o estado chegar a "
          f"{str(ALVO).replace('.', ',')} fichas por 100 mil habitantes: serve para ordenar o trabalho, não para prometer números."
          + (f" «Mudou» compara com {ref['dia'][8:]}/{ref['dia'][5:7]}." if ref else ""), "",
          "| Estado | Habitantes (milhões) | Fichas | Por 100 mil | " + " | ".join(TIPOS) + " | Faltam |" + (" Mudou |" if ref else ""),
          "|---|---|---|---|" + "---|" * len(TIPOS) + "---|" + ("---|" if ref else "")]
    if med:
        v = lambda n: str(n).replace(".", ",")  # noqa: E731
        antes_med = (ref or {}).get("medidas") or {}
        def mudou(chave, sufixo=""):
            if chave not in antes_med:
                return ""
            d = round(med[chave] - antes_med[chave], 1)
            return f" ({'+' if d > 0 else ''}{v(d)}{sufixo} desde {ref['dia'][8:]}/{ref['dia'][5:7]})"
        md[6:6] = ["## Quanto do país está coberto", "",
                   "Só cursos presenciais com inscrições abertas (os on-line valem para todo o Brasil e não entram aqui).", "",
                   "| Medida | Hoje |", "|---|---|",
                   f"| Estados com pelo menos um curso | {med['estados_com_curso']} de 27 |",
                   f"| Municípios com pelo menos um curso | {br(med['municipios_com_curso'])} de 5.570 "
                   f"({v(round(med['municipios_com_curso'] / 55.7, 1))}%){mudou('municipios_com_curso')} |",
                   f"| Municípios com três cursos ou mais | {br(med['municipios_com_3_ou_mais'])}{mudou('municipios_com_3_ou_mais')} |",
                   f"| População em município com pelo menos um curso | pelo menos {v(med['populacao_minima_com_curso_pct'])}%"
                   f"{mudou('populacao_minima_com_curso_pct', ' pontos')} |",
                   f"| População em município com três cursos ou mais | pelo menos {v(med['populacao_minima_com_3_ou_mais_pct'])}%"
                   f"{mudou('populacao_minima_com_3_ou_mais_pct', ' pontos')} |", "",
                   f"A população é um mínimo: conta só os {med['maiores_municipios_vistos']} maiores municípios, dos quais "
                   f"{med['maiores_com_curso']} têm curso. Há mais {br(med['municipios_menores_com_curso'])} municípios menores com "
                   "curso, cuja população não está guardada (a 27/12/2026 estimou-se que somam mais 10% a 12% do país).", "",
                   "## Por estado e por tipo de fonte", ""]
    for x in linhas:
        dif = ""
        if ref:
            d = x["fichas"] - ref["fichas"].get(x["uf"], 0)
            dif = f" {'+' if d > 0 else ''}{d} |"
        md.append(f"| {x['uf']} | {str(round(x['populacao'] / 1e6, 1)).replace('.', ',')} | {br(x['fichas'])} | "
                  f"{str(x['por_100_mil']).replace('.', ',')} | " + " | ".join(str(x["tipos"][t]) for t in TIPOS)
                  + f" | {x['faltam']} |" + dif)
    md += ["", f"Total: {br(sum(x['fichas'] for x in linhas))} fichas presenciais; faltam cerca de "
               f"{br(sum(x['faltam'] for x in linhas))} para todos os estados chegarem ao alvo.",
           "", "O diagnóstico de cada célula vazia e a ordem de trabalho estão em `PLANO_COBERTURA.md`.", ""]
    with open(MATRIZ_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"Matriz: {sum(x['fichas'] for x in linhas)} fichas presenciais; faltam cerca de {sum(x['faltam'] for x in linhas)} para o alvo.")


def main():
    try:
        pop = populacao()
    except Exception as e:  # noqa: BLE001
        print(f"Cobertura: não consegui ler a população do IBGE ({type(e).__name__}); nada feito.")
        return 0
    cursos = json.load(open(os.path.join(RAIZ, "docs", "dados", "cursos.json"), encoding="utf-8"))["cursos"]
    hoje = datetime.date.today().isoformat()
    conta, cursos_df = {}, 0
    for c in cursos:
        if paginas_lugar.janela.so_por_abrir(c, paginas_lugar.janela.hoje()) or paginas_lugar.online_nacional(c) or not str(c.get("local", "")).startswith("BR-"):
            continue
        uf = c["local"][3:5]
        cidades = paginas_lugar.cidades_do_curso(c, hoje)
        for cid in cidades:
            conta[(uf, norm(cid))] = conta.get((uf, norm(cid)), 0) + 1
        if uf == "DF" and cidades:  # Brasília = o DF inteiro: cada curso conta uma vez, mesmo com turmas em várias regiões
            cursos_df += 1
    gravar_onde(pop, conta, hoje, cursos_df)
    try:
        gravar_matriz(cursos, hoje, medidas(conta, pop, populacao_uf()))
    except Exception as e:  # noqa: BLE001
        print(f"Matriz: falhou ({type(e).__name__}: {e}); o resto segue.")
    tabela = []
    for i, m in enumerate(pop[:TOP], 1):
        n = conta.get((m["uf"], norm(m["cidade"])), 0)
        tabela.append({"posicao": i, "cidade": m["cidade"], "uf": m["uf"], "populacao": m["populacao"], "cursos_presenciais": n})
    fracas = [t for t in tabela if t["cursos_presenciais"] < LIMIAR]
    with open(SAIDA, "w", encoding="utf-8") as f:
        json.dump({"atualizado": hoje, "limiar": LIMIAR, "cidades": tabela}, f, ensure_ascii=False, indent=1)
    lista = "; ".join(f"{t['cidade']} ({t['uf']}): {t['cursos_presenciais']}" for t in fracas)
    print(f"Cobertura: das {TOP} maiores cidades, {len(fracas)} têm menos de {LIMIAR} cursos presenciais abertos"
          + (f": {lista}." if fracas else "."))
    if fracas and os.environ.get("GOOGLE_CREDENTIALS"):
        try:
            from base import PENDENCIAS, Base, registar_pendencia, sim
            base = Base()
            problema = f"Cobertura: {len(fracas)} das {TOP} maiores cidades com menos de {LIMIAR} cursos presenciais abertos."
            verificar = "Procurar fontes para estas cidades (Senac, SENAI, prefeitura, programas do estado): " + lista
            abertas = [r for r in base.tabela(PENDENCIAS) if not sim(r.get("Feito")) and (r.get("Link 1") or "") == LINK]
            if abertas:  # uma só pendência, com a lista do dia
                base.atualizar(PENDENCIAS, [(abertas[0]["_linha"], {"Problema": problema, "O que verificar": verificar[:500],
                                                                    "Visto pela última vez": hoje})])
            else:
                registar_pendencia(base, problema, verificar, LINK, origem="cobertura.py")
            base.guardar()
        except Exception as e:  # noqa: BLE001
            print(f"Cobertura: não consegui registar a pendência ({type(e).__name__}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
