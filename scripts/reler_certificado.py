"""Relê a página de cada curso sem certificado informado, à procura da frase que diz que o CERTIFICADO é gratuito
(regra M37, item 5; decisão do responsável, 24/12/2026: em 24/12 só 23 dos 2.782 cursos presenciais tinham a frase).

Para cada curso Publicado com a coluna Certificado vazia, «desconhecido» ou «sim» (tem certificado, sem dizer se é grátis), abre a «Página do curso» (ou o Link) e procura uma frase
que passe em certificado_da_frase («curso gratuito e com certificado» não chega: tem de ser o certificado que é
gratuito). Achou: grava Certificado = gratuito, a frase na Evidência e «certificado» nos Campos comprovados. Não
achou, ou a página não abre: nada muda (a página pode só não falar do certificado). Uma página aberta serve para
todos os cursos que apontam para ela. Linhas com «Revisto por pessoa» não são tocadas.

ENSAIO_PLANILHA=1: mostra o que gravaria, sem gravar. Grava o resumo em estado/certificados_relidos.json.
"""
import concurrent.futures
import datetime
import io
import os
import sys

from base import Base, frase_certificado_gratuito, texto_de_html
from comum import baixar_final, gravar_json

MARCA = "encontrada pelo código na página do curso"
MAXIMO = 2500  # páginas por rodada (o passo tem 25 minutos)


def texto(url):
    try:
        bruto, _ = baixar_final(url, timeout=25)
    except Exception as e:  # noqa: BLE001
        return None, str(e)[:60]
    if bruto[:5] == b"%PDF-":
        try:
            from pypdf import PdfReader
            return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(bruto)).pages[:20]), ""
        except Exception as e:  # noqa: BLE001
            return None, f"PDF ilegível ({str(e)[:40]})"
    return texto_de_html(bruto), ""


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    hoje = datetime.date.today().isoformat()
    base = Base()
    alvo = [r for r in base.tabela("Cursos") if (r.get("Estado") or "").strip() == "Publicado"
            and (r.get("Certificado") or "").strip().lower() in ("", "desconhecido", "sim") and not (r.get("Revisto por pessoa") or "").strip()]
    por_url = {}
    for r in alvo:
        url = ((r.get("Página do curso") or "").strip() or (r.get("Link") or "").strip())
        if url.startswith("http"):
            por_url.setdefault(url, []).append(r)
    urls = list(por_url)[:MAXIMO]
    print(f"Cursos sem certificado informado: {len(alvo)}; páginas a reler: {len(urls)} (de {len(por_url)})")
    resultados = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for url, (t, erro) in zip(urls, ex.map(texto, urls)):
            resultados[url] = (t, erro)
    alteracoes, achados, sem_abrir = [], [], 0
    for url in urls:
        t, erro = resultados[url]
        if t is None:
            sem_abrir += 1
            continue
        frase = frase_certificado_gratuito(t)
        if not frase:
            continue
        for r in por_url[url]:
            comp = [c.strip() for c in (r.get("Campos comprovados") or "").split(",") if c.strip()] + ["certificado"]
            evid = f"certificado: «{frase[:300]}» ({url}; {MARCA}, {hoje})"
            alteracoes.append((r["_linha"], {"Certificado": "gratuito", "Campos comprovados": ", ".join(dict.fromkeys(comp)),
                                             "Evidência": (evid + " | " + (r.get("Evidência") or "")).strip(" |")[:1500]}))
            achados.append({"id": r["ID"], "titulo": r.get("Título"), "url": url, "frase": frase[:300]})
    print(f"Páginas que não abriram: {sem_abrir}; cursos com a frase achada: {len(achados)}")
    for a in achados[:60]:
        print(f"  {a['id']} | {str(a['titulo'])[:60]} | «{a['frase'][:120]}»")
    gravar_json("estado/certificados_relidos.json", {"data": hoje, "ensaio": ensaio, "cursos_sem_certificado": len(alvo),
                                                     "paginas_relidas": len(urls), "paginas_sem_abrir": sem_abrir,
                                                     "achados": achados})
    if ensaio:
        print("Ensaio: nada gravado na planilha.")
        return
    base.atualizar("Cursos", alteracoes)
    print(f"Gravado em {len(alteracoes)} cursos.")


if __name__ == "__main__":
    sys.exit(main())
