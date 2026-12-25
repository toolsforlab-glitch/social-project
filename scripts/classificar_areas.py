"""Área profissional de cada curso pelos eixos do MEC (regra M37, decisão do responsável, 24/12/2026).

Grava na aba Cursos quatro colunas, criadas se faltarem:
- «Eixo»: um dos 12 eixos tecnológicos do Catálogo Nacional de Cursos Técnicos (sem o Militar), ou vazio quando o
  curso não é formação profissional (matérias da escola, direitos, idiomas, EJA, dinheiro e vida pessoal: esses
  ficam nos temas de sempre do site).
- «Área tecnológica»: uma das áreas tecnológicas do catálogo dentro do eixo (atualização de 2024), ou vazio quando
  nenhuma serve (Produção Alimentícia e Segurança não têm áreas no catálogo).
- «Assunto»: o nome popular da área no site (por exemplo, «Beleza e estética»), de uma lista fechada; cada assunto
  pertence a um só eixo. É ele que dá nome às páginas de área.
- «Degrau»: sai do código, não do Claude: «Curso técnico» (nome de curso técnico ou «curso técnico» na descrição),
  «Qualificação profissional» (160 horas ou mais, o mínimo do Guia de Cursos FIC do MEC), «Para começar ou
  aperfeiçoar» (menos de 160 horas) ou «Duração não informada».
- «Área: como saiu»: «página» (a descrição diz o eixo), «Claude» ou «dúvida», com a data.

O Claude (modelo_cursos) só escolhe nas listas fechadas; o código confere cada resposta e deixa em branco o que não
estiver nelas. Linhas com «Revisto por pessoa» e linhas que já têm Eixo ou Assunto não são tocadas (para refazer
uma, apagar o Assunto). Cursos Ocultos ou arquivados ficam de fora.

TAREFAS=duvidas (pedido do responsável, 24/12/2026): segunda passada só nos cursos em dúvida, com o modelo de
auditoria (Sonnet). Grava a nova escolha («Claude Sonnet» ou, se continuar em dúvida, «dúvida (Sonnet)») e guarda a
escolha anterior em estado/areas_duvidas.json, para a auditoria do ChatGPT comparar.

TAREFAS=segundo (decisão do responsável, 24/12/2026: «quando os cursos possuem temas compostos […] é mais para ser
um guia, uma ajuda ao estudante»): uma passada em todos os cursos profissionais já classificados que (1) pode trocar o
assunto só para «Jardinagem e paisagismo» ou «Cuidados com animais», os dois assuntos novos, e (2) grava, na coluna
«Assunto também», um segundo assunto quando o curso serve claramente a duas áreas. O curso aparece nas páginas dos
dois assuntos; o eixo continua o do assunto principal. «—» quer dizer que o curso foi visto e não tem segundo assunto.

TAREFAS=corrigir: grava as correções escritas à mão em estado/areas_correcoes.json ({"correcoes": [{"id", "campos"}]}),
conferidas contra as listas (assunto e assunto também da lista; eixo e área do assunto).

TAREFAS=aplicar_chatgpt (auditoria do ChatGPT de 24/12/2026, decisão do responsável): lê estado/areas_chatgpt.json e
grava as escolhas conferidas contra as listas: nas dúvidas, certeza alta ou média vira «ChatGPT»; certeza baixa fica
«dúvida (ChatGPT, certeza baixa)» com a escolha dele, para abrir a página do curso. Da amostra, só as mudanças de
certeza alta. Na mesma rodada, o Degrau de todos os cursos classificados é recalculado pela regra do código.

ENSAIO_PLANILHA=1: classifica uma amostra de 80 cursos variados, grava o resultado em estado/areas_amostra.json e
não mexe na planilha.
"""
import concurrent.futures
import datetime
import json
import os
import random
import re
import sys

from base import Base, registar_pendencia
from comum import claude, config, extrair_json, gravar_json

