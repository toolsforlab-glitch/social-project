"""Temporário (T8, 15/12/2026): fecha pendências já tratadas no Chrome que ficaram abertas. Apagar depois."""
import os, sys
sys.path.insert(0, os.getcwd())
from base import PENDENCIAS, Base, sim
H = "2026-12-15"
LINHAS = {63: "o leitor senac_am.py voltou a ler (08/12).", 69: "a notícia era do CNU; nada a criar.",
          99: "fica fora (E3).", 107: "não é curso.", 108: "não é curso.", 109: "não é curso para a comunidade.",
          110: "não é curso para a comunidade.", 111: "criado C-6906e86e.", 134: "não é curso.", 142: "criado C-6aadd0ee.",
          144: "criado C-0fd22676.", 145: "criados C-a78c1657 e C-a10bf556.", 146: "não é curso.",
          147: "criados C-4c03e71b e C-11ae08fa.", 148: "nada a criar.", 154: "o leitor da FGV voltou a ler.",
          156: "não é curso.", 157: "o leitor do SENAR MG voltou a ler.", 164: "não é curso.",
          167: "a agenda voltou a ser lida a partir do GitHub (26 eventos só na região Oeste); era falha passageira. O leitor passou a fechar sozinho esta pendência quando volta a ler.",
          182: "nada a criar (0 vagas; só pré-inscrição de suplente).",
          138: "o cartão C-1fba6d23 (FADEX) está em Rever desde 15/12 (formulário fora do ar); a Cidade ficou Palmeirais, com aviso.",
          194: "a turma vinha sem cidade («Cadeia Criativa de Sobral»); preenchida (Sobral) e turmas.py passou a achar o município no nome da unidade («… de Sobral», «Café Senac - Viçosa»)."}
base = Base()
alts = []
for r in base.tabela(PENDENCIAS):
    n = r["_linha"]
    if n in LINHAS and not sim(r.get("Feito")):
        notas = ((r.get("Notas") or "").strip() + f"\n{H}: {LINHAS[n]}").strip()
        alts.append((n, {"Feito": "TRUE", "Visto pela última vez": H, "Notas": notas}))
        print(n, (r.get("Problema") or "")[:80])
base.atualizar(PENDENCIAS, alts)
print("fechadas:", len(alts))
