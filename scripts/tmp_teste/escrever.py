"""Passo temporário (T8, 12/12/2026): o formulário de inscrição do Edital 29/2026 da FADEX (Qualifica Piauí),
https://acredita-inscricoes.vercel.app/ (item 7.1 do edital, lido no Chrome a 12/12), dá «404 DEPLOYMENT_NOT_FOUND».
Aviso público no cartão C-1fba6d23, junto com o da Palmeirais. Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base
AVISO = ("O formulário de inscrição indicado no edital (acredita-inscricoes.vercel.app) não abre desde 12/12/2026: "
         "antes de ir, confirme com a FADEX ou com a Secretaria do Trabalho do Piauí (SETRE) como se inscrever. "
         "O edital escreve «Palmeiras» na lista de cidades, mas não existe município com esse nome no Piauí; pela "
         "posição na lista, deve ser Palmeirais. Se você mora em Palmeirais, confirme também isso com a FADEX.")
base = Base()
alt = []
for r in base.tabela("Cursos"):
    if r.get("ID") == "C-1fba6d23":
        alt.append((r["_linha"], {
            "Aviso no site": AVISO,
            "Notas": (r.get("Notas", "") + "\n2026-12-12: auditoria 10 (ChatGPT) e conferência no Chrome: o formulário do item 7.1 do edital (https://acredita-inscricoes.vercel.app/) dá «404 DEPLOYMENT_NOT_FOUND»; a página do edital continua com «Inscrições abertas». Nenhum formulário novo achado na busca. Aviso público; reconferir a 15/12 e, se continuar fora do ar, propor ao responsável esconder o cartão.").strip(),
            "O que falta confirmar": (r.get("O que falta confirmar", "") + " O formulário de inscrição do edital está fora do ar desde 12/12/2026.").strip(),
        }))
base.atualizar("Cursos", alt); base.guardar(); print(len(alt), "linha acertada")
