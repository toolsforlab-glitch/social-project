"""Passo temporário (T8, 10/12/2026, auditoria dos resultados novos): (1) nos cartões da Fundação Bradesco, o botão de
cada curso diz «Inscreva-se na lista de espera»: título, «Como me inscrever» e «O que falta confirmar» passam a dizê-lo;
(2) nos cartões de Inglês e Informática do Sesc PE sai o endereço repetido. Apagar logo a seguir."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base

COMO_FB = ("1. Abra o catálogo da escola e veja os cursos e os pré-requisitos de cada um.\n"
           "2. Clique em «Mais informações» no curso que quiser e depois em «Inscreva-se na lista de espera».\n"
           "3. Confirme o cadastro pelo link enviado para o seu e-mail.\n"
           "4. Aguarde ser convocado pela escola quando a turma for formada.")
FALTA_FB = ("A inscrição é um cadastro na lista de espera de cada curso (o site também a chama «lista de interesse»): a escola "
            "convoca quando forma a turma, e o catálogo avisa: «As vagas são limitadas. A oferta do curso está sujeita à formação "
            "da turma.» A página não diz como as vagas são preenchidas nem quando abrem as próximas turmas.")
REPETIDO = " (endereço e telefone no Anexo II do edital, na página do PCG)"
base = Base()
alt = []
for r in base.tabela("Cursos"):
    ent, tit = r.get("Entidade") or "", r.get("Título") or ""
    if ent.startswith("Fundação Bradesco (cursos FIC"):
        novo = {"Título": tit.replace("(presenciais, inscrição na lista de interesse)", "(presenciais, inscrição na lista de espera)"),
                "Como me inscrever": COMO_FB, "O que falta confirmar": FALTA_FB,
                "Notas": (r.get("Notas") or "") + " 2026-12-10: auditoria: o botão de cada curso diz «Inscreva-se na lista de espera»; título e passos acertados."}
        alt.append((r["_linha"], novo))
    elif ent.startswith("Sesc Pernambuco") and REPETIDO in (r.get("Como me inscrever") or ""):
        alt.append((r["_linha"], {"Como me inscrever": r["Como me inscrever"].replace(REPETIDO, "")}))
        print("Sesc PE:", r["ID"], tit[:60])
base.atualizar("Cursos", alt)
base.guardar()
print(len(alt), "linhas acertadas")
