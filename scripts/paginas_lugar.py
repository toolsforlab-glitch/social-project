"""Páginas fixas por lugar, para buscadores e assistentes de IA (pedido do responsável, 29/11/2026).

A lista de cursos do site é desenhada no navegador pelo app.js, a partir de dados/cursos.json. O Google executa
JavaScript, mas os robôs dos assistentes de IA (ChatGPT, Claude, Perplexity) não: para eles a página de cursos parece
vazia. Estas páginas escrevem a lista no próprio HTML:

- uma página por estado com cursos presenciais abertos (cursos-gratuitos-<estado>.html);
- uma página por cidade com 3 ou mais cursos presenciais abertos (cursos-gratuitos-<cidade>-<uf>.html);
- uma página dos cursos on-line (cursos-gratuitos-online.html);
- um índice (cursos-por-lugar.html) e o sitemap.xml.

Só há página onde há cursos de verdade, e cada página mostra os cursos daquele lugar: páginas iguais com só o nome
da cidade trocado são o que o Google chama «doorway abuse». Uma cidade que fica com menos de 3 cursos perde a página
na construção seguinte (os ficheiros antigos são apagados antes de gravar os novos).
"""
import datetime
import hashlib
import html
import janela
import urllib.parse
import json
import os
import re
import unicodedata

import paginas_guias
import seo

MIN_CURSOS_CIDADE = 3
PREFIXO = "cursos-gratuitos-"
FICHEIRO_A_FECHAR = "inscricoes-terminando-esta-semana.html"
TODO_ESTADO = re.compile(r"^(todo o estado|todos os munic|em todo o|capital e interior|escolas .* capital)", re.I)
NOMES_COM_E = ["Pontes e Lacerda"]  # o mesmo que app.js: municípios com « e » no nome não se partem


_DO = {"Acre", "Amapá", "Amazonas", "Ceará", "Distrito Federal", "Espírito Santo", "Maranhão", "Mato Grosso",
       "Mato Grosso do Sul", "Pará", "Paraná", "Piauí", "Rio de Janeiro", "Rio Grande do Norte", "Rio Grande do Sul",
       "Tocantins"}
_DA = {"Bahia", "Paraíba"}


POR_PAGINA_ONLINE = 200


def em(estado):
    """«no Ceará», «na Bahia», «em São Paulo»."""
    return ("no " if estado in _DO else "na " if estado in _DA else "em ") + estado


