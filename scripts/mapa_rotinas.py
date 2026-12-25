"""Mapa das rotinas, gerado a partir do próprio repositório (housekeeping de 2/12/2026, pedido do responsável).

Porquê: com mais de 80 scripts, 5 workflows, leituras no Chrome e tarefas agendadas, o ROTINAS.md escrito à mão
desatualizava-se. Este script lê os workflows, os scripts e as listas de fontes e reescreve, no ROTINAS.md, só a parte
entre as marcas «<!-- mapa:inicio -->» e «<!-- mapa:fim -->»: que script corre onde, se usa Claude, o que faz (1.ª
linha da docstring) e quantas fontes tem cada lista. No fim avisa do que está fora do sítio: script sem docstring,
script que nenhum workflow, tarefa ou outro script usa, workflow que chama um script que não existe.

Correr: `python3 scripts/mapa_rotinas.py` (sem rede, sem planilha, sem Claude). Faz parte do passo «Depois» de uma fonte
nova (REGRAS T22). `--verificar` só avisa e devolve 1 se o mapa do ROTINAS.md estiver desatualizado.
"""
import ast
import glob
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
ROTINAS = os.path.join(RAIZ, "ROTINAS.md")
INICIO, FIM = "<!-- mapa:inicio -->", "<!-- mapa:fim -->"

WORKFLOWS = {"noticias.yml": "Cursos do dia", "semanal.yml": "Semana", "site.yml": "Site", "caged.yml": "Caged",
             "verificar.yml": "à mão"}

# Leituras no Chrome do responsável. TEM de bater com as tarefas agendadas «Projeto Social – trabalho manual (diário)»
# (passo 3b) e «Projeto Social – Senar RS e SP, SENAI DF e SER Família MT no Chrome (semanal)». Mudou uma? Muda a outra.
CHROME = {
    "senac_sp_navegador.py": ("navegador/senac_sp.js", "diária (3b)", "https://www.sp.senac.br/bolsas-de-estudo"),
    "senai_sp_navegador.py": ("navegador/senai_sp.js", "diária (3b)", "https://www.sp.senai.br/cursos/cursos-livres/0?gratuito=1"),
    "senac_pr_navegador.py": ("navegador/senac_pr.js", "diária (3b)", "https://www.pr.senac.br/busca/?p=psg"),
    "guia_curitiba_navegador.py": ("navegador/guia_curitiba.js", "diária (3b)", "https://guia.curitiba.pr.gov.br/evento/listar"),
    "uberlandia_navegador.py": ("navegador/uberlandia.js", "diária (3b)", "https://www.uberlandia.mg.gov.br/"),
    "senac_rj_navegador.py": ("navegador/senac_rj.js", "diária (3b)", "https://www.rj.senac.br/curso-tecnico-gratuito/turmas"),
    "senac_df_navegador.py": ("navegador/senac_df.js", "diária (3b)", "https://www.df.senac.br/programa-de-bolsas/"),
    "senai_df_navegador.py": ("navegador/senai_df.js", "semanal (segundas)", "https://sistemafibra.org.br/senai/cursos_gratuidade/indexCursos.php"),
    "senar_navegador.py": ("navegador/senar_rs.js + senar_sp.js", "semanal (segundas)", "https://www.senar-rs.com.br/agenda · https://faespsenar.com.br/cursos/"),
}
# Ferramentas do Chrome sem leitor próprio, coladas na página quando é preciso (ex.: PDFs, regra T18): não são órfãs.
FERRAMENTAS_CHROME = {"ler_pdf.js"}
# Passos que só se correm à mão, a pedido (auditorias do ChatGPT, conversões): não são órfãos.
A_PEDIDO = {"consultar_gpt.py", "aplicar_chatgpt.py", "chatgpt_certificado.py", "aplicar_certificado.py",
            "gpt_certificado.py", "chatgpt_eja.py", "aplicar_eja.py", "pt_br.py", "gpt_sebrae.py", "mapa_rotinas.py"}
# Corridos pelo Claude na conversa (não pelo verificar.yml): o rótulo diz isso.
PELO_CLAUDE = {"preparar_auditoria.py": "à mão, pelo Claude (auditoria semanal do site, T5)",
               # mantido de propósito (decisão do responsável, 25/12/2026: «posso precisar futuramente»)
               "gerar_icones.py": "à mão, quando um ícone do site mudar (mantido pelo responsável, 25/12/2026)"}


