"""Passo temporário (T8), 13/12/2026: duas turmas do SENAI MA revistas à mão e o nome de um curso corrigido. Apagar depois."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base

ALT = json.loads('{"T-3d254ec2": {"Estado": "Publicado", "Início": "2027-02-01", "Notas": "2026-12-13: revisto (Claude): início das aulas conferido no PDF digitalizado do Edital 02/2027 de Caxias, lido por OCR (Anexo IV: «Início das aulas 01/02/2027»). O edital tem turmas à tarde e à noite.", "Auditoria": "2026-12-13: revisto à mão (Claude): início das aulas conferido no edital."}, "T-43fe7d61": {"Estado": "Publicado", "Título na fonte": "Técnico em Eletrônica", "Início": "2027-02-17", "Horário": "Matutino (início a 17/02/2027) ou vespertino (início a 25/02/2027)", "Notas": "2026-12-13: revisto (Claude): nome corrigido (o leitor gravou «Técnico em Eletrônica - (turno»); datas conferidas no Anexo I do Edital 01/2027 de São Luís, PDF digitalizado lido por OCR («Matutino 17/02/2027», «Vespertino 25/02/2027»).", "Auditoria": "2026-12-13: revisto à mão (Claude): início das aulas conferido no edital."}}')
CUR = json.loads('{"C-08afe9bd": {"Título": "Técnico em Eletrônica"}}')
b = Base()
a = [(r["_linha"], ALT[r["ID"]]) for r in b.tabela("Turmas") if r.get("ID") in ALT]
c = [(r["_linha"], CUR[r["ID"]]) for r in b.tabela("Cursos") if r.get("ID") in CUR]
print("turmas:", len(a), "cursos:", len(c))
b.atualizar("Turmas", a)
b.atualizar("Cursos", c)
b.guardar()