def de(estado):
    """«do Ceará», «da Bahia», «de São Paulo»."""
    return ("do " if estado in _DO else "da " if estado in _DA else "de ") + estado


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def data_br(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


def turmas_atuais(c, hoje):
    """As turmas que o site mostra hoje (a mesma ideia de turmasAtuais em app.js, sem as que ainda vão abrir)."""
    out = []
    for t in c.get("turmas") or []:
        # «por abrir» só fica de fora enquanto a abertura não chegou (14/12/2026: a turma com abertura já passada está
        # aberta, e app.js/turmasAtuais mostra-a; antes ficava fora daqui e as contas da montagem davam menos)
        if t.get("por_abrir") and (not t.get("abertura") or str(t["abertura"])[:10] > hoje):
            continue
        if t.get("prazo") and t["prazo"] < hoje:
            continue
        if not t.get("prazo") and t.get("inicio") and t["inicio"] <= hoje:
            continue
        out.append(t)
    return out


def separar_cidades(lista):
    out = []
    for s in lista:
        s = str(s or "").strip()
        if not s or TODO_ESTADO.match(s):
            continue
        t = re.sub(r"\([^)]*\)", " ", s)
        for i, n in enumerate(NOMES_COM_E):
            t = t.replace(n, f"§{i}§")
        for x in re.split(r"\s*[,;/]\s*|\s+e\s+(?=[A-ZÁÂÃÉÊÍÓÔÕÚÇ])", t):
            x = re.sub(r"§(\d+)§", lambda m: NOMES_COM_E[int(m.group(1))], x)
            x = re.sub(r"\s+", " ", x)
            x = re.sub(r"^e\s+", "", x)
            x = re.sub(r"\s+e\s+outr[oa]s\b.*$", "", x, flags=re.I)
            x = x.strip().rstrip(". ").strip()
            if x and re.match(r"[A-ZÁÂÃÉÊÍÓÔÕÚÇ]", x) and not TODO_ESTADO.match(x) and x not in out:
                out.append(x)
    return out


def cidades_do_curso(c, hoje):
    if c.get("turmas"):
        brutas = [t.get("cidade") for t in turmas_atuais(c, hoje)]
    else:
        brutas = [c.get("cidade")] + [u.get("municipio") for u in c.get("onde_inscrever") or []]
    return separar_cidades(brutas)


def ofertas(c, hoje):
    """Oportunidades de um curso = cidades onde é oferecido (12/12/2026, decisão do responsável; ofertasAbertas em app.js).
    On-line conta 1; no Distrito Federal o município é um só (Brasília), por isso cada curso conta 1."""
    if c.get("modalidade") == "online" or c.get("local") == "BR-DF":
        return 1
    return max(1, len(cidades_do_curso(c, hoje)))


# Cidade da página que está a ser montada (página de cidade ou de área numa cidade); None nas outras. Com ela,
# prazo_do_curso mostra o prazo das turmas dessa cidade e não o mais cedo de todas as cidades do curso (29/12/2026,
# achado da auditoria: a área de Curitiba mostrava «até 14/01», o prazo de outra cidade, quando o de Curitiba era 02/02).
CIDADE_PAGINA = None


def prazo_do_curso(c, hoje, cidade=None):
    atuais = turmas_atuais(c, hoje)
    cidade = cidade or CIDADE_PAGINA
    if cidade:
        da_cidade = [t for t in atuais if (t.get("cidade") or "").strip() == cidade]
        if da_cidade:
            prazos = [p for p in (t.get("prazo") for t in da_cidade) if p and p >= hoje]
            return min(prazos) if prazos else ""
    prazos = [t["prazo"] for t in atuais if t.get("prazo")]
    if c.get("inscricoes_ate") and not c.get("data_por_confirmar"):
        prazos.append(c["inscricoes_ate"][:10])
    prazos = [p for p in prazos if p >= hoje]
    return min(prazos) if prazos else ""


def online_nacional(c):
    """Curso on-line para todo o Brasil. Um curso on-line de uma instituição estadual (local BR-XX) fica só na página
    do seu estado, com aviso (30/11/2026, turmas 100% on-line da Firjan SENAI)."""
    return c.get("modalidade") == "online" and not str(c.get("local") or "").startswith("BR-")


def item_html(c, hoje, onde, cidades):
    e = html.escape
    factos = []
    if c.get("modalidade") == "online":
        factos.append("On-line" if online_nacional(c) else "On-line, oferta do estado (confirme se aceitam alunos de fora)")
    elif cidades:
        # «misto» (12/12/2026): turmas presenciais e on-line, ou aulas on-line com matrícula na escola (como em app.js)
        factos.append(("Presencial e on-line em " if c.get("modalidade") == "misto" else "Presencial em ")
                      + ", ".join(cidades[:6]) + (" e outras cidades" if len(cidades) > 6 else ""))
    else:
        factos.append("Presencial: " + (c.get("regiao") or ""))
    if c.get("duracao"):
        factos.append(str(c["duracao"]))
    p = prazo_do_curso(c, hoje)
    ab = janela.abre_depois(c, hoje)
    factos.append(f"Inscrições a partir de {data_br(ab)}" + (f", até {data_br(p)}" if p else "") if ab
                  else rotulo_inscricao(c, p))
    cert = c.get("certificado")
    if cert == "gratuito":
        factos.append("Certificado gratuito")
    elif cert == "sim":
        factos.append("Dá certificado")
    elif cert == "sem certificado":
        factos.append("Sem certificado")
    if c.get("exclusivo_para"):
        factos.append(str(c["exclusivo_para"]))
    desc = re.sub(r"\s+", " ", c.get("descricao") or "").strip()
    if len(desc) > 220:
        desc = desc[:220].rsplit(" ", 1)[0] + "…"
    ancora = "curso-" + re.sub(r"[^\w-]", "", str(c.get("id") or ""))
    detalhe = f"cursos.html?onde={e(onde)}#{ancora}" if onde else f"cursos.html#{ancora}"
    pagina = FICHEIRO_CURSO.get(c.get("id"))
    titulo = f'<a href="{pagina}">{e(c.get("titulo") or "")}</a>' if pagina else e(c.get("titulo") or "")
    return (f'<li class="curso"><h3>{titulo}</h3>\n'
            f'<p class="meta">{e(c.get("entidade") or "")}</p>\n'
            f'<p class="meta">{e(" · ".join(factos))}</p>\n'
            + (f"<p>{e(desc)}</p>\n" if desc else "")
            + f'<p><a href="{pagina or detalhe}">Ver os detalhes e como se inscrever</a></p></li>')


# Cidades perto (30/11/2026, decisão do responsável): numa página de cidade com menos de MIN_CURSOS_CIDADE cursos,
def onde_e_distancia(outra, km, cidade):
    """«Em Videira, a 44 km de Campos Novos». Sem quilômetros quando as duas cidades têm as mesmas coordenadas no
    cadastro (as regiões do Distrito Federal têm todas as de Brasília: «a 0 km», auditoria de 26/12/2026)."""
    if km < 1 and outra != cidade:
        return f"Em {outra}"
    return f"Em {outra}, a {round(km)} km de {cidade}"


def so_lista_espera(c):
    """A inscrição aberta é só para a lista de espera: o título diz, ou todas as turmas abertas dizem (auditoria de
    26/12/2026: o cartão dizia «Inscrições abertas» e a ficha, «inscrição na lista de espera»)."""
    if re.search(r"lista de espera", c.get("titulo") or "", re.I):
        return True
    ts = [t for t in c.get("turmas") or [] if not t.get("por_abrir")]
    return bool(ts) and all(re.search(r"lista de espera", t.get("info") or "", re.I) for t in ts)


def rotulo_inscricao(c, p):
    if so_lista_espera(c):
        return f"Lista de espera até {data_br(p)}" if p else "Inscrição em lista de espera"
    return f"Inscrições até {data_br(p)}" if p else "Inscrições abertas"


# uma secção à parte mostra até 6 cursos de outras cidades do mesmo estado a até 50 km em linha reta, sempre com a
# cidade e a distância escritas e o aviso de que NÃO são na cidade da página. A contagem e o título da página só
# contam os cursos da própria cidade. Coordenadas dos municípios do IBGE em conteudo/municipios.json.
RAIO_KM = 50
MAX_PERTO = 6
_COORDS = None


def _norm(t):
    t = "".join(ch for ch in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[-'’`]", " ", t).split())


# Nomes que as fontes escrevem de outro jeito que o IBGE (9/12/2026, pedido do responsável: cursos com cidade que
# o mapa e o «perto de mim» não achavam). Cada um conferido: grafia oficial do IBGE ou distrito do município.
ALIASES_CIDADE = {
    ("BA", "Camacã"): "Camacan",                   # grafia do IBGE
    ("SP", "Luiz Antonio"): "Luís Antônio",        # grafia do IBGE
    ("SC", "Herval do Oeste"): "Herval d'Oeste",   # grafia do IBGE
    ("CE", "Pecém"): "São Gonçalo do Amarante",    # Pecém é distrito de São Gonçalo do Amarante (campus Pecém do IFCE)
    ("RS", "Santana do Livramento"): "Sant'Ana do Livramento",  # grafia do IBGE (15/12/2026)
    ("TO", "Taquaralto"): "Palmas",                # Taquaralto é uma região de Palmas (unidade do Senac TO; 15/12/2026)
    ("GO", "Campos Lindos"): "Cristalina",         # Campos Lindos é distrito de Cristalina (turmas do Cotec; 19/12/2026)
}


def coordenadas(uf, cidade):
    """Coordenadas do município. No Distrito Federal, o único município é Brasília: as regiões administrativas que as
    fontes citam (Gama, Taguatinga, Samambaia…) ficam no ponto de Brasília (9/12/2026)."""
    global _COORDS
    if _COORDS is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "conteudo", "municipios.json"),
                      encoding="utf-8") as f:
                dados = json.load(f)["municipios"]
            _COORDS = {(u, _norm(n)): tuple(v) for u, cid in dados.items() for n, v in cid.items()}
        except (OSError, ValueError, KeyError):
            _COORDS = {}
    u = uf[3:] if uf.startswith("BR-") else uf
    nome = ALIASES_CIDADE.get((u, (cidade or "").strip()), cidade)
    pos = _COORDS.get((u, _norm(nome)))
    if not pos and u == "DF" and (cidade or "").strip():
        pos = _COORDS.get(("DF", _norm("Brasília")))
    return pos


def distancia_km(a, b):
    import math
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    d = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


def cursos_perto(uf, cidade, por_cidade, ja, hoje):
    """[(km, cidade vizinha, curso)] de outras cidades do estado a até RAIO_KM, sem os cursos que já são da cidade."""
    centro = coordenadas(uf, cidade)
    if not centro:
        return []
    melhor = {}
    for (u, outra), lista in por_cidade.items():
        if u != uf or _norm(outra) == _norm(cidade):
            continue
        pos = coordenadas(uf, outra)
        if not pos:
            continue
        km = distancia_km(centro, pos)
        if km > RAIO_KM:
            continue
        for c in lista:
            if id(c) in ja:
                continue
            if id(c) not in melhor or km < melhor[id(c)][0]:
                melhor[id(c)] = (km, outra, c)
    return sorted(melhor.values(), key=lambda x: (x[0], prazo_do_curso(x[2], hoje) or "9999"))[:MAX_PERTO]


def item_perto_html(km, outra, cidade, c, hoje, uf):
    e = html.escape
    p = prazo_do_curso(c, hoje, outra)
    pagina = FICHEIRO_CURSO.get(c.get("id"))
    ancora = "curso-" + re.sub(r"[^\w-]", "", str(c.get("id") or ""))
    destino = pagina or f"cursos.html?onde={e(uf)}#{ancora}"
    titulo = f'<a href="{destino}">{e(c.get("titulo") or "")}</a>'
    factos = [x for x in [str(c.get("duracao") or ""), rotulo_inscricao(c, p)] if x]
    return (f'<li class="curso"><h3>{titulo}</h3>\n'
            f'<p class="meta"><strong>{e(onde_e_distancia(outra, km, cidade))}</strong></p>\n'
            f'<p class="meta">{e(c.get("entidade") or "")} · {e(" · ".join(factos))}</p></li>')


def secao_perto(uf, cidade, por_cidade, lista, hoje):
    perto = cursos_perto(uf, cidade, por_cidade, {id(c) for c in lista}, hoje)
    if not perto:
        return ""
    e_cid = html.escape(cidade)
    return (f'<section class="perto">\n<h2>Também perto de {e_cid} (outras cidades, até {RAIO_KM} km)</h2>\n'
            f'<p class="nota-pagina"><strong>Estes cursos não são em {e_cid}:</strong> é preciso ir até a cidade indicada '
            f'em cada um. A distância é em linha reta; pela estrada é maior.</p>\n'
            '<ul class="lista lista-estatica">\n' + "\n".join(item_perto_html(km, o, cidade, c, hoje, uf) for km, o, c in perto)
            + "\n</ul>\n</section>\n")


# Página «perto de» (28/12/2026, ideia do responsável): uma cidade sem cursos presenciais abertos deixa de ter só o
# aviso «não há cursos»; mostra os presenciais das cidades vizinhas até RAIO_LARGO_KM, com a cidade e a distância, os
# mais perto primeiro, e alguns on-line. O título diz «perto de», nunca «em» (a página não promete cursos na cidade).
# Quando a cidade volta a ter cursos, o mesmo endereço mostra a página normal. Em piloto: além das cidades que já
# tiveram página, só as maiores do país (estado/populacao_municipios.json) ganham página nova.
RAIO_LARGO_KM = 150
MAX_FAIXA = 10
MAX_POR_VIZINHA = 3
MAX_ONLINE_PERTO = 5
MAX_VIZINHAS = 12
POPULACAO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "populacao_municipios.json")