EIXOS = {
    "Ambiente e Saúde": ["Gestão e Promoção da Saúde e Bem-Estar", "Proteção e Reabilitação de Ecossistemas"],
    "Controle e Processos Industriais": ["Eletrônica e Automação", "Manutenção e Operação", "Metalmecânica",
                                         "Sistemas de Energia"],
    "Desenvolvimento Educacional e Social": ["Gestão Educacional", "Intervenção Social",
                                             "Tecnologia, Inovação e Práticas Laboratoriais"],
    "Gestão e Negócios": ["Comercial", "Gerencial", "Operações Financeiras"],
    "Informação e Comunicação": ["Desenvolvimento de Sistemas", "Infraestrutura de Informação e Comunicação"],
    "Infraestrutura": ["Construção de Obras", "Mensuração Espacial e Volumétrica", "Operações de Transporte"],
    "Produção Alimentícia": [],
    "Produção Cultural e Design": ["Comunicação Midiática", "Design", "Manifestações Artísticas"],
    "Produção Industrial": ["Manufatura", "Materiais", "Química", "Têxtil e Vestuário"],
    "Recursos Naturais": ["Mineração e Extração", "Pesca e Aquicultura", "Produção Agrícola e Pecuária", "Silvicultura"],
    "Segurança": [],
    "Turismo, Hospitalidade e Lazer": ["Acolhimento e Hospedagem", "Apoio técnico a eventos", "Atividades Turísticas",
                                       "Recreação e Sociabilidade", "Serviços de Gastronomia"],
}
# assunto do site -> (eixo, o que entra)
ASSUNTOS = {
    "Beleza e estética": ("Ambiente e Saúde", "cabeleireiro, barbeiro, manicure, maquiagem, depilação, estética, massagem, podologia"),
    "Saúde e cuidado de pessoas": ("Ambiente e Saúde", "cuidador de idosos ou de crianças, primeiros socorros, agente de saúde, farmácia, enfermagem, saúde mental, práticas integrativas (auriculoterapia, reiki)"),
    "Meio ambiente": ("Ambiente e Saúde", "reciclagem, gestão de resíduos, educação ambiental, saneamento"),
    "Eletricidade e energia": ("Controle e Processos Industriais", "eletricista, instalações elétricas, energia solar, NR-10"),
    "Mecânica e manutenção": ("Controle e Processos Industriais", "mecânica de carros e motos, refrigeração e ar-condicionado, solda, usinagem, manutenção de máquinas"),
    "Eletrônica e automação": ("Controle e Processos Industriais", "eletrônica, automação, robótica, CLP, mecatrônica"),
    "Educação e trabalho social": ("Desenvolvimento Educacional e Social", "monitor, auxiliar de sala, mediação, trabalho social, Libras para o trabalho de intérprete"),
    "Administração e escritório": ("Gestão e Negócios", "assistente administrativo, recepção, secretariado, gestão, liderança, qualidade"),
    "Vendas, atendimento e comércio": ("Gestão e Negócios", "vendas, atendimento ao cliente, operador de caixa, comércio, marketing de vendas"),
    "Empreendedorismo e pequenos negócios": ("Gestão e Negócios", "abrir negócio, MEI, gestão de pequeno negócio, preço, fluxo de caixa do negócio"),
    "Finanças, contabilidade e crédito": ("Gestão e Negócios", "contabilidade, departamento pessoal, finanças de empresas, crédito, seguros"),
    "Logística e estoque": ("Gestão e Negócios", "logística, almoxarifado, estoque, compras, armazém (área Gerencial)"),
    "Recursos humanos": ("Gestão e Negócios", "recrutamento, rotinas de pessoal, gestão de pessoas"),
    "Informática básica e escritório digital": ("Informação e Comunicação", "informática básica, Windows, Word, Excel, internet, celular, ferramentas de escritório"),
    "Programação, dados e sistemas": ("Informação e Comunicação", "programação, desenvolvimento de sistemas e sites, dados, inteligência artificial, jogos"),
    "Redes, suporte e manutenção de computadores": ("Informação e Comunicação", "redes, suporte técnico, montagem e manutenção de computadores, segurança da informação"),
    "Construção civil e reformas": ("Infraestrutura", "pedreiro, pintor, encanador, azulejista, carpinteiro de obra, desenho de obras, topografia"),
    "Transporte e condução": ("Infraestrutura", "motorista, operador de máquinas pesadas, empilhadeira, transporte de cargas e de pessoas"),
    "Panificação, confeitaria e alimentos": ("Produção Alimentícia", "padeiro, confeiteiro, salgados, doces, processamento e conservação de alimentos"),
    "Artesanato": ("Produção Cultural e Design", "crochê, tricô, bordado, macramê, bijuterias, artesanato em geral"),
    "Design, fotografia e comunicação": ("Produção Cultural e Design", "design gráfico, fotografia, vídeo, edição, redes sociais e marketing digital como comunicação, produção de conteúdo"),
    "Música, artes e cultura": ("Produção Cultural e Design", "música, teatro, dança, artes visuais, produção cultural"),
    "Costura e moda": ("Produção Industrial", "costura, corte e costura, modelagem, conserto de roupas, moda"),
    "Indústria e produção": ("Produção Industrial", "operador de produção, química, plásticos, marcenaria e móveis, materiais"),
    "Jardinagem e paisagismo": ("Infraestrutura", "jardineiro, jardinagem, plantas ornamentais, jardins verticais, paisagismo (horta, pomar e plantas medicinais ficam em Agricultura e pecuária)"),
    "Cuidados com animais": ("Recursos Naturais", "banho e tosa, pet shop, adestramento de cães, cuidados com cães e gatos, técnico em veterinária (animais de criação, como bois, cavalos, ovelhas e abelhas, ficam em Agricultura e pecuária)"),
    "Agricultura e pecuária": ("Recursos Naturais", "agricultura, horta, pecuária, apicultura, agroindústria rural, florestas"),
    "Pesca e aquicultura": ("Recursos Naturais", "pesca, criação de peixes, aquicultura"),
    "Mineração": ("Recursos Naturais", "mineração, operação de mina, extração, garimpo legal, petróleo e gás"),
    "Segurança do trabalho e vigilância": ("Segurança", "segurança do trabalho, normas regulamentadoras (NR), brigada de incêndio, vigilante, bombeiro civil"),
    "Cozinha, gastronomia e bar": ("Turismo, Hospitalidade e Lazer", "cozinheiro, auxiliar de cozinha, garçom, barista, bartender, churrasco"),
    "Turismo, hotelaria e eventos": ("Turismo, Hospitalidade e Lazer", "turismo, guia, hotelaria, camareira, recepção de hotel, eventos, lazer e recreação"),
}
FORA = "Não é formação profissional"
COLUNAS = ["Eixo", "Área tecnológica", "Assunto", "Degrau", "Área: como saiu"]
LOTE = 40