def ler(caminho):
    return open(caminho, encoding="utf-8", errors="ignore").read()


def docstring(caminho):
    if caminho.endswith(".js"):
        m = re.match(r"\s*/[/*]\s*(.+)", ler(caminho))
        return m.group(1).strip(" */") if m else ""
    try:
        d = ast.get_docstring(ast.parse(ler(caminho))) or ""
    except SyntaxError:
        return "(erro de sintaxe)"
    primeira = re.split(r"\n\s*\n", d.strip())[0] if d else ""
    return re.sub(r"\s+", " ", primeira)


def usa_claude(texto):
    return bool(re.search(r"(?<![\w.])claude\(", texto))


def recolher():
    wf, opcoes, faltam = {}, set(), []
    for f in sorted(glob.glob(os.path.join(RAIZ, ".github", "workflows", "*.yml"))):
        nome, t = os.path.basename(f), ler(f)
        for s in re.findall(r"python3? (?:scripts/)?([a-z_0-9]+\.py)", t) + re.findall(r"node (?:scripts/)?([a-z_0-9]+\.js)", t):
            wf.setdefault(s, set()).add(WORKFLOWS.get(nome, nome))
        m = re.search(r"options:\s*\[([^\]]+)\]", t)
        if m:
            opcoes |= {s.strip() for s in m.group(1).split(",")}
    caminhos = sorted(glob.glob(os.path.join(AQUI, "*.py")) + glob.glob(os.path.join(AQUI, "*.js")))
    textos = {os.path.basename(p): ler(p) for p in caminhos}
    for s in set(wf) | opcoes:
        if s not in textos:
            faltam.append(s)
    return wf, opcoes, textos, caminhos, faltam


def contagens():
    sys.path.insert(0, AQUI)
    saida = []
    try:
        import noticias_oficiais
        saida.append(("Notícias oficiais (`noticias_oficiais.py`, lista `FONTES`)", len(noticias_oficiais.FONTES)))
    except Exception as e:  # noqa: BLE001
        saida.append((f"Notícias oficiais: não consegui contar ({type(e).__name__})", 0))
    try:
        import vigiar
        saida.append(("Vigias (`vigiar.py`, lista `VIGIAS`)", len(vigiar.VIGIAS)))
    except Exception as e:  # noqa: BLE001
        saida.append((f"Vigias: não consegui contar ({type(e).__name__})", 0))
    try:
        import senac_ma
        saida.append(("Editais lidos com Claude (`senac_ma.py`, lista `FONTES`)", len(senac_ma.FONTES)))
    except Exception as e:  # noqa: BLE001
        saida.append((f"Editais: não consegui contar ({type(e).__name__})", 0))
    try:
        fn = json.load(open(os.path.join(RAIZ, "fontes_navegador.json"), encoding="utf-8"))["fontes"]
        vpn = [f["nome"] for f in fn if "pendente de vpn" in json.dumps(f, ensure_ascii=False).lower()]
        saida.append(("Fontes lidas no Chrome pela tarefa diária (`fontes_navegador.json`)", len(fn)))
        saida.append(("… das quais «pendente de VPN» (esperam o computador no Brasil)", len(vpn)))
    except Exception as e:  # noqa: BLE001
        saida.append((f"fontes_navegador.json: não consegui contar ({type(e).__name__})", 0))
    try:
        ag = json.load(open(os.path.join(RAIZ, "estado", "agenda_manual.json"), encoding="utf-8"))
        itens = ag.get("itens", ag) if isinstance(ag, dict) else ag
        abertos = [i for i in itens if isinstance(i, dict) and not (i.get("feito") or "").strip()]
        saida.append(("Lembretes da agenda por fazer (`estado/agenda_manual.json`)", len(abertos)))
    except Exception as e:  # noqa: BLE001
        saida.append((f"agenda_manual.json: não consegui contar ({type(e).__name__})", 0))
    return saida