def cidades_piloto(estados):
    """[(«BR-UF», cidade)] das maiores cidades do país, para o piloto das páginas «perto de»."""
    try:
        with open(POPULACAO, encoding="utf-8") as f:
            return [("BR-" + x["uf"], x["cidade"]) for x in json.load(f) if "BR-" + x["uf"] in estados and x.get("cidade")]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def vizinhas_com_cursos(uf, cidade, por_cidade, raio=RAIO_LARGO_KM):
    """[(km, uf da vizinha, vizinha, cursos)] das cidades com cursos presenciais a até «raio» km, de qualquer estado,
    da mais perto para a mais longe."""
    centro = coordenadas(uf, cidade)
    if not centro:
        return []
    juntas = {}
    for (u, outra), lista in por_cidade.items():
        if not lista or (u == uf and _norm(outra) == _norm(cidade)):
            continue
        pos = coordenadas(u, outra)
        if not pos:
            continue
        km = distancia_km(centro, pos)
        if km <= raio:
            chave = (u, slug(outra))
            if chave not in juntas:
                juntas[chave] = [km, u, outra, []]
            juntas[chave][3].extend(c for c in lista if all(c is not y for y in juntas[chave][3]))
    return sorted((tuple(v) for v in juntas.values()), key=lambda v: (v[0], v[2]))


def pagina_perto(uf, cidade, por_cidade, online, hoje, hoje_br, ficheiro_cidade, estados):
    """HTML do corpo de uma página de cidade sem cursos presenciais abertos. Sem nada a até RAIO_LARGO_KM, diz isso
    e mostra só os on-line. Tudo fica em <section class="perto">, fora da lista de cursos dos dados estruturados."""
    e = html.escape
    e_cid, sigla = e(cidade), uf[3:]
    vizinhas = vizinhas_com_cursos(uf, cidade, por_cidade)
    melhor = {}
    for km, u, outra, lista in vizinhas:
        for c in lista:
            if id(c) not in melhor:
                melhor[id(c)] = (km, u, outra, c)
    itens = sorted(melhor.values(), key=lambda x: (x[0], prazo_do_curso(x[3], hoje) or "9999", (x[3].get("titulo") or "").lower()))

    def item(km, u, outra, c):
        onde = outra if u == uf else f"{outra} ({u[3:]})"
        p = prazo_do_curso(c, hoje, outra)
        pagina = FICHEIRO_CURSO.get(c.get("id"))
        ancora = "curso-" + re.sub(r"[^\w-]", "", str(c.get("id") or ""))
        destino = pagina or f"cursos.html?onde={e(u)}#{ancora}"
        factos = [x for x in [str(c.get("duracao") or ""), rotulo_inscricao(c, p)] if x]
        return (f'<li class="curso"><h3><a href="{destino}">{e(c.get("titulo") or "")}</a></h3>\n'
                f'<p class="meta"><strong>{e(onde_e_distancia(onde, km, cidade))}</strong></p>\n'
                f'<p class="meta">{e(c.get("entidade") or "")} · {e(" · ".join(factos))}</p></li>')

    def faixa(titulo, escolhidos, total):
        if not escolhidos:
            return ""
        resto = total - len(escolhidos)
        return (f'<section class="perto">\n<h2>{titulo}</h2>\n<ul class="lista lista-estatica">\n'
                + "\n".join(item(*x) for x in escolhidos) + "\n</ul>\n"
                + (f'<p class="meta">E mais {plural(resto, "curso", "cursos")} nesta distância: veja as '
                   f'cidades próximas, mais abaixo.</p>\n' if resto > 0 else "") + "</section>\n")

    perto50 = [x for x in itens if x[0] <= RAIO_KM]
    longe = [x for x in itens if x[0] > RAIO_KM]

    def variados(lst):
        """Até MAX_FAIXA cursos, no máximo MAX_POR_VIZINHA por cidade, para a lista não ficar toda numa cidade só."""
        por_viz, fora = {}, []
        for x in lst:
            k = (x[1], slug(x[2]))
            if por_viz.get(k, 0) < MAX_POR_VIZINHA:
                por_viz[k] = por_viz.get(k, 0) + 1
                fora.append(x)
            if len(fora) == MAX_FAIXA:
                break
        return fora
    if vizinhas:
        partes = [
            f'<p class="aviso"><strong>Na atualização de {hoje_br}, não havia cursos presenciais gratuitos com inscrições '
            f'abertas em {e_cid}.</strong> Abaixo estão os mais próximos, em outras cidades, com a distância, e alguns '
            f'cursos on-line, que podem ser feitos de {e_cid}. Esta página é atualizada todos os dias.</p>\n',
            f'<p class="nota-pagina"><strong>Os cursos presenciais desta página não são em {e_cid}:</strong> é preciso ir até '
            f'a cidade indicada em cada um. A distância é em linha reta; pela estrada é maior.</p>\n',
            faixa(f"Mais perto: até {RAIO_KM} km de {e_cid}", variados(perto50), len(perto50)),
            faixa(f"Um pouco mais longe: de {RAIO_KM} a {RAIO_LARGO_KM} km de {e_cid}", variados(longe), len(longe)),
        ]
    else:
        # nem na cidade nem a até 150 km: a página diz isso e mostra os on-line (decisão do responsável, 28/12/2026)
        partes = [
            f'<p class="aviso"><strong>Na atualização de {hoje_br}, não havia cursos presenciais gratuitos com inscrições '
            f'abertas em {e_cid} nem em cidades a até {RAIO_LARGO_KM} km.</strong> Abaixo estão cursos on-line, que podem '
            f'ser feitos de {e_cid}. Esta página é atualizada todos os dias.</p>\n'
            + (f'<p>Veja também os <a href="{PREFIXO}{slug(estados[uf])}.html">cursos presenciais de todo o estado '
               f'{e(de(estados[uf]))}</a>.</p>\n' if uf in estados else "")]
    liga = []
    for km, u, outra, lista in vizinhas[:MAX_VIZINHAS]:
        f = ficheiro_cidade.get((u, outra)) or next((v for (uu, n), v in ficheiro_cidade.items()
                                                     if uu == u and slug(n) == slug(outra)), "")
        nome = e(outra if u == uf else f"{outra} ({u[3:]})")
        liga.append((f'<a href="{f}">{nome}</a>' if f else nome)
                    + f' (a {round(km)} km, {plural(len(lista), "curso", "cursos")})')
    if liga:
        partes.append('<section class="perto">\n<h2>Cidades próximas com cursos presenciais</h2>\n<p>' + ", ".join(liga)
                  + (f". Todos os cursos do estado: <a href=\"{PREFIXO}{slug(estados[uf])}.html\">cursos e oficinas "
                     f"gratuitos {e(em(estados[uf]))}</a>" if uf in estados else "") + ".</p>\n</section>\n")
    # os on-line mais recentes com certificado gratuito, um por instituição (para a lista não ficar toda numa só)
    com_cert, vistas = [], set()
    for c in sorted([c for c in online if c.get("certificado") == "gratuito"],
                    key=lambda c: (c.get("primeiro_visto") or "", (c.get("titulo") or "").lower()), reverse=True):
        if c.get("entidade") not in vistas:
            vistas.add(c.get("entidade"))
            com_cert.append(c)
        if len(com_cert) == MAX_ONLINE_PERTO:
            break
    if com_cert:
        partes.append(f'<section class="perto">\n<h2>On-line, para fazer de {e_cid}</h2>\n'
                      '<p class="meta">Precisa de internet. Estes têm certificado gratuito.</p>\n<ul class="lista lista-estatica">\n'
                      + "\n".join(
                          f'<li class="curso"><h3><a href="{FICHEIRO_CURSO.get(c.get("id")) or PREFIXO + "online.html"}">'
                          f'{e(c.get("titulo") or "")}</a></h3>\n<p class="meta">{e(c.get("entidade") or "")}'
                          + (f' · {e(str(c["duracao"]))}' if c.get("duracao") else "") + "</p></li>" for c in com_cert)
                      + f'\n</ul>\n<p><a href="{PREFIXO}online.html">Ver todos os {num(len(online))} cursos on-line gratuitos</a></p>\n</section>\n')
    return "".join(partes)