SISTEMA = """Você classifica cursos gratuitos de um site brasileiro de cursos para pessoas em situação de \
vulnerabilidade, pela organização dos cursos profissionais do MEC (eixos tecnológicos e áreas tecnológicas do \
Catálogo Nacional de Cursos Técnicos). Escolha SEMPRE nas listas dadas, com os nomes exatamente como estão escritos. \
Não invente categorias."""

PEDIDO = """Para cada curso, escolha:
1. "assunto": um da lista abaixo, pelo que o curso ensina para o trabalho. Use "{fora}" quando o curso não prepara \
para uma ocupação: matérias da escola e cultura geral (história, filosofia, matemática, pré-Enem, pré-vestibular), \
direitos e cidadania, idiomas e Libras para a vida, EJA e supletivo, finanças pessoais e vida pessoal, \
desenvolvimento pessoal sem ocupação.
2. "area": a área tecnológica, dentro do eixo do assunto escolhido, que melhor serve; "" se nenhuma serve ou se o \
eixo não tem áreas.
3. "pagina": true só se a descrição disser com todas as letras o eixo tecnológico do curso.
4. "duvida": true se o curso puder caber, com o mesmo peso, em dois assuntos de eixos diferentes.

Assuntos (assunto: eixo; o que entra):
{assuntos}

Áreas tecnológicas por eixo:
{areas}

Cursos:
{cursos}

Responda só com JSON entre <json></json>: [{{"id": "...", "assunto": "...", "area": "...", "pagina": false, "duvida": false}}]"""

TECNICO = re.compile(r"^\s*(curso\s+)?t[ée]cnico\s+(em|de)\b|\bcurso\s+t[ée]cnico\b|\bt[ée]cnico\s+de\s+n[íi]vel\s+m[ée]dio\b"
                     r"|\bt[ée]cnico\s+(integrado|concomitante|subsequente)\b|\bhabilita[çc][ãa]o\s+t[ée]cnica\b"
                     r"|\bensino\s+m[ée]dio\s+t[ée]cnico\b|\bt[ée]cnico\b.*\bintegrado\s+ao\s+ensino\s+m[ée]dio\b", re.I)
NAO_TECNICO = re.compile(r"\bt[ée]cnicas?\b", re.I)


