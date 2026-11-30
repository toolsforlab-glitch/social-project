"""Dados estruturados (schema.org em JSON-LD) para buscadores e assistentes de IA (30/11/2026, regra M22).

Cada página fixa leva um bloco <script type="application/ld+json"> com o que ela já mostra em texto: nada é
acrescentado que não esteja na página. Os blocos ficam dentro do conteúdo (o Google aceita JSON-LD no corpo).
- index.html: WebSite e Organization;
- página de curso aberta: Course (com a instituição, modalidade, gratuidade provada, turmas) e BreadcrumbList;
- página de curso encerrada, de estado, cidade e tema: BreadcrumbList; as listas levam ItemList dos cursos;
- guia: Article (com as fontes em «citation») e BreadcrumbList.
"""
import html
import json
import re


def bloco(obj):
    texto = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{texto}</script>\n'


def absoluto(url_site, ficheiro):
    if ficheiro == "index.html":
        ficheiro = ""  # o mesmo endereço do canónico da página inicial
    return (url_site or "").rstrip("/") + "/" + ficheiro if url_site else ficheiro


def migalhas(url_site, passos):
    """passos: [(nome, ficheiro ou None para a página atual)]."""
    itens = []
    for i, (nome, f) in enumerate(passos, 1):
        item = {"@type": "ListItem", "position": i, "name": nome}
        if f:
            item["item"] = absoluto(url_site, f)
        itens.append(item)
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": itens}


def site(url_site, nome, descricao):
    return [{"@context": "https://schema.org", "@type": "WebSite", "name": nome, "url": absoluto(url_site, ""),
             "description": descricao, "inLanguage": "pt-BR"},
            {"@context": "https://schema.org", "@type": "Organization", "name": nome, "url": absoluto(url_site, ""),
             "description": descricao}]


def _instituicao(entidade):
    # «Senac Ceará (Programa Senac de Gratuidade)» → nome sem o parêntese final
    return re.sub(r"\s*\([^)]*\)\s*$", "", entidade or "").strip() or entidade or ""


def curso(c, url_site, ficheiro, cidades, descricao):
    online = c.get("modalidade") == "online"
    obj = {"@context": "https://schema.org", "@type": "Course", "name": c.get("titulo", ""),
           "description": descricao[:500], "url": absoluto(url_site, ficheiro), "inLanguage": "pt-BR",
           "provider": {"@type": "Organization", "name": _instituicao(c.get("entidade"))}}
    if c.get("gratuidade_comprovada") is not False:
        obj["isAccessibleForFree"] = True
        obj["offers"] = [{"@type": "Offer", "category": "Free", "price": 0, "priceCurrency": "BRL",
                          "url": c.get("url") or absoluto(url_site, ficheiro)}]
    instancias = []
    for t in (c.get("turmas") or [])[:10]:
        inst = {"@type": "CourseInstance", "courseMode": "Online" if online else "Onsite"}
        if t.get("inicio"):
            inst["startDate"] = t["inicio"]
        if t.get("fim"):
            inst["endDate"] = t["fim"]
        loc = t.get("local") or {}
        if not online and (t.get("cidade") or loc.get("nome")):
            lugar = {"@type": "Place", "name": loc.get("nome") or t.get("unidade") or t.get("cidade")}
            endereco = {"@type": "PostalAddress", "addressCountry": "BR"}
            if t.get("cidade"):
                endereco["addressLocality"] = t["cidade"]
            if c.get("regiao"):
                endereco["addressRegion"] = c["regiao"]
            if loc.get("morada"):
                endereco["streetAddress"] = loc["morada"]
            lugar["address"] = endereco
            inst["location"] = lugar
        instancias.append(inst)
    if not instancias:
        inst = {"@type": "CourseInstance", "courseMode": "Online" if online else "Onsite"}
        if c.get("inicio"):
            inst["startDate"] = c["inicio"]
        if not online and (cidades or c.get("regiao")):
            inst["location"] = {"@type": "Place", "name": ", ".join(cidades[:3]) or c.get("regiao"),
                                "address": {"@type": "PostalAddress", "addressCountry": "BR",
                                            **({"addressLocality": cidades[0]} if cidades else {}),
                                            **({"addressRegion": c["regiao"]} if c.get("regiao") else {})}}
        instancias.append(inst)
    obj["hasCourseInstance"] = instancias
    return obj


LIGACAO_CURSO = re.compile(r'<a href="(curso-[^"#?]+\.html)">([^<]+)</a>')


def lista_de_cursos(url_site, conteudo, nome, maximo=50):
    """ItemList com os cursos ligados numa página de lista, pela ordem em que aparecem."""
    vistos, itens = set(), []
    for f, titulo in LIGACAO_CURSO.findall(conteudo):
        if f in vistos:
            continue
        vistos.add(f)
        itens.append({"@type": "ListItem", "position": len(itens) + 1, "url": absoluto(url_site, f),
                      "name": html.unescape(titulo)})
        if len(itens) >= maximo:
            break
    if not itens:
        return None
    return {"@context": "https://schema.org", "@type": "ItemList", "name": nome, "itemListElement": itens}


def artigo(g, url_site, ficheiro, nome_site):
    obj = {"@context": "https://schema.org", "@type": "Article", "headline": g["titulo"][:110],
           "description": g.get("resumo") or g.get("para_que") or "", "url": absoluto(url_site, ficheiro),
           "inLanguage": "pt-BR", "author": {"@type": "Organization", "name": nome_site},
           "publisher": {"@type": "Organization", "name": nome_site}}
    if g.get("verificado_em"):
        obj["dateModified"] = g["verificado_em"]
    fontes = [f["url"] for f in g.get("fontes", [])] or ([g["fonte"]] if g.get("fonte") else [])
    if fontes:
        obj["citation"] = fontes
    return obj