def cidades_futuras(c):
    """Cidades das turmas que ainda vão abrir (cursos so_futuro)."""
    return separar_cidades([t.get("cidade") for t in c.get("turmas") or [] if t.get("por_abrir")] + [c.get("cidade")])


def abertura_do_curso(c):
    datas = sorted(t["abertura"] for t in c.get("turmas") or [] if t.get("por_abrir") and t.get("abertura"))
    return datas[0] if datas else (c.get("abertura") or "")


def secao_em_breve(cursos, onde):
    """«Inscrições que abrem em breve»: cursos com turmas já anunciadas e inscrições por abrir (8/12/2026)."""
    if not cursos:
        return ""
    e = html.escape
    itens = []
    for c in sorted(cursos, key=lambda c: (abertura_do_curso(c) or "9999", (c.get("titulo") or "").lower())):
        pagina = FICHEIRO_CURSO.get(c.get("id"))
        nome = f'<a href="{pagina}">{e(c.get("titulo") or "")}</a>' if pagina else e(c.get("titulo") or "")
        ab = abertura_do_curso(c)
        quando = f" Inscrições a partir de {data_br(ab)}." if ab else ""
        cid = cidades_futuras(c)
        lugar = (" Presencial em " + ", ".join(cid[:6]) + (" e outras cidades" if len(cid) > 6 else "") + ".") if cid else ""
        ent = re.sub(r"\s*\(.*$", "", c.get("entidade") or "")
        itens.append(f"<li>{nome} – {e(ent)}.{lugar}{quando}</li>")
    return ("<h2>Inscrições que abrem em breve</h2>\n<p>Cursos com turmas já anunciadas, mas com inscrições que ainda não "
            "abriram. Na data, confira na página oficial.</p>\n<ul>" + "".join(itens) + "</ul>\n")


FICHEIRO_CURSO = {}  # id do curso → página própria do curso (paginas_cursos.py), preenchido em gerar()


def lista_html(cursos, hoje, onde, chave_cidades, cabecalho=False):
    cursos = sorted(cursos, key=lambda c: (prazo_do_curso(c, hoje) or "9999", (c.get("titulo") or "").lower()))
    # cabecalho: título só para leitor de tela quando a lista vem logo depois do h1, para os títulos dos cursos (h3)
    # não saltarem um nível (conferência de acessibilidade, 18/12/2026)
    return ('<h2 class="so-leitor">Cursos com inscrições abertas</h2>\n' if cabecalho else "") + '<ul class="lista lista-estatica">\n' + "\n".join(
        item_html(c, hoje, onde, chave_cidades.get(id(c), [])) for c in cursos) + "\n</ul>"


def instituicoes(cursos, n=4):
    vistas = []
    for c in cursos:
        ent = re.sub(r"\s*\(.*$", "", c.get("entidade") or "").strip()
        if ent and ent not in vistas:
            vistas.append(ent)
    return len(vistas), vistas[:n]


def frase_instituicoes(cursos):
    total, primeiras = instituicoes(cursos)
    if not primeiras:
        return ""
    if total == 1:
        return f" Todos são de {html.escape(primeiras[0])}."
    return (f" São de {total} instituições, entre elas " + html.escape(", ".join(primeiras[:-1])) +
            f" e {html.escape(primeiras[-1])}.") if total > 1 else ""


def oportunidades(n, adjetivo="gratuitas"):
    """«25 oportunidades presenciais gratuitas (cursos, oficinas, workshops e minicursos)»: a primeira frase de cada
    página nomeia todos os formatos (regra de nomes de 30/11/2026)."""
    singular = adjetivo.replace("presenciais", "presencial").replace("gratuitas", "gratuita")
    return (plural(n, f"oportunidade {singular}", f"oportunidades {adjetivo}")
            + " (cursos, oficinas, workshops e minicursos)")


def contagem(hoje_br, n, adjetivo="gratuitas"):
    """«Na atualização de 06/12/2026, eram 22 oportunidades…»: o número vai sempre no passado e com a data, nunca no
    título (pedido do responsável, 6/12/2026). O Google mostra o título e o resumo da última visita, que pode ser de
    dias atrás; escrito assim, o que aparece na busca continua verdadeiro mesmo quando a lista já mudou."""
    return f"Na atualização de {hoje_br}, {'era' if n == 1 else 'eram'} {oportunidades(n, adjetivo)}"


def contagem_presencial(hoje_br, lista, hoje=None):
    """A contagem «presenciais» só conta os presenciais; os cursos on-line de instituições do estado, que também estão na
    lista, vão à parte (auditoria de 8/12/2026: «eram 102 presenciais» com 14 on-line no meio).
    Com `hoje` (páginas de estado e de tema por estado), conta curso por cidade, como a página Números (12/12/2026), e diz
    quantos cursos são quando o número é outro; nas páginas de cidade cada curso conta 1."""
    n_on = sum(1 for c in lista if c.get("modalidade") == "online")
    n_cursos = len(lista) - n_on
    n = sum(ofertas(c, hoje) for c in lista if c.get("modalidade") != "online") if hoje else n_cursos
    texto = contagem(hoje_br, n, "presenciais gratuitas")
    if n != n_cursos:
        texto += f" em {num(n_cursos)} cursos (cada curso conta uma vez em cada cidade onde é oferecido)"
    if n_on:
        texto += (", mais 1 on-line de instituição do estado," if n_on == 1
                  else f", mais {num(n_on)} on-line de instituições do estado,")
    return texto


def num(n):
    return f"{n:,}".replace(",", ".")


def plural(n, um, varios):
    return f"{n:,}".replace(",", ".") + " " + (um if n == 1 else varios)


# páginas por tema: uma para cada botão «O que você quer aprender?» (pedido do responsável, 29/11/2026)
TEMAS = {
    "digital": ("cursos-gratuitos-de-informatica.html", "Cursos e oficinas gratuitos de informática e internet"),
    "tecnologia": ("cursos-gratuitos-de-tecnologia.html", "Cursos e oficinas gratuitos de tecnologia e programação"),
    "portugues": ("cursos-gratuitos-de-portugues.html", "Cursos e oficinas gratuitos de português"),
    "linguas": ("cursos-gratuitos-de-idiomas.html", "Cursos e oficinas gratuitos de idiomas"),
    "profissao": ("cursos-profissionalizantes-gratuitos.html", "Cursos profissionalizantes gratuitos"),
    "mudar": ("cursos-gratuitos-de-desenvolvimento-pessoal.html", "Cursos e oficinas gratuitos de desenvolvimento pessoal e no trabalho"),
    "escola": ("eja-gratuita-terminar-a-escola.html", "Terminar a escola de graça: EJA e cursos para concluir os estudos"),
    "materias": ("cursos-gratuitos-de-materias-da-escola.html", "Cursos e oficinas gratuitos de matérias da escola"),
    "emprego": ("cursos-gratuitos-para-conseguir-emprego.html", "Cursos e oficinas gratuitos para conseguir emprego"),
    "negocio": ("cursos-gratuitos-de-empreendedorismo.html", "Cursos e oficinas gratuitos para abrir o seu próprio negócio"),
    "dinheiro": ("cursos-gratuitos-de-educacao-financeira.html", "Cursos e oficinas gratuitos de educação financeira"),
    "direitos": ("cursos-gratuitos-sobre-direitos.html", "Cursos e oficinas gratuitos sobre direitos e cidadania"),
}
# título curto (só no <title>) das páginas de tema por estado: com «Cursos e oficinas gratuitos …» o corte em 60
# caracteres tirava o estado e 30 páginas ficavam com o mesmo título (auditoria de 12/12/2026)
TEMAS_TITULO = {
    "digital": "Cursos gratuitos de informática", "tecnologia": "Cursos gratuitos de tecnologia",
    "portugues": "Cursos gratuitos de português", "linguas": "Cursos gratuitos de idiomas",
    "profissao": "Cursos profissionalizantes gratuitos", "mudar": "Cursos gratuitos de desenvolvimento pessoal",
    "escola": "Terminar a escola de graça (EJA)", "materias": "Cursos gratuitos de matérias da escola",
    "emprego": "Cursos gratuitos para conseguir emprego", "negocio": "Cursos gratuitos de empreendedorismo",
    "dinheiro": "Cursos gratuitos de educação financeira", "direitos": "Cursos gratuitos sobre direitos e cidadania",
}
MAX_TEMA_ONLINE = 40   # numa página de tema, até 40 cursos on-line e 12 por estado (as páginas com milhares
MAX_TEMA_ESTADO = 12   # de cursos ficariam pesadas para quem usa dados móveis); o resto, pelo link para a lista
REGISTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "paginas_lugar.json")
SEM_CURSOS = ("<p class=\"aviso\"><strong>Neste momento não há cursos {o_que} com inscrições abertas {onde}.</strong> "
              "As inscrições abrem várias vezes por ano: volte em breve. Esta página é atualizada todos os dias.</p>")