def horas(duracao):
    """Horas da coluna Duração («60 horas», «10 horas-aula», «1h30»), ou None."""
    d = (duracao or "").lower().replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:h\b|horas?|hrs?)", d)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def degrau(r):
    titulo, desc = r.get("Título") or "", r.get("Descrição") or ""
    if TECNICO.search(titulo) or re.search(r"\bcurso\s+t[ée]cnico\b|\bt[ée]cnico\s+de\s+n[íi]vel\s+m[ée]dio\b|"
                                           r"\bt[ée]cnico\s+(integrado|concomitante|subsequente)\b", desc, re.I):
        return "Curso técnico"
    h = horas(r.get("Duração"))
    if h is None:
        return "Duração não informada"
    return "Qualificação profissional" if h >= 160 else "Para começar ou aperfeiçoar"


def texto_curso(r):
    desc = re.sub(r"\s+", " ", r.get("Descrição") or "")[:280]
    return json.dumps({"id": r["ID"], "titulo": r.get("Título", ""), "instituicao": (r.get("Entidade") or "")[:80],
                       "descricao": desc, "duracao": r.get("Duração", "")}, ensure_ascii=False)


def classificar_lote(lote, modelo):
    assuntos = "\n".join(f"- {a}: {e}; {o}" for a, (e, o) in ASSUNTOS.items()) + f"\n- {FORA}: (nenhum eixo)"
    areas = "\n".join(f"- {e}: {', '.join(a) if a else '(nenhuma)'}" for e, a in EIXOS.items())
    pedido = PEDIDO.format(fora=FORA, assuntos=assuntos, areas=areas, cursos="\n".join(texto_curso(r) for r in lote))
    texto, uso = claude(modelo, SISTEMA, pedido, max_tokens=6000, pensar=False)
    try:
        resposta = extrair_json(texto) or []
    except Exception:  # noqa: BLE001
        resposta = []
    return {str(x.get("id")): x for x in resposta if isinstance(x, dict)}, uso


def conferir(r, x, hoje, quem="Claude"):
    """Valores a gravar, conferidos contra as listas fechadas."""
    assunto = str((x or {}).get("assunto") or "").strip()
    area = str((x or {}).get("area") or "").strip()
    if assunto == FORA:
        return {"Eixo": "", "Área tecnológica": "", "Assunto": FORA, "Degrau": "", "Área: como saiu": f"{quem}, {hoje}"}
    if assunto not in ASSUNTOS:
        return {"Área: como saiu": f"dúvida{' (Sonnet)' if quem != 'Claude' else ''} ({assunto[:40] or 'sem resposta'}), {hoje}"}
    eixo = ASSUNTOS[assunto][0]
    if area not in EIXOS[eixo]:
        area = ""
    como = "página" if (x or {}).get("pagina") is True else quem
    if (x or {}).get("duvida") is True:
        como = "dúvida" + (" (Sonnet)" if quem != "Claude" else "")
    return {"Eixo": eixo, "Área tecnológica": area, "Assunto": assunto, "Degrau": degrau(r),
            "Área: como saiu": f"{como}, {hoje}"}


def garantir_colunas(base):
    cab = base.cabecalho("Cursos")
    faltam = [c for c in COLUNAS if c not in cab]
    if not faltam or base.local:
        if base.local:
            base.dados["Cursos"][0].extend(faltam)
        return
    folha = base.folha.worksheet("Cursos")
    if folha.col_count < len(cab) + len(faltam):
        folha.add_cols(len(cab) + len(faltam) - folha.col_count)
    from base import letra
    folha.update(range_name=f"{letra(len(cab))}1", values=[faltam], value_input_option="RAW")
    base._cache.pop("Cursos", None)


