"""SENAI Amazonas: idade e escolaridade de cada turma, lidas por código da «Programação de cursos» (28/12/2026).

O leitor dos editais (senac_ma.py) cria as turmas do SENAI Amazonas a partir da Chamada Pública e da planilha
«Programação de cursos», mas não guarda a coluna «PRÉ REQUISITOS» da planilha («A partir de 18 anos. Ensino Fundamental
Completo.»). Este passo relê a planilha (PDF oficial, endereço em estado/senai_am_chamadas.json), acha cada turma pelo
código («APP.ALE.056», que está no fim do link da turma) e preenche «Idade mínima» e «Escolaridade» da turma quando
estão vazias. Só grava quando o trecho da turma tem uma única idade e uma única escolaridade; na dúvida não grava.
PDF que não abre ou código que não aparece: nada muda. ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import json
import os
import re
import sys

from base import Base, carregar_config, texto_de_html
from comum import baixar

ESTADO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "senai_am_chamadas.json")
CODIGO = re.compile(r"\b[A-Z]{2,4}\.[A-Z0-9]{2,4}\.\d{2,4}\b")
def _solto(palavra):
    """A palavra com espaços opcionais entre as letras: o texto tirado do PDF às vezes parte as palavras («Fund amental»)."""
    return r"\s?".join(palavra)


IDADE = re.compile(r"a\s*partir\s*de\s+(\d{2})\s*anos", re.I)
ESCOLA = re.compile(_solto("ensino") + r"\s+(?P<nivel>" + _solto("fundamental") + "|" + _solto("m[ée]dio") + r")(?:\s+(?:ii|i|2|1))?\s+(?P<estado>"
                    + _solto("incompleto") + "|" + _solto("completo") + ")", re.I)


def requisitos_por_codigo(texto):
    """{código: (idade, frase da escolaridade)} a partir do texto da planilha; o trecho de uma turma vai do seu código
    até ao código seguinte."""
    out = {}
    marcas = list(CODIGO.finditer(texto))
    for i, m in enumerate(marcas):
        trecho = texto[m.end(): marcas[i + 1].start() if i + 1 < len(marcas) else m.end() + 400]
        idades = {x for x in IDADE.findall(trecho)}
        escolas = {"Ensino " + re.sub(r"\s", "", x.group("nivel")).lower().replace("medio", "médio") + " "
                   + re.sub(r"\s", "", x.group("estado")).lower() for x in ESCOLA.finditer(trecho)}
        out[m.group(0)] = (idades.pop() if len(idades) == 1 else "", escolas.pop() if len(escolas) == 1 else "")
    return out


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    with open(ESTADO, encoding="utf-8") as f:
        programacoes = json.load(f).get("programacoes") or {}
    base = Base()
    carregar_config(base)
    turmas = [t for t in base.tabela("Turmas") if "fieam.org.br/senai" in (t.get("Link da turma") or "") and "#" in t["Link da turma"]]
    lidos = {}
    for chave, url in programacoes.items():
        try:
            lidos.update(requisitos_por_codigo(texto_de_html(baixar(url, timeout=90))))
        except Exception as e:  # noqa: BLE001
            print(f"  ! programação {chave} não abriu ({type(e).__name__}); nada muda para ela.")
    print(f"SENAI Amazonas: {len(turmas)} turmas na planilha do projeto; {len(lidos)} códigos lidos das programações.")
    alteracoes, sem = [], 0
    for t in turmas:
        codigo = t["Link da turma"].rsplit("#", 1)[-1].upper().replace("-", ".")
        idade, escola = lidos.get(codigo, ("", ""))
        mud = {}
        if idade and not (t.get("Idade mínima") or "").strip():
            mud["Idade mínima"] = idade
        if escola and not (t.get("Escolaridade") or "").strip():
            mud["Escolaridade"] = escola
        if mud:
            alteracoes.append((t["_linha"], mud))
        elif codigo not in lidos or not (idade or escola):
            sem += 1
    for _, m in alteracoes[:8]:
        print("   ·", m)
    print(f"SENAI Amazonas: {len(alteracoes)} turmas com idade ou escolaridade a preencher; {sem} sem requisito lido.")
    if ensaio:
        print("ENSAIO: nada gravado.")
        return 0
    base.atualizar("Turmas", alteracoes)
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