def ligacoes_temas(necessidades):
    """Os botões «O que você quer aprender?» como links para as páginas de tema, escritos no HTML. O app.js troca-os
    pelos botões de filtro; quem não corre JavaScript (buscadores, assistentes de IA) segue os links."""
    out = []
    for n in necessidades:
        if n.get("id") in TEMAS:
            out.append(f'<li><a class="opcao" href="{TEMAS[n["id"]][0]}">{html.escape(n.get("rotulo", ""))}</a></li>')
    return "".join(out)


def ler_registo():
    try:
        with open(REGISTO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"cidades": {}}


def gerar(cursos, cfg, montar, docs, guardar_registo=True):
    """Grava as páginas por lugar e por tema em docs/ e devolve a lista de ficheiros gravados (para o sitemap).
    montar(conteudo, titulo, descricao, ficheiro) devolve a página completa no modelo do site.

    Uma página que já existiu nunca é apagada (pedido do responsável, 29/11/2026: «se uma cidade perde um curso, não
    tire a página do ar, para não perder ranqueamento»): a cidade fica em estado/paginas_lugar.json e, sem cursos
    abertos, a página diz que não há cursos agora e pede para voltar em breve. Os 27 estados e os 12 temas têm
    sempre página."""
    hoje = janela.hoje()
    hoje_br = data_br(hoje)
    nome_site = cfg["nome"]
    for f in os.listdir(docs):
        if f.startswith(PREFIXO) and f.endswith(".html"):
            os.remove(os.path.join(docs, f))
    estados = {l["id"]: re.sub(r"^Brasil\s*[–-]\s*", "", l.get("rotulo") or "") for l in cfg["cursos"]["locais"]
               if str(l.get("id", "")).startswith("BR-")}
    # cursos que só têm turmas por abrir (so_futuro): ficam fora das listas, mas têm página própria aberta («Inscrições
    # abrem em…») e uma secção «Inscrições que abrem em breve» na página do estado e da cidade. Até 8/12/2026 a página
    # deles dizia «inscrições encerradas» e nenhuma página do site ligava a ela (Ahrefs: páginas órfãs).
    # os on-line por abrir também entram aqui: só assim têm página própria «Inscrições abrem em…» (23/12/2026: Meninas
    # Programadoras ficou com a página «encerradas»); as secções «abrem em breve» filtram pelo estado
    futuros = [c for c in cursos if janela.so_por_abrir(c, hoje)]
    cursos = [c for c in cursos if not janela.so_por_abrir(c, hoje)]
    online = [c for c in cursos if online_nacional(c)]
    por_estado, por_cidade, chave_cidades = {}, {}, {}
    for c in cursos:
        if online_nacional(c) or c.get("local") not in estados:
            continue
        por_estado.setdefault(c["local"], []).append(c)
        cid = cidades_do_curso(c, hoje)
        chave_cidades[id(c)] = cid
        for x in cid:
            por_cidade.setdefault((c["local"], x), []).append(c)
    registo = ler_registo()
    for (uf, cidade), lista in por_cidade.items():
        if len(lista) >= MIN_CURSOS_CIDADE:
            registo["cidades"].setdefault(f"{uf}|{cidade}", hoje)
    # a lista de cada cidade junta as grafias com e sem acento («Sao Jose dos Campos» das turmas e «São José dos Campos»
    # do registo): até 8/12/2026 os cursos com a grafia sem acento faltavam na página (auditoria do ChatGPT)
    por_slug = {}
    for (uf, x), lst in por_cidade.items():
        alvo = por_slug.setdefault((uf, slug(x)), [])
        alvo.extend(c for c in lst if all(c is not y for y in alvo))
    cidades = {}
    for k in registo["cidades"]:
        uf, cidade = k.split("|", 1)
        if uf in estados:
            cidades[(uf, cidade)] = list(por_slug.get((uf, slug(cidade)), []))
    # piloto das páginas «perto de» (28/12/2026): as maiores cidades do país que ainda não têm página entram aqui,
    # sem ir para o registo; sem cursos presenciais a até RAIO_LARGO_KM, a página mostra só os on-line
    ja_tem = {(u, slug(n)) for u, n in cidades}
    so_piloto = set()
    for uf_p, cidade_p in cidades_piloto(estados):
        if (uf_p, slug(cidade_p)) in ja_tem:
            continue
        lista_p = list(por_slug.get((uf_p, slug(cidade_p)), []))
        cidades[(uf_p, cidade_p)] = lista_p
        ja_tem.add((uf_p, slug(cidade_p)))
        if not lista_p:
            so_piloto.add((uf_p, cidade_p))
    if so_piloto:
        print(f"Páginas «perto de» (piloto): {len(so_piloto)} cidades grandes sem cursos presenciais ganham página.")
    # o mesmo lugar com e sem acento no registo («Sao Carlos» e «São Carlos», 29/11 e 2/12) dava o mesmo ficheiro duas
    # vezes no sitemap (Ahrefs, 5/12/2026): fica uma entrada, com o nome acentuado e os cursos das duas
    por_ficheiro = {}
    for k in sorted(cidades, key=lambda k: (k[1].isascii(), k[1])):
        por_ficheiro.setdefault((k[0], slug(k[1])), []).append(k)
    for chaves in por_ficheiro.values():
        if len(chaves) > 1:
            fica, ids = chaves[0], {id(c) for c in cidades[chaves[0]]}
            for outra in chaves[1:]:
                cidades[fica] = cidades[fica] + [c for c in cidades.pop(outra) if id(c) not in ids]
                ids |= {id(c) for c in cidades[fica]}
    if guardar_registo:
        with open(REGISTO, "w", encoding="utf-8") as f:
            json.dump(registo, f, ensure_ascii=False, indent=1, sort_keys=True)
    gravados = []

    def gravar(ficheiro, titulo, descricao, conteudo):
        # dados estruturados (regra M22): migalhas e a lista dos cursos ligados na página
        nome_pagina = re.sub(r"\s*\|.*$", "", re.sub(r":\s*[\d.]+ abertos?", "", titulo))
        conteudo += seo.bloco(seo.migalhas(cfg.get("url_site", ""), [(nome_site, "index.html"),
                              ("Cursos por tema, estado e cidade", "cursos-por-lugar.html"), (nome_pagina, None)]))
        lista = seo.lista_de_cursos(cfg.get("url_site", ""), re.sub(r'(?s)<section class="perto">.*?</section>', "", conteudo), nome_pagina)
        if lista:
            conteudo += seo.bloco(lista)
        with open(os.path.join(docs, ficheiro), "w", encoding="utf-8") as fh:
            fh.write(montar(conteudo, html.escape(titulo), descricao, ficheiro))
        gravados.append(ficheiro)

    rodape = ('<p class="nota-pagina">Lista atualizada todo dia a partir de fontes oficiais e de confiança. Antes de se '
              'inscrever, confira as datas e os requisitos na página da instituição. Para filtrar por tema, horário ou '
              'duração, use a <a href="cursos.html">página de cursos</a>. Outros lugares e temas: '
              '<a href="cursos-por-lugar.html">cursos por estado, cidade e tema</a>. Prazo perto do fim: '
              f'<a href="{FICHEIRO_A_FECHAR}">inscrições que terminam nos próximos 7 dias</a>. Como funcionam os programas: '
              '<a href="guias.html">guias</a>.</p>')
    ficheiro_estado = {uf: f"{PREFIXO}{slug(n)}.html" for uf, n in estados.items()}
    ficheiro_cidade = {k: f"{PREFIXO}{slug(k[1])}-{k[0][3:].lower()}.html" for k in cidades}
    link_online = f'<a href="{PREFIXO}online.html">cursos on-line</a>'

    # tema × estado (30/11/2026): página para cada tema com 3 ou mais cursos presenciais num estado; nunca sai do ar
    tema_estado = {}
    for tid in TEMAS:
        for c in cursos:
            if tid in (c.get("necessidades") or []) and not online_nacional(c) and c.get("local") in estados:
                tema_estado.setdefault((tid, c["local"]), []).append(c)
    reg_te = registo.setdefault("tema_estado", {})
    for (tid, uf), v in tema_estado.items():
        if len(v) >= MIN_CURSOS_CIDADE:
            reg_te.setdefault(f"{tid}|{uf}", hoje)
    ficheiro_te = {}
    for k in reg_te:
        tid, uf = k.split("|", 1)
        if tid in TEMAS and uf in estados:
            ficheiro_te[(tid, uf)] = f"{TEMAS[tid][0][:-5]}-{slug(estados[uf])}.html"
    if guardar_registo:
        with open(REGISTO, "w", encoding="utf-8") as f:
            json.dump(registo, f, ensure_ascii=False, indent=1, sort_keys=True)

    # páginas dos cursos (paginas_cursos.py), antes das listas, para que cada curso das listas ligue à sua página
    import paginas_cursos
    datas_cursos, mapa = paginas_cursos.gerar(cursos + futuros, cfg, montar, docs, lambda c: cidades_do_curso(c, hoje) or cidades_futuras(c),
                                              ficheiro_estado, ficheiro_cidade, TEMAS, guardar_registo)
    FICHEIRO_CURSO.clear()
    FICHEIRO_CURSO.update(mapa)

    for uf in sorted(estados, key=lambda u: estados[u]):
        nome_uf, lista = estados[uf], por_estado.get(uf, [])
        cid = sorted(((k[1], len(v)) for k, v in cidades.items() if k[0] == uf and v), key=lambda x: (-x[1], x[0]))
        ligacoes = (" Cidades com mais cursos: " + ", ".join(
            f'<a href="{ficheiro_cidade[(uf, n)]}">{html.escape(n)}</a>' for n, q in cid[:40]) + "." if cid else "")
        temas_uf = [(TEMAS[t][1], f) for (t, u), f in ficheiro_te.items() if u == uf and tema_estado.get((t, u))]
        if temas_uf:
            ligacoes += " Por tema: " + ", ".join(f'<a href="{f}">{html.escape(n.replace("Cursos e oficinas gratuitos ", ""))}</a>'
                                                 for n, f in sorted(temas_uf)) + "."
        cab = f"<h1>Cursos e oficinas gratuitos {html.escape(em(nome_uf))}</h1>\n"
        if lista:
            conteudo = (cab + f"<p>{contagem_presencial(hoje_br, lista, hoje)} com "
                        f"inscrições abertas {html.escape(em(nome_uf))}.{frase_instituicoes(lista)}{ligacoes} "
                        f"Há também {link_online}, que podem ser feitos de qualquer lugar.</p>\n"
                        + lista_html(lista, hoje, uf, chave_cidades, cabecalho=True) + "\n" + rodape)
            titulo = f"Cursos e oficinas gratuitos {em(nome_uf)} | {nome_site}"
        else:
            conteudo = (cab + SEM_CURSOS.format(o_que="presenciais gratuitos", onde=html.escape(em(nome_uf)))
                        + f"\n<p>Enquanto isso, veja os {link_online}, que podem ser feitos de qualquer lugar.</p>\n" + rodape)
            titulo = f"Cursos e oficinas gratuitos {em(nome_uf)} | {nome_site}"
        conteudo = conteudo.replace(rodape, secao_em_breve([c for c in futuros if c.get("local") == uf], uf) + rodape, 1)
        gravar(ficheiro_estado[uf], titulo, f"Cursos, oficinas, workshops e minicursos gratuitos e presenciais {em(nome_uf)}, com datas, requisitos "
               f"e o link oficial para se inscrever. Lista atualizada todo dia.", conteudo)

    global CIDADE_PAGINA
    for (uf, cidade), lista in sorted(cidades.items(), key=lambda x: (estados[x[0][0]], x[0][1])):
        CIDADE_PAGINA = cidade
        sigla, e_cid = uf[3:], html.escape(cidade)
        cab = f"<h1>Cursos e oficinas gratuitos em {e_cid} ({sigla})</h1>\n"
        veja = (f'Veja também os cursos de <a href="{ficheiro_estado[uf]}">todo o estado {html.escape(de(estados[uf]))}</a> '
                f'e os <a href="{PREFIXO}online.html">cursos on-line</a>.')
        perto = secao_perto(uf, cidade, por_cidade, lista, hoje) if len(lista) < MIN_CURSOS_CIDADE else ""
        # página «Informações úteis na sua cidade» (CadÚnico e contratações; 30/11/2026)
        perto += (f'<p class="info-cidade"><a href="informacoes.html?onde={uf}&amp;cidade={urllib.parse.quote(cidade)}">'
                  f'Onde fazer o CadÚnico em {e_cid} e as ocupações com mais contratações na região</a></p>\n')
        if lista:
            conteudo = (cab + f"<p>{contagem_presencial(hoje_br, lista)} com "
                        f"inscrições abertas em {e_cid}.{frase_instituicoes(lista)} {veja}</p>\n"
                        + lista_html(lista, hoje, uf, chave_cidades, cabecalho=True) + "\n" + perto + rodape)
            titulo = f"Cursos e oficinas gratuitos em {cidade} ({sigla}) | {nome_site}"
        else:
            corpo_perto = pagina_perto(uf, cidade, por_cidade, online, hoje, hoje_br, ficheiro_cidade, estados)
            if corpo_perto:
                # sem cursos na cidade, mas com cursos por perto: página «perto de» (28/12/2026)
                info = perto[perto.find('<p class="info-cidade">'):] if '<p class="info-cidade">' in perto else ""
                conteudo = (f"<h1>Cursos e oficinas gratuitos perto de {e_cid} ({sigla})</h1>\n" + corpo_perto + info + rodape)
                titulo = f"Cursos e oficinas gratuitos perto de {cidade} ({sigla}) | {nome_site}"
                conteudo = conteudo.replace(rodape, secao_em_breve([c for c in futuros if c.get("local") == uf and cidade in cidades_futuras(c)], uf) + rodape, 1)
                gravar(ficheiro_cidade[(uf, cidade)], titulo,
                       f"Hoje não há cursos presenciais gratuitos com inscrições abertas em {cidade} ({sigla}). Veja os "
                       f"cursos presenciais mais próximos, com a distância, e cursos on-line gratuitos. Lista atualizada todo dia.",
                       conteudo)
                continue
            conteudo = (cab + SEM_CURSOS.format(o_que="presenciais gratuitos", onde=f"em {e_cid}") + f"\n<p>{veja}</p>\n"
                        + perto + rodape)
            titulo = f"Cursos e oficinas gratuitos em {cidade} ({sigla}) | {nome_site}"
        conteudo = conteudo.replace(rodape, secao_em_breve([c for c in futuros if c.get("local") == uf and cidade in cidades_futuras(c)], uf) + rodape, 1)
        gravar(ficheiro_cidade[(uf, cidade)], titulo,
               f"Cursos, oficinas, workshops e minicursos gratuitos e presenciais em {cidade} ({sigla}), com datas, requisitos e o link oficial para "
               f"se inscrever. Lista atualizada todo dia.", conteudo)

    CIDADE_PAGINA = None
    # a lista on-line passou de 600 KB (988 cursos a 5/12/2026; o Ahrefs marcou a página como lenta): vai em páginas
    # de POR_PAGINA_ONLINE cursos, por ordem de prazo; a primeira mantém o endereço de sempre
    em_ordem = sorted(online, key=lambda c: (prazo_do_curso(c, hoje) or "9999", (c.get("titulo") or "").lower()))
    partes = [em_ordem[i:i + POR_PAGINA_ONLINE] for i in range(0, len(em_ordem), POR_PAGINA_ONLINE)] or [[]]
    nomes = [f"{PREFIXO}online.html"] + [f"{PREFIXO}online-{n}.html" for n in range(2, len(partes) + 1)]
    for n, parte in enumerate(partes, 1):
        cab = "<h1>Cursos e oficinas gratuitos on-line" + (f" (página {n})" if n > 1 else "") + "</h1>\n"
        navegar = ""
        if len(partes) > 1:
            navegar = ('<p class="paginas">Páginas: ' + " · ".join(
                f"<strong>{k}</strong>" if k == n else f'<a href="{nomes[k - 1]}">{k}</a>' for k in range(1, len(partes) + 1))
                + f" (cursos {(n - 1) * POR_PAGINA_ONLINE + 1} a {(n - 1) * POR_PAGINA_ONLINE + len(parte)}, por ordem de prazo).</p>\n")
        if online:
            conteudo = (cab + f"<p>{contagem(hoje_br, len(online), 'on-line gratuitas')} com "
                        f"inscrições abertas, que podem ser feitos de qualquer lugar do Brasil."
                        f"{frase_instituicoes(online)}</p>\n" + navegar + lista_html(parte, hoje, "online", chave_cidades, cabecalho=True)
                        + "\n" + navegar + rodape)
        else:
            conteudo = cab + SEM_CURSOS.format(o_que="on-line gratuitos", onde="hoje") + "\n" + rodape
        if n == 1:  # on-line por abrir (23/12/2026): secção «abrem em breve» na primeira página, como nos estados
            conteudo = conteudo.replace(rodape, secao_em_breve([c for c in futuros if online_nacional(c)], "online") + rodape, 1)
        gravar(nomes[n - 1], "Cursos e oficinas gratuitos on-line" + (f", página {n}" if n > 1 else "") + f" | {nome_site}",
               "Cursos, oficinas, workshops e minicursos on-line e gratuitos, com o link oficial para se "
               "inscrever. Lista atualizada todo dia." + (f" Página {n}." if n > 1 else ""), conteudo)

    # páginas por tema
    rotulos = {n.get("id"): n.get("rotulo", "") for n in cfg["cursos"].get("necessidades", [])}
    for tid, (ficheiro, titulo_tema) in TEMAS.items():
        do_tema = [c for c in cursos if tid in (c.get("necessidades") or [])]
        on = [c for c in do_tema if online_nacional(c)]
        pres = {}
        for c in do_tema:
            if not online_nacional(c) and c.get("local") in estados:
                pres.setdefault(c["local"], []).append(c)
        cab = (f"<h1>{html.escape(titulo_tema)}</h1>\n<p class=\"meta\">Tema do site: «{html.escape(rotulos.get(tid, ''))}».</p>\n")
        if not do_tema:
            conteudo = cab + SEM_CURSOS.format(o_que="gratuitos deste tema", onde="hoje") + "\n" + rodape
        else:
            partes = [cab + f"<p>{contagem(hoje_br, len(do_tema))} "
                      f"com inscrições abertas neste tema: {num(len(on))} on-line e {num(sum(len(v) for v in pres.values()))} presenciais "
                      f"em {plural(len(pres), 'estado', 'estados')}.{frase_instituicoes(do_tema)}</p>"]
            if on:
                partes.append(f"<h2>On-line, de qualquer lugar ({len(on)})</h2>"
                              + lista_html(sorted(on, key=lambda c: prazo_do_curso(c, hoje) or "9999")[:MAX_TEMA_ONLINE],
                                           hoje, "online", chave_cidades)
                              + (f'<p><a href="cursos.html?onde=online&amp;quero={tid}">Ver os {len(on)} cursos on-line deste '
                                 f'tema</a></p>' if len(on) > MAX_TEMA_ONLINE else ""))
            for uf in sorted(pres, key=lambda u: estados[u]):
                v = pres[uf]
                fte = ficheiro_te.get((tid, uf))
                nome_h2 = f'<a href="{fte}">{html.escape(estados[uf])}</a>' if fte else html.escape(estados[uf])
                partes.append(f'<h2>{nome_h2} ({len(v)})</h2>'
                              + lista_html(sorted(v, key=lambda c: prazo_do_curso(c, hoje) or "9999")[:MAX_TEMA_ESTADO],
                                           hoje, uf, chave_cidades)
                              + (f'<p><a href="{fte or f"cursos.html?onde={uf}&amp;quero={tid}"}">Ver os {len(v)} cursos deste tema '
                                 f'{html.escape(em(estados[uf]))}</a> · <a href="{ficheiro_estado[uf]}">Todos os cursos '
                                 f'{html.escape(em(estados[uf]))}</a></p>' if len(v) > MAX_TEMA_ESTADO else ""))
            conteudo = "\n".join(partes) + "\n" + rodape
        conteudo = conteudo.replace(rodape, paginas_guias.nota_tema(tid) + rodape)
        gravar(ficheiro, f"{titulo_tema} | {nome_site}",
               f"{titulo_tema}{'' if tid == 'escola' else ' (também workshops e minicursos)'}, on-line e presenciais em todo o Brasil, com datas, requisitos e o link oficial para se "
               f"inscrever. Lista atualizada todo dia.", conteudo)

    # páginas de tema por estado
    for (tid, uf), fte in sorted(ficheiro_te.items()):
        v = sorted(tema_estado.get((tid, uf), []), key=lambda c: (prazo_do_curso(c, hoje) or "9999", c.get("titulo", "")))
        nome_uf, titulo_tema = estados[uf], TEMAS[tid][1]
        titulo = (f"Terminar a escola de graça {em(nome_uf)}: EJA e cursos para concluir os estudos" if tid == "escola"
                  else f"{titulo_tema} {em(nome_uf)}")
        cab = f"<h1>{html.escape(titulo)}</h1>\n"
        veja = (f'Veja também os <a href="{TEMAS[tid][0]}">cursos on-line e de outros estados deste tema</a> e '
                f'<a href="{ficheiro_estado[uf]}">todos os cursos e oficinas {html.escape(em(nome_uf))}</a>.')
        if v:
            conteudo = (cab + f"<p>{contagem_presencial(hoje_br, v, hoje)} com inscrições abertas neste tema "
                        f"{html.escape(em(nome_uf))}.{frase_instituicoes(v)} {veja}</p>\n"
                        + lista_html(v, hoje, uf, chave_cidades, cabecalho=True) + "\n" + rodape)
        else:
            conteudo = cab + SEM_CURSOS.format(o_que="presenciais deste tema", onde=html.escape(em(nome_uf))) + f"\n<p>{veja}</p>\n" + rodape
        conteudo = conteudo.replace(rodape, paginas_guias.nota_tema(tid) + rodape)
        curto = f"{TEMAS_TITULO[tid]} {em(nome_uf)}"
        if len(curto) > 60:  # «no Rio Grande do Norte» passa do limite: «no RN»
            curto = f"{TEMAS_TITULO[tid]} {em(nome_uf).split(' ', 1)[0]} {uf.replace('BR-', '')}"
        gravar(fte, f"{curto} | {nome_site}",
               f"{titulo}{'' if tid == 'escola' else ' (também workshops e minicursos)'}: presenciais e gratuitos, com datas, "
               f"requisitos e o link oficial para se inscrever. Lista atualizada todo dia.", conteudo)

    # inscrições que terminam nos próximos 7 dias (pedido do responsável, 30/11/2026): página refeita todo dia
    fim_semana = (datetime.date.fromisoformat(hoje) + datetime.timedelta(days=7)).isoformat()
    a_fechar = [c for c in cursos if hoje <= (prazo_do_curso(c, hoje) or "9999") <= fim_semana]
    titulo_fecham = "Cursos e oficinas gratuitos com inscrições terminando nos próximos 7 dias"
    partes = [f"<h1>{titulo_fecham}</h1>"]
    if a_fechar:
        on = [c for c in a_fechar if online_nacional(c)]
        pres = {}
        for c in a_fechar:
            if not online_nacional(c) and c.get("local") in estados:
                pres.setdefault(c["local"], []).append(c)
        partes.append(f"<p>{contagem(hoje_br, len(a_fechar))} com inscrições terminando até {data_br(fim_semana)}: "
                      f"{len(on)} on-line e {len(a_fechar) - len(on)} presenciais. Os cursos estão "
                      "por ordem de prazo: os primeiros fecham antes. Confirme o prazo na página da instituição.</p>")
        if on:
            partes.append(f"<h2>On-line, de qualquer lugar ({len(on)})</h2>" + lista_html(on, hoje, "online", chave_cidades))
        for uf in sorted(pres, key=lambda u: estados[u]):
            partes.append(f'<h2><a href="{ficheiro_estado[uf]}">{html.escape(estados[uf])}</a> ({len(pres[uf])})</h2>'
                          + lista_html(pres[uf], hoje, uf, chave_cidades))
    else:
        partes.append(SEM_CURSOS.format(o_que="com prazo nos próximos 7 dias e", onde="no site"))
    gravar(FICHEIRO_A_FECHAR, f"{titulo_fecham} | {nome_site}",
           "Cursos, oficinas, workshops e minicursos gratuitos com inscrições terminando nos próximos 7 dias, on-line e "
           "em cada estado do Brasil, por ordem de prazo e com o link oficial para se inscrever. Atualizado todo dia.",
           "\n".join(partes) + "\n" + rodape)

    # índice: temas, estados e cidades, com o número de cursos abertos de cada um
    blocos = ["<h2>Por tema</h2><ul>" + "".join(
        f'<li><a href="{f}">{html.escape(t)}</a></li>' for f, t in TEMAS.values()) + "</ul>",
        f'<h2>On-line</h2><p>Os {link_online} podem ser feitos de qualquer lugar.</p>',
        f'<h2>Prazo terminando</h2><p><a href="{FICHEIRO_A_FECHAR}">Inscrições que terminam nos próximos 7 dias</a>.</p>',
        "<h2>Por estado e cidade</h2>"]
    for uf in sorted(estados, key=lambda u: estados[u]):
        cid = sorted(((k[1], len(v)) for k, v in cidades.items() if k[0] == uf), key=lambda x: x[0])
        blocos.append(f'<h3><a href="{ficheiro_estado[uf]}">{html.escape(estados[uf])}</a> ({len(por_estado.get(uf, []))})</h3>'
                      + ("<p>" + ", ".join(f'<a href="{ficheiro_cidade[(uf, n)]}">{html.escape(n)}</a> ({q})'
                                           for n, q in cid) + "</p>" if cid else ""))
    conteudo = ("<h1>Cursos e oficinas gratuitos por tema, estado e cidade</h1>\n"
                f"<p>Cursos, oficinas, workshops e minicursos gratuitos com inscrições abertas hoje ({hoje_br}). O número entre parênteses é o de "
                f"cursos presenciais abertos.</p>\n" + "\n".join(blocos) + "\n" + rodape)
    with open(os.path.join(docs, "cursos-por-lugar.html"), "w", encoding="utf-8") as fh:
        fh.write(montar(conteudo, html.escape(f"Cursos e oficinas gratuitos por tema, estado e cidade | {nome_site}"),
                        "Cursos, oficinas, workshops e minicursos gratuitos com inscrições abertas por tema e em cada estado e cidade do Brasil.",
                        "cursos-por-lugar.html"))
    gravados.append("cursos-por-lugar.html")
    return gravados, datas_cursos


