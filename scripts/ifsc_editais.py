"""Editais de ingresso do IFSC (técnicos, qualificação profissional e idiomas), lidos por código, sem Claude (22/12/2026).

A página https://www.ifsc.edu.br/editais-com-inscricoes-abertas liga os editais em PDF («Edital NN/DEING/AAAA-S: …»).
Os cursos dos editais 27, 28 e 30 a 34 de 2027/1 foram criados à mão a 18/12/2026 (49 cursos), cada um com o PDF do
edital no Link. O quadro de cursos (Anexo I) tem células de várias linhas que o pdftotext parte de maneira diferente de
edital para edital, por isso este leitor não cria cursos sozinho. Faz o seguinte, todos os dias:
- lê na página a lista de editais e escolhe os que interessam ao site (técnicos subsequentes e concomitantes, PROEJA,
  qualificação profissional, idiomas, vagas remanescentes); ficam fora graduação, especialização, reopção, integrados
  e processos para servidores ou professores;
- em cada um, lê o PDF (pdftotext) e tira do cronograma o «PERÍODO DE INSCRIÇÕES» e a frase «O IFSC não cobra
  mensalidade…» e a forma de seleção (ordem de inscrição ou sorteio);
- nos cursos que já têm esse PDF no Link, corrige «Inscrições até» quando uma retificação mudou o prazo (com a frase);
- edital que ainda não tem cursos no site abre uma pendência, com o título, o período e a seleção, para a tarefa diária
  criar os cursos a partir do Anexo I (prova, teste de nivelamento ou entrevista: fora, E3).
Página que não abre: nada muda (T34). ENSAIO_PLANILHA=1 mostra o que faria, sem gravar.
"""
import html as _html
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

from base import Base, carregar_config, registar_pendencia
from comum import baixar, gravar_json, ler_json
from turmas import hoje_ceara

PAGINA = "https://www.ifsc.edu.br/editais-com-inscricoes-abertas"
ESTADO = "estado/ifsc_editais.json"
INTERESSA = re.compile(r"t[ée]cnicos?\s+(subsequente|concomitante)|qualifica[çc][ãa]o\s+profissional|idiomas|proeja|"
                       r"\beja\b|vagas?\s+remanescentes|forma[çc][ãa]o\s+inicial|\bfic\b", re.I)
FORA = re.compile(r"gradua[çc][ãa]o|especializa|mestrado|doutorado|reop[çc][ãa]o|integrad|servidor|docente|professor", re.I)


def limpo(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def simples(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("ﬁ", "fi").replace("ﬂ", "fl")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).lower()


def iso(d):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", d)
    return f"{m[3]}-{m[2]}-{m[1]}" if m else ""


def texto_pdf(dados):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(dados)
        f.flush()
        try:
            return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, check=True,
                                  timeout=120).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        import io
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(dados)).pages)
    except Exception:  # noqa: BLE001
        return ""


def chave_edital(url):
    """«edital-32_deing_2027_1…» → «32/2027/1»: a retificação muda o nome do PDF, não o número do edital."""
    m = re.search(r"edital[-_]?(\d+)[-_]deing[-_](\d{4})[-_](\d)", url or "", re.I)
    return f"{int(m[1])}/{m[2]}/{m[3]}" if m else (url or "").split("?")[0].rstrip("/")