def aplicar_chatgpt(base, hoje, ensaio):
    from comum import ler_json
    dados = ler_json("estado/areas_chatgpt.json", {}).get("decisoes", [])
    linhas = base.tabela("Cursos")
    por_id = {r.get("ID"): r for r in linhas if r.get("ID")}
    alteracoes, contagem = {}, {}
    for d in dados:
        r = por_id.get(d.get("id"))
        if not r or (r.get("Revisto por pessoa") or "").strip():
            continue
        assunto = d.get("assunto") or (r.get("Assunto") if d.get("so_area") else "")
        area = d.get("area") or ""
        if assunto == FORA:
            campos = {"Eixo": "", "Área tecnológica": "", "Assunto": FORA, "Degrau": ""}
        elif assunto in ASSUNTOS:
            eixo = ASSUNTOS[assunto][0]
            campos = {"Eixo": eixo, "Área tecnológica": area if area in EIXOS[eixo] else "", "Assunto": assunto,
                      "Degrau": degrau(r)}
        else:
            contagem["recusada (fora da lista)"] = contagem.get("recusada (fora da lista)", 0) + 1
            continue
        baixa = d.get("certeza") == "baixa"
        campos["Área: como saiu"] = (f"dúvida (ChatGPT, certeza baixa), {hoje}" if baixa
                                     else f"ChatGPT ({d.get('certeza')}, {d.get('fonte')}), {hoje}")
        alteracoes[r["_linha"]] = campos
        chave = "baixa" if baixa else d.get("fonte")
        contagem[chave] = contagem.get(chave, 0) + 1
    # Degrau recalculado em todos os cursos já classificados (regra revista com a auditoria: técnico integrado,
    # concomitante ou subsequente e «habilitação técnica» contam como curso técnico)
    mudou_degrau = 0
    for r in linhas:
        if r["_linha"] in alteracoes or (r.get("Revisto por pessoa") or "").strip():
            continue
        a = (r.get("Assunto") or "").strip()
        if not a or a == FORA:
            continue
        novo = degrau(r)
        if novo != (r.get("Degrau") or "").strip():
            alteracoes[r["_linha"]] = {"Degrau": novo}
            mudou_degrau += 1
    contagem["degrau recalculado"] = mudou_degrau
    print("Aplicação da auditoria:", contagem)
    if not ensaio:
        base.atualizar("Cursos", sorted(alteracoes.items()))
        baixas = [d["id"] for d in dados if d.get("certeza") == "baixa"]
        if baixas:
            registar_pendencia(base, f"Áreas (M37): {len(baixas)} curso(s) com certeza baixa na auditoria do ChatGPT.",
                               "Abrir a página de cada um (lista em estado/areas_chatgpt.json, certeza «baixa») e "
                               "confirmar ou corrigir o Assunto; depois tirar a «dúvida» da coluna «Área: como saiu».",
                               "https://github.com/toolsforlab-glitch/social-project/blob/main/estado/areas_chatgpt.json",
                               origem="classificar_areas.py")


PEDIDO_SEGUNDO = """Cada curso já tem um assunto. Para cada um, responda:
1. "novo": só se o curso for de jardinagem ou paisagismo (não de horta, pomar ou plantas medicinais), escreva \
"Jardinagem e paisagismo"; só se for de cuidados com animais de estimação ou de técnico em veterinária (não de animais \
de criação, como bois, cavalos, ovelhas e abelhas), escreva "Cuidados com animais"; nos outros casos, "".
2. "tambem": outro assunto da lista, diferente do principal, quando o curso também serve claramente a quem procura \
esse outro assunto (exemplo: «Preço de venda para salões de beleza» = Empreendedorismo e pequenos negócios, e também \
Beleza e estética). Na dúvida, "".

Assuntos:
{assuntos}

Cursos:
{cursos}

Responda só com JSON entre <json></json>: [{{"id": "...", "novo": "", "tambem": ""}}]"""


def segundo_lote(lote, modelo):
    assuntos = "\n".join(f"- {a}: {o}" for a, (e, o) in ASSUNTOS.items())
    cursos = "\n".join(json.dumps({**json.loads(texto_curso(r)), "assunto": r.get("Assunto", "")}, ensure_ascii=False)
                       for r in lote)
    texto, uso = claude(modelo, SISTEMA, PEDIDO_SEGUNDO.format(assuntos=assuntos, cursos=cursos), max_tokens=5000,
                        pensar=False)
    try:
        resposta = extrair_json(texto) or []
    except Exception:  # noqa: BLE001
        resposta = []
    return {str(x.get("id")): x for x in resposta if isinstance(x, dict)}, uso


