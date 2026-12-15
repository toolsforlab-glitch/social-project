"""Temporário (T8): texto de editais do IFCE, com as linhas que interessam. Apagar depois."""
import re, sys
sys.path.insert(0, "scripts")
from comum import baixar
from senac_ma import texto_por_ocr, texto_do_documento
PDFS = {
 "ifce-26-edital": "https://qselecao.ifce.edu.br/download.aspx?cod_arquivo_download=75814",
 "ifce-26-anexos": "https://qselecao.ifce.edu.br/download.aspx?cod_arquivo_download=75817",
 "aracati-30": "https://portal.ifce.edu.br/documents/29483/Edital_30-2026_-_Sele%C3%A7%C3%A3o_participantes_curso_de_corte_e_costura.pdf",
 "limoeiro-34-ml": "https://portal.ifce.edu.br/documents/29711/LN_Edital_34_2026_Selecao_Curso_Extensao_Intro_Aprendizado_Maquina1.pdf",
 "limoeiro-28-ma": "https://portal.ifce.edu.br/documents/29754/LN_Edital_28_2026_PS_Tecnico_Integrado_Meio_Ambiente_2027.pdf",
}
PADRAO = re.compile(r"gratuit|isent|taxa|sorteio|ordem de|prova|histórico|boletim|notas?\b|entrevista|análise|classifica|inscri[çc]|\d{2}/\d{2}/20\d{2}|escolaridade|fundamental|m[ée]dio|vagas|turno|idade|anos|requisit|conhecimento|público|destinad|matr[íi]cula|início|aulas|carga", re.I)
for nome, url in PDFS.items():
    try:
        dados = baixar(url, timeout=90)
    except Exception as e:
        print(f"== {nome}: não abriu ({type(e).__name__}: {e})"); continue
    t = texto_do_documento(dados, "application/pdf")
    if len(t) < 500:
        t = texto_por_ocr(dados, max_paginas=14)
    print(f"== {nome}: {len(dados)} bytes, texto {len(t)}")
    linhas = [re.sub(r"\s+", " ", x).strip() for x in t.splitlines()]
    if nome == "ifce-26-anexos":
        for l in linhas[:400]:
            if l: print("   ", l[:200])
        continue
    for l in linhas:
        if l and PADRAO.search(l):
            print("   ", l[:220])
