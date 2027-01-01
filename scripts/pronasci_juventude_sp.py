"""Pronasci Juventude São Paulo (IFSP), C-22c63c8a: publicar (decisão do responsável, 01/01/2027).

O curso estava em Rever desde 21/12/2026 porque a seleção é por entrevista de acolhimento com pontos (80 sociais e 20 de
«interesse e motivação», sem eliminação por conhecimento). O responsável decidiu que entra pela I5 (critérios sociais),
com a entrevista dita no cartão. ENSAIO_PLANILHA=1 mostra a linha, sem gravar.
"""
import os

from base import Base

ID = "C-22c63c8a"
HOJE = "2027-01-01"
AVISO = ("A seleção é por entrevista de acolhimento, com pontos: 80 por critérios sociais e 20 por interesse e motivação. "
         "Ninguém é eliminado por conhecimento.")


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    linhas = [r for r in base.tabela("Cursos") if r.get("ID") == ID]
    if len(linhas) != 1:
        print(f"::error::{ID}: {len(linhas)} linha(s) na planilha.")
        return 1
    r = linhas[0]
    for k in ("Estado", "Título", "Entidade", "Cidade", "Descrição", "Requisitos", "Inscrições até", "Como me inscrever",
              "Aviso no site", "O que falta confirmar", "Campos comprovados", "Evidência", "Notas", "Mudança a rever",
              "Situação das inscrições", "Link", "Página do curso"):
        print(f"[{k}] {r.get(k) or ''}")
    mud = {"Estado": "Publicado", "Aviso no site": AVISO, "Mudança a rever": "FALSE",
           "O que falta confirmar": "O edital não diz que cursos FIC são nem fala de certificado.",
           "Notas": (r.get("Notas") or "") + f"\n{HOJE}: Publicado por decisão do responsável: a entrevista com pontos é "
                    f"quase toda social (80 de 100) e não elimina por conhecimento; entra pela I5, com aviso no cartão."}
    if (r.get("Estado") or "") == "Publicado" and (r.get("Aviso no site") or "") == AVISO:
        print("Já estava publicado com o aviso; nada a fazer.")
        return 0
    if ensaio:
        print("ENSAIO_PLANILHA=1: nada gravado.")
        return 0
    base.atualizar("Cursos", [(r["_linha"], mud)])
    base.guardar()
    print("Gravado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
