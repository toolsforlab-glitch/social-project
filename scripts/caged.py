"""Ocupações com mais contratações perto de cada cidade, a partir do Novo Caged (30/11/2026, decisão do responsável).

Fonte: microdados não identificados do Novo Caged, Ministério do Trabalho e Emprego, FTP público
ftp.mtps.gov.br/pdet/microdados/NOVO CAGED/<ano>/<AAAAMM>/CAGEDMOV<AAAAMM>.7z (texto separado por «;», UTF-8).
Cada linha é uma movimentação com município (código IBGE de 6 dígitos), ocupação (CBO 2002) e saldo (1 = admissão,
-1 = desligamento). Conta só as admissões dos últimos 12 meses publicados.

Para cada município soma as admissões do próprio município e das cidades a até 50 km em linha reta (coordenadas do
IBGE em conteudo/municipios_ibge.json) e guarda as 8 ocupações com mais admissões. Os nomes das ocupações são os títulos
oficiais da CBO 2002 (conteudo/cbo2002_ocupacoes.json). É só informação: o site diz que não quer dizer que haja vagas abertas.

Corre todos os dias no fluxo caged.yml, mas só trabalha quando o Ministério publica um mês novo (o resto dos dias sai
logo depois de ver a lista de meses). Resultado em estado/caged.json, lido por construir_site.py.
Uso: python3 caged.py [--forcar]
"""
import datetime
import ftplib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

from comum import caminho

FTP_HOST = "ftp.mtps.gov.br"
FTP_BASE = "pdet/microdados/NOVO CAGED"
MESES = 12
RAIO_KM = 50
TOP = 8
ESTADO = caminho("estado", "caged.json")


def ftp():
    f = ftplib.FTP(FTP_HOST, timeout=180)
    f.login()
    f.encoding = "latin-1"
    f.cwd(FTP_BASE)
    return f


def meses_publicados(f):
    meses = []
    for ano in sorted(x for x in f.nlst() if re.fullmatch(r"\d{4}", x)):
        for m in f.nlst(ano):
            m = m.split("/")[-1]
            if re.fullmatch(r"\d{6}", m):
                meses.append(m)
    return sorted(meses)


def nomes_cbo():
    """Código CBO -> título oficial da ocupação (CBO 2002, Ministério do Trabalho e Emprego), em
    conteudo/cbo2002_ocupacoes.json. O ficheiro «Estrutura CBO (CSV)» só se baixa com verificação humana no site da
    CBO, por isso está guardado no projeto (baixado pelo responsável a 30/11/2026). Códigos que não estão na tabela
    oficial (por exemplo 999999, «não identificado») ficam de fora das listas."""
    with open(caminho("conteudo", "cbo2002_ocupacoes.json"), encoding="utf-8") as fh:
        return json.load(fh)["ocupacoes"]


def ler_layout(f):
    """Do layout oficial (xlsx no FTP): os códigos do grau de instrução que vão até ao ensino médio completo, lidos
    pelas descrições oficiais (não por suposição), e a descrição da coluna «salário», que fica no registo."""
    import openpyxl
    nome = next(x for x in f.nlst() if x.lower().startswith("layout") and "movimenta" in x.lower() and x.lower().endswith(".xlsx"))
    buf = io.BytesIO()
    f.retrbinary("RETR " + nome, buf.write)
    wb = openpyxl.load_workbook(buf, read_only=True, data_only=True)
    ate_medio, conhecidos = set(), set()
    folha = next((wb[s] for s in wb.sheetnames if "instru" in s.lower()), None)
    for linha in (folha.iter_rows(values_only=True) if folha else ()):
        if not linha or linha[0] is None or len(linha) < 2 or not linha[1]:
            continue
        cod, desc = re.sub(r"\D", "", str(linha[0])), str(linha[1]).lower()
        if not cod or "identificad" in desc or "ignorad" in desc:
            continue
        conhecidos.add(cod)
        if "superior" not in desc and not re.search(r"mestrado|doutorado|p[óo]s", desc):
            ate_medio.add(cod)
        print(f"  instrução {cod}: {linha[1]}{' (até ao médio)' if cod in ate_medio else ''}")
    for s in wb.sheetnames:  # descrição das colunas usadas, para conferir no registo
        for linha in wb[s].iter_rows(values_only=True):
            txt = " | ".join(str(x) for x in linha if x is not None)
            if re.search(r"(?i)^(sal[áa]rio|horascontratuais)\b", txt):
                print(f"  layout [{s}]: {txt[:200]}")
    if not ate_medio:
        print("  AVISO: folha do grau de instrução não lida; a escolaridade fica de fora")
    return ate_medio, conhecidos


def numero(t):
    try:
        return float(t.replace(".", "").replace(",", ".")) if "," in t else float(t)
    except ValueError:
        return None