def gerar():
    wf, opcoes, textos, caminhos, faltam = recolher()
    importados = {}
    for nome, t in textos.items():
        for outro in textos:
            mod = outro[:-3]
            if outro != nome and re.search(r"^\s*(?:from|import)\s+" + re.escape(mod) + r"\b", t, re.M):
                importados.setdefault(outro, set()).add(nome)
    grupos = {"Rotinas do GitHub": [], "Leituras no Chrome (texto gravado no Chrome, passado à base no GitHub)": [],
              "Passos à mão (auditorias, conversões)": [], "Módulos comuns (usados pelos outros scripts)": [],
              "Sem uso": []}
    avisos = [f"workflow chama «{s}», que não existe em scripts/" for s in faltam]
    for p in caminhos:
        s = os.path.basename(p)
        doc = docstring(p)
        if not doc:
            avisos.append(f"{s}: sem docstring (diga no topo o que faz e porquê)")
        doc = doc if len(doc) <= 170 else doc[:167].rsplit(" ", 1)[0] + "…"
        doc = doc.replace("|", "\\|")
        claude = "sim" if usa_claude(textos[s]) else ""
        onde = sorted(wf.get(s, set()))
        if s in CHROME:
            ext, freq, pag = CHROME[s]
            grupos["Leituras no Chrome (texto gravado no Chrome, passado à base no GitHub)"].append(
                f"| `{s}` | {freq}: `{ext}` em {pag}" + (f"; também em {', '.join(onde)}" if onde and onde != ["à mão"] else "")
                + f" | {claude} | {doc} |")
        elif onde and onde != ["à mão"]:
            grupos["Rotinas do GitHub"].append(f"| `{s}` | {', '.join(o for o in onde if o != 'à mão')} | {claude} | {doc} |")
        elif s in PELO_CLAUDE:
            grupos["Passos à mão (auditorias, conversões)"].append(f"| `{s}` | {PELO_CLAUDE[s]} | {claude} | {doc} |")
        elif s in A_PEDIDO or (s in opcoes and s not in importados):
            grupos["Passos à mão (auditorias, conversões)"].append(f"| `{s}` | à mão (`verificar.yml`) | {claude} | {doc} |")
        elif s in importados:
            usado = ", ".join(sorted(importados[s])[:4]) + ("…" if len(importados[s]) > 4 else "")
            grupos["Módulos comuns (usados pelos outros scripts)"].append(f"| `{s}` | usado por {usado} | {claude} | {doc} |")
        else:
            grupos["Sem uso"].append(f"| `{s}` | — | {claude} | {doc} |")
            avisos.append(f"{s}: nenhum workflow, tarefa ou script o usa (candidato a sair; decide o responsável)")
    for js in sorted(glob.glob(os.path.join(AQUI, "navegador", "*.js"))):
        n = "navegador/" + os.path.basename(js)
        if os.path.basename(js) in FERRAMENTAS_CHROME:
            continue
        if not any(n in v[0] or os.path.basename(js) in v[0] for v in CHROME.values()):
            avisos.append(f"scripts/{n}: nenhum passo do Chrome o usa")
    linhas = [INICIO, "", "## 3. Mapa dos scripts (gerado)", "",
              "Gerado por `scripts/mapa_rotinas.py` a partir dos workflows e dos próprios scripts; não editar à mão. "
              "«Claude» = o script chama a API da Anthropic (paga à parte).", ""]
    for titulo, itens in grupos.items():
        if not itens:
            continue
        linhas += [f"### {titulo} ({len(itens)})", "", "| Script | Onde corre | Claude | O que faz |", "|---|---|---|---|",
                   *itens, ""]
    linhas += ["### Listas de fontes", "", "| Lista | Quantas |", "|---|---|",
               *[f"| {n} | {q} |" for n, q in contagens()], ""]
    if avisos:
        linhas += ["### Avisos do mapa", "", *[f"- {a}" for a in avisos], ""]
    linhas.append(FIM)
    return "\n".join(linhas), avisos


def main():
    bloco, avisos = gerar()
    atual = ler(ROTINAS)
    if INICIO in atual and FIM in atual:
        novo = atual[:atual.index(INICIO)] + bloco + atual[atual.index(FIM) + len(FIM):]
    else:
        novo = atual.rstrip() + "\n\n" + bloco + "\n"
    if "--verificar" in sys.argv:
        igual = novo == atual
        print("Mapa das rotinas: " + ("em dia." if igual else "DESATUALIZADO: corra python3 scripts/mapa_rotinas.py."))
        for a in avisos:
            print("  aviso:", a)
        return 0 if igual else 1
    if novo != atual:
        open(ROTINAS, "w", encoding="utf-8").write(novo)
    print(f"Mapa das rotinas: ROTINAS.md {'atualizado' if novo != atual else 'já estava em dia'}; {len(avisos)} avisos.")
    for a in avisos:
        print("  aviso:", a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
