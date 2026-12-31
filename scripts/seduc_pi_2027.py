"""Seduc PI: cidades, turnos e números dos 28 cursos técnicos da rede estadual do Piauí 2027 (31/12/2026).

A Lista de Oferta 2027 (https://seduc.pi.gov.br/ofertas/ano/2027; o site recusa o GitHub) foi lida no Chrome a 31/12/2026:
509 páginas, 6.097 ofertas. Contaram-se só as turmas novas («MODULO I» ou «MODULO I - PRESENCIAL») com vagas, em
«ENSINO MEDIO TECNICO EJA» e «ENSINO SUBSEQUENTE»; o resumo, conferido por soma de verificação, está em
estado/seduc_pi_ofertas_2027_modulo1.txt. Este passo corrige Cidade, Turno e os números da descrição dos cursos da
Entidade «Secretaria de Estado da Educação do Piauí (Seduc PI)» (agenda, item de 11/01/2027). Curso sem turma nova em
nenhuma cidade passa a «Encerrado». O cartão geral da EJA (C-cbd90929) não muda.
Idempotente. ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import json
import os
import re
import unicodedata

from base import Base

HOJE = "2026-12-31"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "estado", "seduc_pi_ofertas_2027_modulo1.txt")
HASH = 3456215926
LISTA = "https://seduc.pi.gov.br/ofertas/ano/2027"
TURNOS = [("M", "Manhã"), ("T", "Tarde"), ("N", "Noite"), ("I", "Integral")]


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().replace("'", " ").replace("-", " ")
    return " ".join(re.sub(r"[^A-Z ]", "", s).split())


def ler_dados():
    linhas = [l.rstrip("\n") for l in open(DADOS, encoding="utf-8")]
    corpo = [l for l in linhas if l and not l.startswith("# ")]
    h = 5381
    for ch in "\n".join(corpo):
        h = ((h * 33) ^ ord(ch)) & 0xFFFFFFFF
    if h != HASH:
        raise SystemExit(f"Soma de verificação diferente ({h}); o ficheiro mudou.")
    dados = {}
    for l in corpo:
        k, t, v, tu, cs = l.split("|")
        dados[k] = {"turmas": int(t), "vagas": int(v), "turnos": tu, "cidades": cs.split(";")}
    return dados


def chave(titulo):
    m = re.match(r"Técnico em (.+?) (com ensino médio \(EJA\)|\(para quem já tem o ensino médio\))", titulo or "")
    if not m:
        return None
    return ("E:" if "EJA" in m.group(2) else "S:") + norm(m.group(1))


def milhar(n):
    return f"{n:,}".replace(",", ".")


def nova_descricao(desc, d, cid):
    t, v, nc = d["turmas"], d["vagas"], len(d["cidades"])
    if cid == "C-c235b408":  # Segurança do Trabalho subsequente: 4 turmas em Teresina, uma em tempo integral
        return re.sub(r"São \d+ turmas novas à noite, com [\d\.]+ vagas, em \d+ cidades do Piauí \([^)]*\)\.",
                      f"São {t} turmas novas, com {milhar(v)} vagas, em {nc} cidades do Piauí (quatro em Teresina); "
                      "uma delas é em tempo integral, as outras à noite.", desc)
    desc = re.sub(r"São \d+ turmas novas", f"São {t} turmas novas", desc, count=1)
    desc = re.sub(r"[\d\.]+ vagas", f"{milhar(v)} vagas", desc, count=1)
    desc = re.sub(r"em \d+ cidades do Piauí", f"em {nc} cidades do Piauí", desc, count=1)
    return desc


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    dados = ler_dados()
    munis = json.load(open(os.path.join(RAIZ, "docs", "dados", "municipios.json"), encoding="utf-8"))["PI"]
    acento = {norm(n): n for n in munis}
    faltam = sorted({c for d in dados.values() for c in d["cidades"] if norm(c) not in acento})
    if faltam:
        raise SystemExit(f"Municípios sem nome no IBGE: {faltam}")
    base = Base()
    alteracoes, vistos = [], set()
    for r in base.tabela("Cursos"):
        if "Seduc PI" not in (r.get("Entidade") or ""):
            continue
        k = chave(r.get("Título"))
        if not k:
            continue
        vistos.add(k)
        mud = {}
        if k not in dados:
            if (r.get("Situação das inscrições") or "") != "Encerrado":
                mud = {"Situação das inscrições": "Encerrado",
                       "Notas": ((r.get("Notas") or "") + f"\n{HOJE}: a Lista de Oferta 2027 (lida no Chrome, 509 páginas) "
                                 "já não tem turma nova («MODULO I») deste curso; a única turma está no módulo II "
                                 "(turma em andamento). Passo seduc_pi_2027.py.").strip()}
        else:
            d = dados[k]
            cidades = ", ".join(sorted((acento[norm(c)] for c in d["cidades"]), key=norm))
            turno = ", ".join(nome for letra, nome in TURNOS if letra in d["turnos"])
            desc = nova_descricao(r.get("Descrição") or "", d, r.get("ID"))
            for col, val in (("Cidade", cidades), ("Turno", turno), ("Descrição", desc)):
                if (r.get(col) or "") != val:
                    mud[col] = val
            if mud:
                mud["Notas"] = ((r.get("Notas") or "") + f"\n{HOJE}: Lista de Oferta 2027 relida no Chrome (509 páginas): "
                                f"{d['turmas']} turmas novas, {d['vagas']} vagas, {len(d['cidades'])} cidades. "
                                "Passo seduc_pi_2027.py.").strip()
        if mud:
            mud["Última verificação"] = HOJE
            mud["Nota da verificação"] = f"{HOJE}: Lista de Oferta 2027 da Seduc PI lida no Chrome ({LISTA})."
            alteracoes.append((r["_linha"], mud))
            print(" ", r["ID"], r["Título"][:70], "|", ", ".join(c for c in mud if c not in ("Notas", "Última verificação", "Nota da verificação")))
    sem_linha = sorted(set(dados) - vistos)
    print(f"Cursos da Seduc PI mudados: {len(alteracoes)}. Na lista sem curso na planilha: {sem_linha or 'nenhum'}.")
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    base.atualizar("Cursos", alteracoes)
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
