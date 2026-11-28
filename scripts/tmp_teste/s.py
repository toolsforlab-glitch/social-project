import re, urllib.request, json, sys
sys.setrecursionlimit(100000)
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
b = get("https://cursos.sesisenai.org.br/")
m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', b, re.S)
d = json.loads(m.group(1))
memo = {}
def r(i):
    if not isinstance(i, int) or i < 0: return None
    if i in memo: return memo[i]
    v = d[i]
    if isinstance(v, list):
        if v and isinstance(v[0], str) and v[0] in ("Reactive", "ShallowReactive", "Ref", "ShallowRef", "EmptyRef", "EmptyShallowRef", "NuxtError"):
            out = r(v[1]) if len(v) > 1 else None
        elif v and isinstance(v[0], str) and v[0] in ("Set",):
            out = [r(x) for x in v[1:]]
        elif v and isinstance(v[0], str) and v[0] in ("Date",):
            out = v[1]
        else:
            memo[i] = out = []
            out.extend(r(x) for x in v)
        memo[i] = out; return out
    if isinstance(v, dict):
        memo[i] = out = {}
        for k, x in v.items(): out[k] = r(x)
        return out
    return v
root = r(0)
achados = []
def anda(o, depth=0):
    if depth > 60: return
    if isinstance(o, dict):
        if "titulo" in o and "gratuito" in o: achados.append(o)
        for x in o.values(): anda(x, depth+1)
    elif isinstance(o, list):
        for x in o: anda(x, depth+1)
anda(root)
print("cursos", len(achados))
vistos = set()
for o in achados:
    k = (o.get("titulo"), o.get("id_produto_oferta") if not isinstance(o.get("id_produto_oferta"), (list, dict)) else str(o.get("id_produto_oferta"))[:40])
    if k in vistos: continue
    vistos.add(k)
    if o.get("gratuito") or "Lider" in str(o.get("titulo")):
        print({kk: (vv if not isinstance(vv, (list, dict)) else str(vv)[:120]) for kk, vv in o.items() if kk in ("titulo", "gratuito", "slug", "seo_titulo", "modalidade", "tipo_curso", "area_atuacao_slug", "grupo_area_atuacao_slug", "cidade_execucao_oferta", "preco_original", "id_produto_oferta", "totalOfertasGratuitas", "ofertasClassificadas", "lista_cidades_com_ofertas", "possui_ofertas_cem_por_cento_gratuitas", "url", "estado")})
print(list(achados[0].keys()) if achados else "")
