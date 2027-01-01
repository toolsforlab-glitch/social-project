"""Verificação das organizações e unidades de inscrição, sem Claude.

Para cada organização, lê o texto bruto das páginas indicadas em "Fonte" e confirma, por código,
se cada dado (morada, bairro, CEP, telefone, email, horário, o que levar) aparece lá tal como está
na folha. A rotina nunca altera esses dados: só regista o que está comprovado, o que deixou de
aparecer e o que falta confirmar, e marca "Mudança a rever" quando há risco.

Regras (ver também o separador "Como usar"):
- Só conta como prova o texto da página oficial, lido diretamente. Resumos de modelos não contam.
- Um dado que não aparece na fonte fica por confirmar e não aparece no site.
- Um dado que estava comprovado e deixou de aparecer marca a organização para rever.
- Se a fonte não abre, nada é alterado; só depois de N falhas seguidas a organização vai para rever.
- Organizações revistas por uma pessoa continuam a ser verificadas, mas a rotina apenas avisa.
- Uma unidade Nova é publicada sozinha quando a morada está comprovada na página oficial, não tinha
  "Mudança a rever" marcada e nenhum dado desapareceu. No site só aparecem os campos comprovados.
"""
import datetime
import os
import re
import sys

from base import HISTORICO, Base, carregar_config, hoje_iso, numero, sim, texto_de_html, trecho, valor_na_fonte
from comum import baixar

ABA = "Organizações"
CAMPOS = [("morada", "Morada", "texto"), ("bairro", "Bairro", "texto"), ("cep", "CEP", "cep"),
          ("telefone", "Telefone", "telefone"), ("whatsapp", "WhatsApp", "telefone"), ("email", "Email", "texto"),
          ("horário", "Horário de atendimento", "texto"), ("o que levar", "O que levar", "texto")]
MAX_POR_EXECUCAO = int(os.environ.get("MAX_ORGANIZACOES", "200"))


def fontes(r):
    return re.findall(r"https?://[^\s|,]+", r.get("Fonte") or "")


PAGINAS_CHROME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "navegador", "paginas")
MAX_DIAS_CHROME = 120


def copia_do_chrome(url):
    """Texto de uma página oficial que recusa o GitHub, lida no Chrome e guardada em estado/navegador/paginas/
    (1.ª linha «#LIDO|AAAA-MM-DD|endereço»; regra M39, 28/12/2026). Só vale até MAX_DIAS_CHROME dias: depois disso a
    fonte volta a contar como falha, e a unidade vai para rever, até alguém reler a página no Chrome."""
    if not os.path.isdir(PAGINAS_CHROME):
        return ""
    for nome in sorted(os.listdir(PAGINAS_CHROME)):
        with open(os.path.join(PAGINAS_CHROME, nome), encoding="utf-8") as f:
            cab, _, corpo = f.read().partition("\n")
        p = cab.split("|")
        if len(p) >= 3 and p[0] == "#LIDO" and p[2].strip().rstrip("/") == url.rstrip("/"):
            dias = (datetime.date.fromisoformat(hoje_iso()) - datetime.date.fromisoformat(p[1])).days
            if dias <= MAX_DIAS_CHROME:
                return corpo
            print(f"  ! cópia do Chrome de {url} tem {dias} dias: reler a página no Chrome.")
    return ""


_LIDAS = {}       # endereço -> texto (cada página é lida uma só vez por rodada)
_SITES_FORA = {}  # site -> nome do erro (depois da primeira falha, não se volta a tentar esse site na rodada)


def ler_fontes(urls):
    """01/01/2027: a rodada estourava os 10 minutos porque cada unidade voltava a esperar 30 s por sites que não
    respondem ao GitHub (as 16 escolas do DF, lidas pela cópia do Chrome). Agora cada página é lida uma vez e um site
    que falhou não é tentado de novo na mesma rodada."""
    textos, falhas = [], []
    for u in urls:
        # a cópia do Chrome vale também quando a página abre no GitHub mas vem sem o conteúdo (portal do IFSC)
        copia = copia_do_chrome(u)
        if copia:
            textos.append(copia)
        site = (re.match(r"https?://([^/:?#]+)", u) or [None, u])[1].lower()
        try:
            if u not in _LIDAS:
                if site in _SITES_FORA:
                    raise RuntimeError(_SITES_FORA[site])
                _LIDAS[u] = texto_de_html(baixar(u, timeout=20))
            textos.append(_LIDAS[u])
        except Exception as e:  # noqa: BLE001
            nome = str(e) if isinstance(e, RuntimeError) and site in _SITES_FORA else type(e).__name__
            if type(e).__name__ != "HTTPError":  # um 404 ou 403 é resposta do site: as outras páginas dele ainda se tentam
                _SITES_FORA.setdefault(site, nome)
            if not copia:
                falhas.append(f"{u} ({nome})")
    return textos, falhas