def segundo_assunto(base, cfg, hoje, ensaio):
    modelo = cfg.get("modelo_cursos", "claude-haiku-5-5")
    cab = base.cabecalho("Cursos")
    if "Assunto também" not in cab and not base.local and not ensaio:
        from base import letra
        folha = base.folha.worksheet("Cursos")
        if folha.col_count < len(cab) + 1:
            folha.add_cols(1)
        folha.update(range_name=f"{letra(len(cab))}1", values=[["Assunto também"]], value_input_option="RAW")
        base._cache.pop("Cursos", None)
    linhas = base.tabela("Cursos")
    alvo = [r for r in linhas if (r.get("Estado") or "").strip() in ("Publicado", "Novo")
            and not (r.get("Revisto por pessoa") or "").strip()
            and (r.get("Assunto") or "").strip() in ASSUNTOS and not (r.get("Assunto também") or "").strip()]
    if ensaio:
        random.seed(5)
        alvo = random.sample(alvo, min(120, len(alvo)))
    print(f"Segunda área: {len(alvo)} cursos")
    lotes = [alvo[i:i + LOTE] for i in range(0, len(alvo), LOTE)]
    respostas, custo = {}, 0.0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res, uso in ex.map(lambda l: segundo_lote(l, modelo), lotes):
            respostas.update(res)
            custo += float((uso or {}).get("custo_tokens", 0) or 0)
    alteracoes, contagem, exemplos = [], {"novo": 0, "tambem": 0}, []
    for r in alvo:
        x = respostas.get(r["ID"]) or {}
        atual = r.get("Assunto", "").strip()
        campos = {}
        novo = str(x.get("novo") or "").strip()
        if novo in ("Jardinagem e paisagismo", "Cuidados com animais") and novo != atual:
            eixo = ASSUNTOS[novo][0]
            campos.update({"Eixo": eixo, "Assunto": novo, "Área tecnológica": "",
                           "Área: como saiu": f"Claude (assunto novo), {hoje}"})
            campos["Assunto também"] = atual if atual != FORA else ""
            atual = novo
            contagem["novo"] += 1
        tambem = str(x.get("tambem") or "").strip()
        if not campos.get("Assunto também") and tambem in ASSUNTOS and tambem != atual:
            campos["Assunto também"] = tambem
        if campos.get("Assunto também"):
            contagem["tambem"] += 1
        elif x:
            campos["Assunto também"] = "—"  # visto, sem segundo assunto: não volta a ser perguntado
        if campos:
            alteracoes.append((r["_linha"], campos))
            exemplos.append({"id": r["ID"], "titulo": r.get("Título"), "assunto": atual, **campos})
    print(f"Custo estimado: US$ {custo:.3f}; {contagem}")
    for e in exemplos[:50]:
        print(f"  {e['id']} | {str(e['titulo'])[:55]} | {e['assunto']} | também: {e.get('Assunto também', '')}")
    gravar_json("estado/areas_segundo.json", {"data": hoje, "ensaio": ensaio, "contagem": contagem, "cursos": exemplos})
    if not ensaio:
        base.atualizar("Cursos", alteracoes)


def corrigir(base, ensaio):
    from comum import ler_json
    linhas = {r.get("ID"): r for r in base.tabela("Cursos") if r.get("ID")}
    alteracoes, recusadas = [], []
    for c in ler_json("estado/areas_correcoes.json", {}).get("correcoes", []):
        r, campos = linhas.get(c.get("id")), dict(c.get("campos") or {})
        a = campos.get("Assunto", (r or {}).get("Assunto", ""))
        ok = r and (a in ASSUNTOS or a == FORA) and campos.get("Assunto também", "") in list(ASSUNTOS) + [""]
        if ok and a in ASSUNTOS:
            campos["Eixo"] = ASSUNTOS[a][0]
            if campos.get("Área tecnológica") and campos["Área tecnológica"] not in EIXOS[campos["Eixo"]]:
                campos["Área tecnológica"] = ""
        if not ok:
            recusadas.append(c.get("id"))
            continue
        alteracoes.append((r["_linha"], campos))
    print(f"Correções: {len(alteracoes)} a gravar; recusadas: {recusadas}")
    if not ensaio:
        base.atualizar("Cursos", alteracoes)