DATAS_SITEMAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estado", "sitemap_datas.json")
SEM_DATAS = re.compile(r"\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2}(T[\d:.+Z-]*)?|\?v=[0-9a-f]+")


def data_da_mudanca(docs, ficheiros, guardar=True):
    """{ficheiro: AAAA-MM-DD da última mudança real do conteúdo}. Compara um resumo (hash) de cada página, sem as datas
    e a versão do CSS/JS, com o da publicação anterior (estado/sitemap_datas.json): a página em que só mudou a data
    «Na atualização de…» mantém a data antiga. Até 6/12/2026 todas as páginas iam ao sitemap com a data do dia, e o
    Google deixa de confiar nesse sinal; assim, as páginas que mudaram de verdade são revisitadas antes."""
    hoje = janela.hoje()
    try:
        with open(DATAS_SITEMAP, encoding="utf-8") as f:
            antes = json.load(f)
    except (OSError, ValueError):
        antes = {}
    agora, datas = {}, {}
    for f in ficheiros:
        try:
            with open(os.path.join(docs, f), encoding="utf-8") as fh:
                texto = SEM_DATAS.sub("", fh.read())
        except OSError:
            continue
        resumo = hashlib.sha1(texto.encode("utf-8")).hexdigest()[:16]
        velho = antes.get(f)
        data = velho[1] if velho and velho[0] == resumo else hoje
        agora[f] = [resumo, data]
        datas[f] = data
    if guardar:
        with open(DATAS_SITEMAP, "w", encoding="utf-8") as fh:
            json.dump(agora, fh, ensure_ascii=False, indent=0, sort_keys=True)
    return datas


