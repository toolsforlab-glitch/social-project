"""Trilhas on-line gratuitas do TIC em Trilhas (MCTI Futuro, coordenação da Softex), sem Claude (19/12/2026).

Pista da tarefa 8 (posts do LinkedIn, 18/12/2026), conferida na página oficial e aprovada pelo responsável: entram todas
as trilhas ativas, também as intermediárias, avançadas e para especialistas, porque o conhecimento prévio é só
autodeclarado (regra I4: a inscrição pede o e-mail e dá acesso automático; os pré-requisitos são orientação).

Fonte: o site https://ticemtrilhas.org.br é montado no navegador, mas lê uma lista pública em JSON:
  https://backend.ticemtrilhas.org.br/portal-tic/area                        → áreas (alias)
  https://backend.ticemtrilhas.org.br/portal-tic/area/byAlias/<alias>/trails → trilhas da área
Cada trilha tem página própria em https://ticemtrilhas.org.br/trail/<alias da trilha>.

Regras:
- gratuidade e certificado: a frase «O acesso a todos os módulos, o acompanhamento para as atividades e os certificados
  são gratuitos.», que o site guarda num dos ficheiros JavaScript (procurada por código a cada leitura, em todos os
  ficheiros .js que a página inicial e o «runtime» indicam). Sem a frase, nada novo entra e abre-se uma pendência;
- inscrição sob demanda («Matricule-se em quantos cursos quiser…»): Aberto enquanto a trilha estiver ativa na lista;
  fora da lista ou inativa → Encerrado;
- pré-requisitos copiados para «Requisitos», um por linha, com as palavras da página; nível intermediário ou acima
  ganha um aviso no cartão;
- acessibilidade (Libras, legendas): a frase do campo da página, como prova «acessibilidade».
"""
import hashlib
import json
import re
import sys

from base import VERIFICACAO_INICIAL, Base, carregar_config, registar_pendencia
from comum import baixar
from turmas import hoje_ceara

SITE = "https://ticemtrilhas.org.br"
API = "https://backend.ticemtrilhas.org.br/portal-tic"
ENTIDADE = "TIC em Trilhas (Programa MCTI Futuro, coordenação da Softex)"
ORIGEM = "tic_trilhas"
FRASE_GRATIS = ("O acesso a todos os módulos, o acompanhamento para as atividades e os certificados são gratuitos.")
FRASE_SOB_DEMANDA = "Matricule-se em quantos cursos quiser e explore novas áreas de conhecimento sem restrições!"
NIVEIS_AVISO = {"intermediário": "Nível intermediário", "avançado": "Nível avançado", "especialista": "Nível especialista"}


def json_de(url):
    return json.loads(baixar(url, timeout=60).decode("utf-8", "replace"))


def sem_escapes(js):
    """Os ficheiros JavaScript guardam os acentos como \\xe3 ou \\u00e3."""
    js = re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), js)
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), js)


def frases_do_site():
    """Procura as frases de gratuidade e de inscrição livre nos ficheiros .js do site (o texto não está no HTML)."""
    html = baixar(SITE + "/", timeout=60).decode("utf-8", "replace")
    scripts = re.findall(r'src="([^"]+\.js)"', html)
    textos = []
    for s in scripts:
        textos.append(sem_escapes(baixar(f"{SITE}/{s.lstrip('/')}", timeout=60).decode("utf-8", "replace")))
    # os pedaços carregados depois (ex.: 554.02178cc072e700ac.js): o «runtime» diz o código, num mapa
    # {554:"…"} ou numa só regra e=>e+".…js"; os números vêm das chamadas .e(554) dos outros ficheiros
    runtime = next((t for s, t in zip(scripts, textos) if "runtime" in s), "")
    pedacos = set(re.findall(r'(\d+):"([0-9a-f]{16})"', runtime))
    unico = re.search(r'\+"\.([0-9a-f]{16})\.js"', runtime)
    if unico:
        for num in set(re.findall(r"\.e\((\d+)\)", " ".join(textos))):
            pedacos.add((num, unico.group(1)))
    for num, cod in sorted(pedacos):
        try:
            textos.append(sem_escapes(baixar(f"{SITE}/{num}.{cod}.js", timeout=60).decode("utf-8", "replace")))
        except Exception:  # noqa: BLE001
            pass
    tudo = " ".join(textos)
    return FRASE_GRATIS in tudo, FRASE_SOB_DEMANDA in tudo