def main():
    ensaio = bool(os.environ.get("ENSAIO_PLANILHA"))
    cfg = config()
    modelo = cfg.get("modelo_cursos", "claude-haiku-5-5")
    hoje = datetime.date.today().isoformat()
    base = Base()
    if (os.environ.get("TAREFAS") or "").strip() == "corrigir":
        return corrigir(base, ensaio)
    if (os.environ.get("TAREFAS") or "").strip() == "segundo":
        return segundo_assunto(base, cfg, hoje, ensaio)
    if (os.environ.get("TAREFAS") or "").strip() == "aplicar_chatgpt":
        return aplicar_chatgpt(base, hoje, ensaio)
    if not ensaio:
        garantir_colunas(base)
    linhas = base.tabela("Cursos")
    duvidas_modo = (os.environ.get("TAREFAS") or "").strip() == "duvidas"
    quem = "Claude"
    if duvidas_modo:
        modelo = cfg.get("modelo_auditoria", "claude-sonnet-5-5")
        quem = "Claude Sonnet"
        alvo = [r for r in linhas if (r.get("Estado") or "").strip() in ("Publicado", "Novo")
                and not (r.get("Revisto por pessoa") or "").strip()
                and (r.get("Área: como saiu") or "").startswith("dúvida") and "(Sonnet)" not in (r.get("Área: como saiu") or "")]
    else:
        alvo = [r for r in linhas if (r.get("Estado") or "").strip() in ("Publicado", "Novo")
                and not (r.get("Revisto por pessoa") or "").strip()
                and not (r.get("Assunto") or "").strip() and not (r.get("Eixo") or "").strip()]
    print(f"Cursos a classificar: {len(alvo)} (de {len(linhas)} linhas)")
    if ensaio:
        random.seed(24)
        alvo = random.sample(alvo, min(80, len(alvo)))
    lotes = [alvo[i:i + LOTE] for i in range(0, len(alvo), LOTE)]
    respostas, custo = {}, 0.0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res, uso in ex.map(lambda l: classificar_lote(l, modelo), lotes):
            respostas.update(res)
            custo += float((uso or {}).get("custo_tokens", 0) or 0)
    alteracoes, amostra, contagem = [], [], {}
    for r in alvo:
        campos = conferir(r, respostas.get(r["ID"]), hoje, quem)
        alteracoes.append((r["_linha"], campos))
        chave = campos.get("Assunto") or "(dúvida)"
        contagem[chave] = contagem.get(chave, 0) + 1
        amostra.append({"id": r["ID"], "titulo": r.get("Título"), "entidade": r.get("Entidade"),
                        "duracao": r.get("Duração"), "antes": {c: r.get(c, "") for c in COLUNAS}, **campos})
    print(f"Custo estimado: US$ {custo:.3f}")
    for k, v in sorted(contagem.items(), key=lambda kv: -kv[1]):
        print(f"  {v:5d}  {k}")
    duvidas = [a for a in amostra if str(a.get("Área: como saiu", "")).startswith("dúvida")]
    if ensaio:
        gravar_json("estado/areas_amostra.json", {"data": hoje, "contagem": contagem, "cursos": amostra})
        for a in amostra:
            print(f"  {a['id']} | {str(a['titulo'])[:60]} | {a.get('Assunto', '')} | {a.get('Área tecnológica', '')} | "
                  f"{a.get('Degrau', '')} | {a.get('Área: como saiu', '')}")
        print("Ensaio: nada gravado na planilha.")
        return
    base.atualizar("Cursos", alteracoes)
    if duvidas_modo:
        gravar_json("estado/areas_duvidas.json", {"data": hoje, "modelo": modelo, "revistos": len(alvo),
                                                   "continuam_em_duvida": len(duvidas), "cursos": amostra})
        print(f"Segunda passada: {len(alvo)} cursos; continuam em dúvida: {len(duvidas)}.")
        return
    gravar_json("estado/areas.json", {"data": hoje, "classificados": len(alvo), "contagem": contagem,
                                       "duvidas": [{"id": a["id"], "titulo": a["titulo"]} for a in duvidas][:400]})
    if duvidas:
        registar_pendencia(base, f"Áreas (M37): {len(duvidas)} curso(s) ficaram em dúvida na classificação por eixo.",
                           "Ver a lista em estado/areas.json e preencher Eixo, Área tecnológica e Assunto à mão, ou "
                           "confirmar a escolha do Claude (coluna «Área: como saiu»).",
                           "https://github.com/toolsforlab-glitch/social-project/blob/main/estado/areas.json",
                           origem="classificar_areas.py")
    print(f"Gravado: {len(alteracoes)} cursos; {len(duvidas)} em dúvida.")


if __name__ == "__main__":
    sys.exit(main())