def main():
    base = Base()
    cfg = carregar_config(base)
    if ABA not in base.abas():
        print("Sem separador Organizações.")
        return 0
    limite_falhas = int(numero(cfg.get("falhas_link_para_rever"), 3))
    hoje = hoje_iso()
    alteracoes, historico = [], []
    contagem = {"verificadas": 0, "sem_fonte": 0, "fonte_falhou": 0, "a_rever": 0}

    linhas = [r for r in base.tabela(ABA) if (r.get("Estado") or "") != "Oculto" and r.get("ID")]
    for r in linhas[:MAX_POR_EXECUCAO]:
        urls = fontes(r)
        if not urls:
            contagem["sem_fonte"] += 1
            if r.get("Estado") in ("Novo", "Publicado"):
                alteracoes.append((r["_linha"], {"Mudança a rever": "TRUE",
                                                 "O que falta confirmar": "Sem fonte oficial indicada."}))
            continue
        textos, falhas = ler_fontes(urls)
        campos = {"Última verificação": hoje}
        if not textos:
            n = int(numero(r.get("Falhas seguidas da fonte"), 0)) + 1
            campos["Falhas seguidas da fonte"] = n
            contagem["fonte_falhou"] += 1
            if n >= limite_falhas:
                campos["Mudança a rever"] = "TRUE"
                campos["O que falta confirmar"] = f"A fonte não abre há {n} verificações seguidas: {'; '.join(falhas)}."
                historico.append(registo(r, "Página", "fonte não abre", campos["O que falta confirmar"]))
            alteracoes.append((r["_linha"], campos))
            print(f"  ✗ {r.get('Nome')}: fonte não abriu ({n}/{limite_falhas})")
            continue
        contagem["verificadas"] += 1
        campos["Falhas seguidas da fonte"] = 0

        antes = {c.strip() for c in (r.get("Campos comprovados") or "").split(",") if c.strip()}
        provados, nao, excertos = [], [], []
        for nome, coluna, tipo in CAMPOS:
            v = (r.get(coluna) or "").strip()
            if not v:
                continue
            if valor_na_fonte(v, textos, tipo):
                provados.append(nome)
                if tipo == "texto":
                    ex = next((trecho(v, t) for t in textos if trecho(v, t)), "")
                    if ex:
                        excertos.append(ex)
            else:
                nao.append(nome)
        sumiram = sorted(antes & set(nao))
        motivos = []
        if sumiram:
            motivos.append("Deixou de aparecer na página: " + ", ".join(sumiram) + ". A página pode ter mudado.")
        if nao and not sumiram:
            motivos.append("Não confirmado na página: " + ", ".join(nao) + ".")
        if falhas:
            motivos.append("Uma das fontes não abriu: " + "; ".join(falhas) + ".")

        campos["Campos comprovados"] = ", ".join(provados)
        if excertos:
            campos["Evidência"] = " | ".join(excertos)[:900]
        if motivos:
            campos["Mudança a rever"] = "TRUE"
            # mantém as notas que uma pessoa escreveu e acrescenta o motivo novo
            anterior = (r.get("O que falta confirmar") or "").strip()
            novo = " ".join(motivos)
            campos["O que falta confirmar"] = novo if not anterior or novo in anterior else f"{novo} {anterior}"[:900]
            contagem["a_rever"] += 1
        # Publicar sozinha: unidade Nova, sem aviso por resolver, com a morada comprovada na página oficial e
        # sem dados que tenham desaparecido. No site só saem os campos comprovados.
        if (r.get("Estado") == "Novo" and not sim(r.get("Mudança a rever")) and not (r.get("Revisto por pessoa") or "").strip()
                and "morada" in provados and not sumiram and not falhas):
            campos["Estado"] = "Publicado"
            historico.append({**registo(r, "Auditoria", "Publicado", "Publicada automaticamente: comprovado na página oficial: "
                                        + ", ".join(provados) + "."), "Estado depois": "Publicado"})
        if sumiram or set(provados) != antes:
            historico.append(registo(r, "Página", "a rever" if motivos else "ok",
                                     " ".join(motivos) or "Campos comprovados: " + ", ".join(provados)))
        alteracoes.append((r["_linha"], campos))
        print(f"  {'!' if motivos else '✓'} {r.get('Nome')}: {', '.join(provados) or 'nada comprovado'}"
              + (f" | {' '.join(motivos)}" if motivos else ""))

    base.atualizar(ABA, alteracoes)
    if historico and HISTORICO in base.abas():
        base.acrescentar(HISTORICO, historico)
    base.guardar()
    print(f"\nResumo: {contagem}")
    return 0


def registo(r, tipo, resultado, notas):
    import datetime
    return {"Data e hora": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "ID do curso": r.get("ID", ""), "Título": r.get("Nome", ""), "Tipo de verificação": tipo,
            "Resultado": resultado,
            "Estado antes": r.get("Estado", ""), "Estado depois": r.get("Estado", ""), "Notas": notas[:500]}


if __name__ == "__main__":
    sys.exit(main())