def ler_trilhas():
    areas = json_de(API + "/area")
    trilhas = {}
    for a in areas:
        for t in json_de(f"{API}/area/byAlias/{a['alias']}/trails") or []:
            t.setdefault("_area", a.get("name", ""))
            trilhas.setdefault(t["id"], t)
    return areas, list(trilhas.values())


def lista(v):
    if isinstance(v, list):
        return [re.sub(r"\s+", " ", str(x)).strip(" ;") for x in v if str(x).strip()]
    return [re.sub(r"\s+", " ", str(v)).strip()] if v else []


def limpar(s):
    return re.sub(r"\s+", " ", re.sub(r"<br\s*/?>|<[^>]+>", " ", s or "")).strip()


def id_linha(t):
    return "C-" + hashlib.sha1(f"tic_trilhas|{t['id']}".encode()).hexdigest()[:8]


def necessidades(t):
    ids = ["tecnologia"]
    if re.search(r"carreira|sucesso profissional|autogest|habilidades humanas|storytelling|pitch", t.get("name", ""), re.I):
        ids.append("mudar")
    if re.search(r"modelos? de neg[óo]cio|ideias e oportunidades", t.get("name", ""), re.I):
        ids.append("negocio")
    return ", ".join(ids)


def linha_nova(t, hoje):
    link = f"{SITE}/trail/{t['alias']}"
    pre = lista(t.get("prerequisite"))
    nivel = (t.get("level") or "").strip()
    horas = t.get("duration") or ""
    acess = limpar(t.get("accessible") or "").lstrip("- ")
    descricao = limpar(t.get("description") or "")
    aviso = ""
    if nivel.lower() in NIVEIS_AVISO:
        aviso = (f"{NIVEIS_AVISO[nivel.lower()]}: a página recomenda conhecimentos prévios (veja os requisitos). "
                 "Não há prova: quem se inscreve declara que tem esse conhecimento.")
    ev = [f"gratuito: «{FRASE_GRATIS}» ({SITE}/; texto do site oficial, conferido por código a cada leitura)",
          f"certificado: «{FRASE_GRATIS}» ({SITE}/)",
          f"situação: «{FRASE_SOB_DEMANDA}» ({SITE}/; inscrição sob demanda, acesso por e-mail, sem seleção)",
          f"página da trilha: «{horas}h para conclusão», «Nível {nivel}» ({link})"]
    if pre:
        ev.append(f"requisitos: «{' '.join(pre)[:300]}» ({link})")
    if acess:
        ev.append(f"acessibilidade: «{acess[:150]}» ({link})")
    return {
        "ID": id_linha(t), "Estado": "Publicado", "Título": limpar(t.get("name"))[:200], "Entidade": ENTIDADE,
        "Link": link, "Local": "online", "Modalidade": "online", "País": "BR", "Região": "", "Cidade": "",
        "Descrição": descricao[:600], "Origem da descrição": "Texto da página" if descricao else "",
        "Necessidades": necessidades(t), "Perfis": "todos", "Condição de acesso": "",
        "Requisitos": "\n".join(pre)[:500], "Certificado": "gratuito",
        "Inscrições até": "", "Início": "", "Duração": f"{horas} horas" if horas else "",
        "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": ORIGEM,
        "Notas": (f"TIC em Trilhas, área {t.get('_area', '')}; nível {nivel}; {t.get('numberOfModules', '')} módulos. "
                  "Lista pública do site (tic_trilhas.py). Pista da tarefa 8 (LinkedIn, 18/12/2026), aprovada pelo responsável "
                  "a 19/12/2026 com todas as trilhas, porque o conhecimento prévio é autodeclarado."),
        "Como me inscrever": ("1. Abra a página da trilha e clique em «Inscreva-se».\n"
                              "2. Informe o seu e-mail e preencha o formulário.\n"
                              "3. Você recebe o acesso por e-mail e estuda no Portal do Aluno, no seu ritmo.\n"
                              "4. Ao concluir todos os módulos, recebe o certificado com a carga horária total."),
        **VERIFICACAO_INICIAL,
        "Nota da verificação": f"{hoje}: publicado automaticamente: trilha ativa na lista oficial do TIC em Trilhas, "
                               "com a frase de gratuidade do site conferida por código.",
        "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE", "Evidência": " | ".join(ev)[:1500],
        "Campos comprovados": ", ".join(x for x in ["gratuito", "certificado", "situação", "requisitos" if pre else "",
                                                    "acessibilidade" if acess else ""] if x),
        "Página do curso": link, "Precisa de internet": "sim",
        "Destino do link": "curso | conta: cadastro no TIC em Trilhas", "Aviso no site": aviso,
    }


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    try:
        gratis, sob_demanda = frases_do_site()
        areas, trilhas = ler_trilhas()
        if len(trilhas) < 20:
            raise ValueError(f"só {len(trilhas)} trilhas na lista")
    except Exception as e:  # noqa: BLE001
        print(f"TIC em Trilhas: a lista não foi lida ({type(e).__name__}: {e}). Nada alterado.")
        registar_pendencia(base, f"TIC em Trilhas: a lista pública de trilhas não foi lida ({type(e).__name__}).",
                           "Se o site abre e se a lista mudou de endereço.", SITE, origem="tic_trilhas.py")
        return 0
    ativas = {id_linha(t): t for t in trilhas if t.get("active") is not False and t.get("alias")}
    print(f"TIC em Trilhas: {len(areas)} áreas, {len(trilhas)} trilhas, {len(ativas)} ativas; "
          f"frase de gratuidade {'achada' if gratis else 'NÃO achada'}; inscrição livre {'achada' if sob_demanda else 'NÃO achada'}.")
    if not gratis or not sob_demanda:
        registar_pendencia(base, "TIC em Trilhas: a frase de gratuidade ou a de inscrição livre não foi achada no site; "
                                 "nada novo entrou.", "Se o site ainda diz que trilhas e certificados são gratuitos.",
                           SITE, origem="tic_trilhas.py")
    linhas = base.tabela("Cursos")
    por_id = {r.get("ID"): r for r in linhas}
    alteracoes, novos = [], []
    for r in linhas:
        if r.get("Origem") != ORIGEM or r.get("Estado") == "Oculto" or (r.get("Revisto por pessoa") or "").strip():
            continue
        situacao = "Aberto" if r.get("ID") in ativas else "Encerrado"
        mud = {"Última verificação": hoje}
        if situacao != r.get("Situação das inscrições"):
            mud["Situação das inscrições"] = situacao
            print(f"  = {r.get('Título', '')[:60]} | {situacao}")
        alteracoes.append((r["_linha"], mud))
    if gratis and sob_demanda:
        for k, t in ativas.items():
            if k in por_id:
                continue
            novos.append(linha_nova(t, hoje))
            print(f"  + {t.get('name', '')[:60]} | {t.get('level')} | {t.get('duration')}h")
    base.atualizar("Cursos", alteracoes)
    if novos:
        base.acrescentar("Cursos", novos)
    base.guardar()
    print(f"\nTIC em Trilhas: {len(novos)} trilhas novas publicadas, {len(alteracoes)} conferidas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
