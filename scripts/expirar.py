"""Expira todos os dias os cursos cujo prazo de inscrição já passou.

A regra completa de expiração (prazo passado, curso sem prazo que já começou, curso da rotina que deixou de aparecer)
corre em cursos.py, que só corre à segunda-feira (semanal.yml). Entre duas segundas, um curso com o prazo passado
ficava Publicado até seis dias, e as páginas fixas mostravam «Inscrições abertas» quando a data não estava comprovada.
Este passo, na rotina diária, aplica só a parte do prazo, que não depende de nenhuma leitura (4/12/2026).

Só mexe em Novo e Publicado: Rever e Oculto ficam como uma pessoa os deixou.
"""
import re
import sys

from base import Base, hoje_iso

ABA = "Cursos"


def data_iso(valor):
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(valor or "").strip())
    return m.group(1) if m else ""


def main():
    base = Base()
    hoje_txt = hoje_iso()
    alteracoes = []
    for r in base.tabela(ABA):
        if r.get("Estado") not in ("Novo", "Publicado"):
            continue
        fim = data_iso(r.get("Inscrições até"))
        if fim and fim < hoje_txt:
            alteracoes.append((r["_linha"], {"Estado": "Expirado"}))
            print(f"  ⨯ {r.get('ID')} {r.get('Título', '')[:80]} (inscrições até {fim})")
    base.atualizar(ABA, alteracoes)
    base.guardar()
    print(f"Expirados hoje pelo prazo: {len(alteracoes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
