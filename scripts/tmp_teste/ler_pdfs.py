"""Temporário (T8): texto de PDFs oficiais (texto e OCR), com as linhas que interessam. Apagar depois."""
import re, sys
sys.path.insert(0, "scripts")
from comum import baixar
from senac_ma import texto_por_ocr, texto_do_documento
PDFS = {"faifsul-173": "https://www.faifsul.org/manager/uploads/editaisfiles/edital-faifsul-n-173-2026-a-r-744.pdf"}
PADRAO = re.compile(r"gratuit|sem custo|sorteio|ordem de|prova|inscri[çc]|per[íi]odo|\d{2}/\d{2}/20\d{2}|escolaridade|fundamental|m[ée]dio|vagas|turno|manh[ãa]|tarde|noite|bolsa|araucária|local|idade|anos|requisit", re.I)
for nome, url in PDFS.items():
    dados = baixar(url, timeout=90)
    t1 = texto_do_documento(dados, "application/pdf")
    t2 = texto_por_ocr(dados, max_paginas=14)
    print(f"== {nome}: texto {len(t1)} | ocr {len(t2)}")
    for l in (re.sub(r"\s+", " ", x).strip() for x in t2.splitlines()):
        if l and PADRAO.search(l):
            print("   ", l[:230])
