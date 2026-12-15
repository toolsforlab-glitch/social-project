"""Temporário (T8, 15/12/2026): fecha pendências já resolvidas (cursos sem cidade, IFCE, Senac RR, SENAI ES). Apagar depois."""
import os, sys
sys.path.insert(0, os.getcwd())
from base import PENDENCIAS, Base, sim
H = "2026-12-15"
N = {
 "C-3c0037bb": "já tem as cidades dos CEJA na coluna Cidade (19 cidades).",
 "C-91a35321": "o curso está Oculto; não aparece no site.", "C-aad0b98e": "o curso está Oculto; não aparece no site.",
 "C-e196a679": "o curso está Oculto; não aparece no site.", "C-869cd529": "o curso está Oculto; não aparece no site.",
 "C-599b1620": "o curso está Oculto; não aparece no site.", "C-1671e88e": "já tem cidade (Fortaleza).",
 "C-d1e1ec27": "o curso já não está na planilha.", "C-603adb3e": "já tem cidade (Marília).",
 "C-b08e2ad1": "é curso online; não precisa de cidade.",
 "Edital 26/2026": "os 61 cursos do Edital 26/2026 (sorteio, inscrições até 21/12) já estão no site (C-48a769fd e seguintes).",
 "corte e costura - Edital 30/2026": "criado C-ff558bbd (Corte e Costura de Peças com Artesanato, Icapuí, só para mulheres no CadÚnico; inscrição presencial até 22/12). O link antigo leva agora a portal.ifce.edu.br.",
 "Introdução ao Aprendizado de Máquina": "o curso já está no site (C-3ac15281, Publicado).",
 "Técnico Integrado em Meio Ambiente": "fica fora (E3): a seleção é pela análise do histórico escolar (Edital 28/2026, item 1.2).",
 "Senac Roraima (PSG): a frase de gratuidade": "a leitura de 15/12 conferiu de novo a gratuidade e a renda; nenhuma seleção aberta. Resolvido sozinho (T34).",
 "SENAI ES: a frase de gratuidade": "a leitura de 15/12 conferiu de novo gratuidade, ordem de chegada e prazo no comunicado principal. Resolvido sozinho (T34).",
}
base = Base()
alts, usados = [], set()
for r in base.tabela(PENDENCIAS):
    p = r.get("Problema") or ""
    if sim(r.get("Feito")) or not p.strip():
        continue
    for chave, nota in N.items():
        if chave in p and (not chave.startswith("C-") or p.startswith("Curso presencial sem cidade")):
            notas = ((r.get("Notas") or "").strip() + f"\n{H}: {nota}").strip()
            alts.append((r["_linha"], {"Feito": "TRUE", "Visto pela última vez": H, "Notas": notas}))
            usados.add(chave)
            break
base.atualizar(PENDENCIAS, alts)
print(f"fechadas: {len(alts)}; chaves sem linha: {sorted(set(N) - usados)}")
