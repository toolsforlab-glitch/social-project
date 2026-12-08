"""Prepara o pacote da auditoria externa semanal do site (ChatGPT da assinatura do responsável, regra T5).

Pedido do responsável (8/12/2026), depois da primeira auditoria completa: repetir uma vez por semana, às terças, porque a
auditoria automática (auditar_site.py) cobre o que é mecânico e um olhar de fora pega o resto (conferir cursos
na página oficial, julgar textos).

Uso: python3 preparar_auditoria.py PASTA_DE_SAIDA [RELATORIO_ANTERIOR.md]
Grava em PASTA_DE_SAIDA:
  - site_AAAA-MM-DD.zip: a pasta docs/ do último commit (o site como está no ar);
  - PEDIDO DE AUDITORIA.md: conteudo/pedido_auditoria_site.md com a data, o commit e a pasta preenchidos;
  - auditoria_site.json: o resultado da auditoria automática mais recente (para comparar);
  - RELATORIO ANTERIOR.md: cópia do relatório da auditoria anterior, se for passado.
A pasta no Drive é «Auditoria do site (AAAA-MM-DD)», ao lado das anteriores; quem a grava lá é o Claude
(device_commit_files). Não altera o repositório.
"""
import datetime
import os
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git(*args):
    return subprocess.run(["git", "-C", RAIZ, *args], check=True, capture_output=True, text=True).stdout.strip()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    saida = sys.argv[1]
    os.makedirs(saida, exist_ok=True)
    commit, quando = git("log", "-1", "--format=%h %cI").split()
    momento = datetime.datetime.fromisoformat(quando).astimezone(datetime.timezone.utc)
    hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
    dados = {"{DATA}": hoje.isoformat(), "{DATA_BR}": hoje.strftime("%d/%m/%Y"),
             "{COMMIT}": commit, "{HORA}": momento.strftime("%H:%M")}

    zip_site = os.path.join(saida, f"site_{hoje.isoformat()}.zip")
    git("archive", "--format=zip", "-o", os.path.abspath(zip_site), "HEAD", "docs")

    with open(os.path.join(RAIZ, "conteudo", "pedido_auditoria_site.md"), encoding="utf-8") as f:
        pedido = f.read()
    for chave, valor in dados.items():
        pedido = pedido.replace(chave, valor)
    assert "{" not in pedido.split("## O que verificar")[0], "marcador sem preencher no pedido"
    with open(os.path.join(saida, "PEDIDO DE AUDITORIA.md"), "w", encoding="utf-8") as f:
        f.write(pedido)

    auto = os.path.join(RAIZ, "estado", "auditoria_site.json")
    if os.path.exists(auto):
        shutil.copy(auto, os.path.join(saida, "auditoria_site.json"))
    if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
        shutil.copy(sys.argv[2], os.path.join(saida, "RELATORIO ANTERIOR.md"))

    for nome in sorted(os.listdir(saida)):
        print(f"{nome} {round(os.path.getsize(os.path.join(saida, nome)) / 1e6, 1)} MB")
    print(f"Pasta no Drive: Auditoria do site ({hoje.isoformat()}) · commit {commit}")


if __name__ == "__main__":
    main()
