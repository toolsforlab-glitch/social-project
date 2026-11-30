"""Ocupações com mais contratações perto de cada cidade, a partir do Novo Caged (30/11/2026, decisão do responsável).

Fonte: microdados não identificados do Novo Caged, Ministério do Trabalho e Emprego, FTP público
ftp.mtps.gov.br/pdet/microdados/NOVO CAGED/<ano>/<AAAAMM>/CAGEDMOV<AAAAMM>.7z (texto separado por «;», UTF-8).
Cada linha é uma movimentação com município (código IBGE de 6 dígitos), ocupação (CBO 2002) e saldo (1 = admissão,
-1 = desligamento). Conta só as admissões dos últimos 12 meses publicados.

Para cada município soma as admissões do próprio município e das cidades a até 50 km em linha reta (coordenadas do
IBGE em conteudo/municipios_ibge.json) e guarda as 8 ocupações com mais admissões. Os nomes das ocupações vêm do
ficheiro de layout oficial que está no mesmo FTP. É só informação: o site diz que não quer dizer que haja vagas abertas.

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


def nomes_cbo(f):
    """Código CBO -> nome da ocupação, a partir do layout oficial (xlsx) na pasta do Novo Caged."""
    import openpyxl
    nome = next(x for x in f.nlst() if x.lower().startswith("layout") and "movimenta" in x.lower() and x.lower().endswith(".xlsx"))
    buf = io.BytesIO()
    f.retrbinary("RETR " + nome, buf.write)
    wb = openpyxl.load_workbook(buf, read_only=True, data_only=True)
    folha = next((wb[s] for s in wb.sheetnames if "cbo" in s.lower()), None)
    if folha is None:
        raise RuntimeError("folha da CBO não encontrada no layout: %s" % wb.sheetnames)
    out = {}
    for linha in folha.iter_rows(values_only=True):
        if not linha or linha[0] is None or len(linha) < 2 or not linha[1]:
            continue
        cod = re.sub(r"\D", "", str(linha[0]))
        if len(cod) == 6:
            out[cod] = str(linha[1]).strip()
    print(f"CBO: {len(out)} ocupações na folha «{folha.title}»")
    return out


def contar_mes(f, mes, admissoes):
    nome = f"CAGEDMOV{mes}.7z"
    with tempfile.TemporaryDirectory() as d:
        arq = os.path.join(d, nome)
        with open(arq, "wb") as out:
            f.retrbinary(f"RETR {mes[:4]}/{mes}/{nome}", out.write)
        p = subprocess.Popen(["7z", "e", "-so", arq], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        texto = io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace")
        cab = texto.readline().strip().lower().split(";")
        i_mun = next(i for i, c in enumerate(cab) if c.startswith("munic"))
        i_saldo = next(i for i, c in enumerate(cab) if c.startswith("saldomovimenta"))
        i_cbo = next(i for i, c in enumerate(cab) if c.startswith("cbo2002"))
        corte = max(i_mun, i_saldo, i_cbo) + 1
        n = a = 0
        for linha in texto:
            n += 1
            c = linha.split(";", corte)
            if c[i_saldo] == "1":
                admissoes[(c[i_mun], c[i_cbo])] += 1
                a += 1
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
    cbo = nomes_cbo(f)
    admissoes = Counter()
    for mes in escolhidos:
        try:
            contar_mes(f, mes, admissoes)
        except (ftplib.all_errors) as e:  # ligação caída: abrir outra e tentar uma vez
            print(f"{mes}: falha de FTP ({e}); nova tentativa")
            f = ftp()
            contar_mes(f, mes, admissoes)
    f.quit()

    por_mun = defaultdict(Counter)
    for (mun, ocup), n in admissoes.items():
        por_mun[mun][ocup] += n
    with open(caminho("conteudo", "municipios_ibge.json"), encoding="utf-8") as fh:
        muns = json.load(fh)["municipios"]
    viz = vizinhos(muns)
    regioes = {}
    for cod in muns:
        soma = Counter()
        for outro in viz[cod]:
            soma.update(por_mun.get(outro, {}))
        validos = [(o, n) for o, n in soma.most_common() if o in cbo]
        if not validos:
            continue
        regioes[cod] = {"t": sum(n for _, n in validos), "c": len(viz[cod]),
                        "o": [[o, n] for o, n in validos[:TOP]]}
    usados = {o for r in regioes.values() for o, _ in r["o"]}
    sem_nome = sum(n for (m, o), n in admissoes.items() if o not in cbo)
    print(f"Municípios com dados: {len(regioes)}; ocupações nas listas: {len(usados)}; admissões sem nome de CBO: {sem_nome}")
    if len(regioes) < 4000:
        raise SystemExit(f"Só {len(regioes)} municípios com dados: algo correu mal, estado não gravado.")
    with open(ESTADO, "w", encoding="utf-8") as fh:
        json.dump({"ultimo": ultimo, "meses": [escolhidos[0], escolhidos[-1]],
                   "processado_em": datetime.date.today().isoformat(), "raio_km": RAIO_KM,
                   "cbo": {o: cbo[o] for o in sorted(usados)}, "municipios": regioes},
                  fh, ensure_ascii=False, separators=(",", ":"))
    print(f"Gravado {ESTADO} ({os.path.getsize(ESTADO) // 1024} KB)")


if __name__ == "__main__":
    main()