def contar_mes(f, mes, dados, ate_medio, conhecidos):
    """dados[(município, ocupação)] = [admissões, saldo, soma dos salários, n salários, até ao médio, instrução conhecida].
    Salário: só admissões de 30 horas semanais ou mais e valores entre 500 e 50.000 reais (tira erros de digitação)."""
    nome = f"CAGEDMOV{mes}.7z"
    with tempfile.TemporaryDirectory() as d:
        arq = os.path.join(d, nome)
        with open(arq, "wb") as out:
            f.retrbinary(f"RETR {mes[:4]}/{mes}/{nome}", out.write)
        p = subprocess.Popen(["7z", "e", "-so", arq], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        texto = io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace")
        cab = texto.readline().strip().lower().split(";")
        col = lambda pre: next(i for i, c in enumerate(cab) if c.startswith(pre))
        i_mun, i_saldo, i_cbo = col("munic"), col("saldomovimenta"), col("cbo2002")
        i_inst, i_horas, i_sal = col("graudeinstru"), col("horascontratuais"), cab.index("salário")
        n = a = 0
        for linha in texto:
            n += 1
            c = linha.split(";")
            saldo = c[i_saldo]
            k = (c[i_mun], c[i_cbo])
            v = dados.get(k)
            if v is None:
                v = dados[k] = [0, 0, 0.0, 0, 0, 0]
            if saldo == "1":
                a += 1
                v[0] += 1
                v[1] += 1
                inst = c[i_inst]
                if inst in conhecidos:
                    v[5] += 1
                    if inst in ate_medio:
                        v[4] += 1
                horas, sal = numero(c[i_horas]), numero(c[i_sal])
                if horas and horas >= 30 and sal and 500 <= sal <= 50000:
                    v[2] += sal
                    v[3] += 1
            elif saldo == "-1":
                v[1] -= 1
        p.wait()
    print(f"{mes}: {n} movimentações, {a} admissões")
    if n == 0:
        raise RuntimeError(f"{mes}: ficheiro vazio ou ilegível")


def vizinhos(muns):
    """Para cada município, os municípios a até RAIO_KM (inclui o próprio), por grelha de 0,5 grau."""
    grelha = defaultdict(list)
    for cod, (_, _, la, lo) in muns.items():
        grelha[(int(la // 0.5), int(lo // 0.5))].append(cod)
    out = {}
    for cod, (_, _, la, lo) in muns.items():
        gi, gj = int(la // 0.5), int(lo // 0.5)
        perto = []
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for outro in grelha.get((gi + di, gj + dj), ()):
                    _, _, la2, lo2 = muns[outro]
                    r = math.pi / 180
                    h = (math.sin((la2 - la) * r / 2) ** 2 +
                         math.cos(la * r) * math.cos(la2 * r) * math.sin((lo2 - lo) * r / 2) ** 2)
                    if 6371 * 2 * math.asin(math.sqrt(h)) <= RAIO_KM:
                        perto.append(outro)
        out[cod] = perto
    return out


def main():
    forcar = "--forcar" in sys.argv
    estado = {}
    if os.path.exists(ESTADO):
        with open(ESTADO, encoding="utf-8") as fh:
            estado = json.load(fh)
    f = ftp()
    meses = meses_publicados(f)
    if not meses:
        print("Nenhum mês encontrado no FTP do Novo Caged.")
        return
    ultimo = meses[-1]
    if estado.get("ultimo") == ultimo and not forcar:
        print(f"Novo Caged: nada novo (último mês publicado {ultimo}, já processado).")
        return
    escolhidos = meses[-MESES:]
    print(f"Novo Caged: processar {escolhidos[0]} a {escolhidos[-1]}")
    cbo = nomes_cbo()
    ate_medio, conhecidos = ler_layout(f)
    dados = {}
    for mes in escolhidos:
        try:
            contar_mes(f, mes, dados, ate_medio, conhecidos)
        except (ftplib.all_errors) as e:  # ligação caída: abrir outra e tentar uma vez
            print(f"{mes}: falha de FTP ({e}); nova tentativa")
            f = ftp()
            contar_mes(f, mes, dados, ate_medio, conhecidos)
    f.quit()

    por_mun = defaultdict(dict)
    for (mun, ocup), v in dados.items():
        por_mun[mun][ocup] = v
    with open(caminho("conteudo", "municipios_ibge.json"), encoding="utf-8") as fh:
        muns = json.load(fh)["municipios"]
    viz = vizinhos(muns)
    regioes = {}
    for cod in muns:
        soma = defaultdict(lambda: [0, 0, 0.0, 0, 0, 0])
        for outro in viz[cod]:
            for ocup, v in por_mun.get(outro, {}).items():
                if ocup in cbo:
                    t = soma[ocup]
                    for i in range(6):
                        t[i] += v[i]
        ordem = sorted((o for o in soma if soma[o][0] > 0), key=lambda o: -soma[o][0])
        if not ordem:
            continue
        lista = []
        for o in ordem[:TOP]:
            adm, saldo, ssum, sn, baixa, conh = soma[o]
            lista.append([o, adm, saldo,
                          round(ssum / sn / 10) * 10 if sn >= 10 else None,   # salário médio, em dezenas de reais
                          round(100 * baixa / conh) if conh >= 10 else None])  # % dos contratados até ao ensino médio
        regioes[cod] = {"t": sum(soma[o][0] for o in ordem), "c": len(viz[cod]), "o": lista}
    usados = {x[0] for r in regioes.values() for x in r["o"]}
    sem_nome = sum(v[0] for (m, o), v in dados.items() if o not in cbo)
    print(f"Municípios com dados: {len(regioes)}; ocupações nas listas: {len(usados)}; admissões sem nome de CBO: {sem_nome}")
    if len(regioes) < 4000:
        raise SystemExit(f"Só {len(regioes)} municípios com dados: algo correu mal, estado não gravado.")
    with open(ESTADO, "w", encoding="utf-8") as fh:
        json.dump({"ultimo": ultimo, "meses": [escolhidos[0], escolhidos[-1]],
                   "processado_em": datetime.date.today().isoformat(), "raio_km": RAIO_KM,
                   "cbo": {o: cbo[o] for o in sorted(usados)},
                   "campos": ["ocupação (CBO)", "admissões", "saldo (admissões menos desligamentos)",
                              "salário médio de admissão (30 h/semana ou mais)", "% dos contratados até ao ensino médio completo"],
                   "municipios": regioes},
                  fh, ensure_ascii=False, separators=(",", ":"))
    print(f"Gravado {ESTADO} ({os.path.getsize(ESTADO) // 1024} KB)")


if __name__ == "__main__":
    main()