MARCA_DATA = re.compile(r'<script type="application/ld\+json" data-pagina>.*?</script>\n?', re.S)


def marcar_data_da_pagina(docs, base, ficheiros, datas, hoje, nome=""):
    """Data da última mudança real de cada página em formato que a máquina lê (WebPage com dateModified), a mesma do
    sitemap. Pedido do responsável de 8/12/2026, depois do Ahrefs («Article page missing machine-readable dates»).
    A data é tirada do resumo que compara as versões (SEM_DATAS), por isso não muda a data da página sozinha."""
    for f in ficheiros:
        caminho = os.path.join(docs, f)
        try:
            with open(caminho, encoding="utf-8") as fh:
                texto = fh.read()
        except OSError:
            continue
        if "</body>" not in texto:
            continue
        obj = {"@context": "https://schema.org", "@type": "WebPage", "url": base + ("" if f == "index.html" else f),
               "inLanguage": "pt-BR", "dateModified": datas.get(f, hoje),
               # o site a que a página pertence (14/12/2026): ajuda o Google a reconhecer o nome «Estudar de Graça» e a
               # mostrá-lo acima do link, em vez de o pôr na frente do título da página
               **({"isPartOf": {"@type": "WebSite", "name": nome, "url": base}} if nome else {})}
        bloco = ('<script type="application/ld+json" data-pagina>'
                 + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "</script>\n")
        # migalhas nas páginas fixas que não as têm (Sobre, Números, Antes de se inscrever…; regra M22, auditoria do
        # ChatGPT de 22/12/2026): página inicial › nome da página, tirado do <h1>
        sem_migalhas = MARCA_DATA.sub("", texto)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", texto, re.S)
        if f != "index.html" and '"BreadcrumbList"' not in sem_migalhas and h1 and nome:
            nome_pagina = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip()
            if nome_pagina:
                mig = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": nome, "item": base},
                    {"@type": "ListItem", "position": 2, "name": nome_pagina}]}
                bloco += ('<script type="application/ld+json" data-pagina>'
                          + json.dumps(mig, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>\n")
        texto = MARCA_DATA.sub("", texto).replace("</body>", bloco + "</body>", 1)
        with open(caminho, "w", encoding="utf-8") as fh:
            fh.write(texto)


def gravar_sitemap(docs, url_site, ficheiros, datas=None, guardar=True, nome=""):
    """A data de cada página no sitemap é a da última mudança real do seu conteúdo (data_da_mudanca); datas (as
    páginas dos cursos) só serve para juntar ficheiros que não vieram na lista."""
    hoje = janela.hoje()
    datas = datas or {}
    ficheiros = list(dict.fromkeys(list(ficheiros) + [f for f in datas if f not in ficheiros]))
    datas = data_da_mudanca(docs, ficheiros, guardar)
    base = url_site.rstrip("/") + "/"
    # cursos.html é a mesma busca da página inicial (canónico para a raiz): leva a data da página inicial
    marcar_data_da_pagina(docs, base, ficheiros + ["cursos.html"], dict(datas, **{"cursos.html": datas.get("index.html", hoje)}), hoje, nome)
    linhas = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for f in ficheiros:
        linhas.append(f"<url><loc>{html.escape(base + ('' if f == 'index.html' else f))}</loc><lastmod>{datas.get(f, hoje)}</lastmod></url>")
    linhas.append("</urlset>")
    with open(os.path.join(docs, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas) + "\n")