def editais_da_pagina(pag):
    vistos = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]*/documents/d/ingresso/[^"#?]+)"[^>]*>(.*?)</a>', pag, re.S):
        titulo = limpo(txt)
        url = href if href.startswith("http") else "https://www.ifsc.edu.br" + href
        if titulo and url not in vistos:
            vistos[url] = titulo
    return [(u, t) for u, t in vistos.items() if INTERESSA.search(t) and not FORA.search(t)]


def periodo_inscricoes(texto):
    """(início, fim, frase) do «PERÍODO DE INSCRIÇÕES» no cronograma; as datas ficam à volta do rótulo."""
    s = simples(texto)
    i = s.find("periodo de inscricoes")
    if i < 0:
        return "", "", ""
    janela = s[max(0, i - 160):i + 220]
    datas = re.findall(r"\d{2}/\d{2}/\d{4}", janela)
    if len(datas) < 2:
        return "", "", ""
    ini, fim = iso(datas[0]), iso(datas[1])
    if not ini or not fim or fim < ini:
        return "", "", ""
    return ini, fim, f"{datas[0]} a {datas[1]} PERÍODO DE INSCRIÇÕES"


def selecao(texto, url=""):
    s = simples(texto)
    # a frase do próprio edital manda: «A seleção para as vagas será por sorteio público / por ordem de inscrição»
    m = re.search(r"selecao (?:para as vagas |dos candidatos )?sera (?:realizada )?(?:por|pela|mediante|atraves de) ([a-z ]{4,40})", s)
    if m:
        frase = m.group(1)
        if "sorteio" in frase:
            return "sorteio"
        if "ordem de inscricao" in frase:
            return "ordem de inscrição"
        return f"«{frase.strip()}» (ver no edital; prova ou entrevista: fora, E3)"
    # 22/12/2026: o IFSC põe a forma de seleção no nome do PDF (…-ordem-de-inscricao-…, …-sorteio-…); vale mais do que
    # achar «prova» ou «entrevista» soltas no texto (o edital 27 de 2027-1, por ordem de inscrição, caía em «com prova»)
    nome = simples(url.rsplit("/", 1)[-1].replace("-", " ").replace("_", " "))
    if "ordem de inscricao" in nome:
        return "ordem de inscrição"
    if "sorteio" in nome and "lista" not in nome and "resultado" not in nome:
        return "sorteio"
    if re.search(r"teste de nivelamento|prova objetiva|prova escrita|entrevista|analise (de|do) curriculo", s):
        return "com prova, teste ou entrevista (fora, E3, salvo se só valer para alguns cursos)"
    if "sorteio" in s:
        return "sorteio"
    if "ordem de inscricao" in s:
        return "ordem de inscrição"
    return "não identificada"


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    estado = ler_json(ESTADO, {})
    try:
        pag = baixar(PAGINA, timeout=90).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"IFSC: a página dos editais não abriu ({type(e).__name__}: {e}). Nada alterado.")
        return 0
    editais = editais_da_pagina(pag)
    if not editais:
        print("IFSC: nenhum edital de técnicos, qualificação ou idiomas na página (ou a página veio sem a lista). Nada alterado.")
        return 0
    print(f"IFSC: {len(editais)} editais que interessam ao site na página.")
    cursos = [r for r in base.tabela("Cursos") if "ifsc.edu.br/documents/d/ingresso/" in (r.get("Link") or "")]
    por_link = {}
    for r in cursos:
        por_link.setdefault(chave_edital(r["Link"]), []).append(r)
    alteracoes, pendencias = [], []
    for url, titulo in editais:
        try:
            texto = texto_pdf(baixar(url, timeout=90))
        except Exception as e:  # noqa: BLE001
            print(f"  ! {titulo}: o PDF não abriu ({type(e).__name__}).")
            continue
        if len(texto) < 1000:
            print(f"  ! {titulo}: o PDF veio sem texto.")
            continue
        ini, fim, frase = periodo_inscricoes(texto)
        gratis = "nao cobra mensalidade" in simples(texto)
        sel = selecao(texto, url)
        linhas = por_link.get(chave_edital(url), [])
        print(f"  · {titulo[:70]} | inscrições {ini or '?'} a {fim or '?'} | grátis: {'sim' if gratis else 'não achado'} | "
              f"seleção: {sel} | {len(linhas)} cursos no site")
        estado[url] = {"titulo": titulo, "inicio": ini, "fim": fim, "selecao": sel, "visto": hoje}
        if linhas and fim:
            for r in linhas:
                if (r.get("Revisto por pessoa") or "").strip() or (r.get("Inscrições até") or "")[:10] == fim:
                    continue
                if (r.get("Situação das inscrições") or "") == "Encerrado":
                    continue
                ev = (r.get("Evidência") or "")
                alteracoes.append((r["_linha"], {
                    "Inscrições até": fim, "Última verificação": hoje,
                    "Evidência": (ev + f" | data: «{frase}» ({url})")[:1500],
                    "Campos comprovados": ", ".join(dict.fromkeys(
                        [c.strip() for c in (r.get("Campos comprovados") or "").split(",") if c.strip()] + ["data"])),
                    "Nota da verificação": f"{hoje}: ifsc_editais.py: o cronograma do edital diz inscrições até {fim} "
                                           f"(antes: {r.get('Inscrições até') or 'vazio'})."}))
        elif not linhas and fim and fim >= hoje:
            pendencias.append((f"IFSC: edital sem cursos no site: {titulo} (inscrições de {ini} a {fim}; seleção: {sel}; "
                               f"{'O IFSC não cobra mensalidade' if gratis else 'frase de gratuidade não achada'}).",
                               "Criar os cursos a partir do Anexo I (um por curso e câmpus, M8), com o Link para este PDF. "
                               "Fora: prova, teste de nivelamento ou entrevista (E3) e cursos só para professores ou "
                               "estudantes da área (E4).", url))
    print(f"IFSC: {len(alteracoes)} cursos com prazo corrigido; {len(pendencias)} editais novos sem cursos no site.")
    if ensaio:
        for p in pendencias:
            print("   PENDÊNCIA:", p[0][:200])
        print("ENSAIO: nada gravado.")
        return 0
    base.atualizar("Cursos", alteracoes)
    for problema, o_que, link in pendencias:
        registar_pendencia(base, problema, o_que, link, origem="ifsc_editais.py")
    gravar_json(ESTADO, estado)
    base.guardar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
