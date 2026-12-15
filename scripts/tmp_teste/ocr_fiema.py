"""Temporário (T8): conferir, nos PDFs oficiais da FIEMA, a frase de seleção de cada edital da auditoria de 13/12."""
import re, sys
sys.path.insert(0, "scripts")
from comum import baixar
from senac_ma import texto_por_ocr, texto_do_documento
PDFS2 = {
 "4802": "https://www.fiema.org.br/uploads/edital/25161/sXeIlfqKitvzH7HI5nbBywndgysOHjJo.pdf",
 "4803": "https://www.fiema.org.br/uploads/edital/25162/DGLF-tPepyQ2eMtUEO8u1Mblm6iEZ35L.pdf",
 "4804": "https://www.fiema.org.br/uploads/edital/25163/j5H5fe830MQjywwY_MdOX3j3fhwFSYAZ.pdf",
 "4806": "https://www.fiema.org.br/uploads/edital/25214/XJgNxvNin4NYvHtmAZfB2XV8Dj8GA-U-.pdf",
 "4809": "https://www.fiema.org.br/uploads/edital/25345/XBu_S-SUWKChSlW4prh5yTgv_Ab5oqRT.pdf",
 "4810": "https://www.fiema.org.br/uploads/edital/25249/8lcK5tk0n6AWmTzv8ybTVaMBcFj4GQ6Y.pdf",
 "4813": "https://www.fiema.org.br/uploads/edital/25287/EJRe_tzpPJXeok8V1uxLO2EWwMdxpW8p.pdf",
 "4814": "https://www.fiema.org.br/uploads/edital/25314/6SGdqDhBu9GBBl_IDh4CQCmha7DAt-Yk.pdf",
 "4815": "https://www.fiema.org.br/uploads/edital/25315/9SxWN68Za0aH0YgeBVVFuIOzRUh4B3in.pdf",
 "4817": "https://www.fiema.org.br/uploads/edital/25307/uhziEkH36jxhrq9jD6Ki7x67z_PY7lVc.pdf",
 "4818": "https://www.fiema.org.br/uploads/edital/25308/dC3PKGjZXXn4C-qOG6JCw0tQWkom_nge.pdf",
}
PDFS = {k: v for k, v in PDFS2.items() if k in ("4813", "4818")}
PDFS["4819"] = "https://www.fiema.org.br/uploads/edital/25309/-qkCyZLT-CG08wam-v6-xjh6cKRNgzOM.pdf"
PDFS["4820"] = "https://www.fiema.org.br/uploads/edital/25310/FM0-Ut-coS-zVmwMkbPkfwKqOMMAb47o.pdf"
PADRAO = re.compile(r"matutino|vespertino|noturno|semipresencial|presencial|EAD|manh[ãa]|tarde|noite|\d{2}h|\d{1,2}:\d{2}", re.I)
for num, url in PDFS.items():
    try:
        dados = baixar(url, timeout=90)
    except Exception as e:
        print(f"== {num}: não abriu ({type(e).__name__})"); continue
    t = texto_do_documento(dados, "application/pdf")
    if len(t.strip()) < 300:
        t = texto_por_ocr(dados, max_paginas=8)
    linhas = [re.sub(r"\s+", " ", l).strip() for l in t.splitlines()]
    achados = [l for l in linhas if PADRAO.search(l)]
    print(f"== {num} ({len(t)} caracteres)")
    for l in achados[:30]:
        print("   ", l[:220])
