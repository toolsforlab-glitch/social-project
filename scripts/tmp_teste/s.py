import re, urllib.request, html, collections, json
from concurrent.futures import ThreadPoolExecutor
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
def txt(p):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p))))
c38 = get("https://moodle.ifrs.edu.br/course/index.php?categoryid=38")
subs = list(dict.fromkeys(re.findall(r'href="https://moodle\.ifrs\.edu\.br/course/index\.php\?categoryid=(\d+)">([^<]{2,100})</a>', c38)))
print("subs", subs)
todos = []
for cid, nome in subs:
    p = get(f"https://moodle.ifrs.edu.br/course/index.php?categoryid={cid}&perpage=all")
    cs = list(dict.fromkeys(re.findall(r'href="https://moodle\.ifrs\.edu\.br/course/view\.php\?id=(\d+)"[^>]*>([^<]{3,160})</a>', p)))
    print(cid, html.unescape(nome), len(cs), "subsubs", re.findall(r'categoryid=(\d+)">([^<]{2,60})</a>', p)[:3])
    todos += [(i, html.unescape(n), html.unescape(nome)) for i, n in cs]
print("total", len(todos))
def info(t):
    p = txt(get(f"https://moodle.ifrs.edu.br/course/info.php?id={t[0]}"))
    g = lambda k: (re.search(k + r":\s*(.{1,250}?)\s+(?:Carga-hor|Prazo m|P[úu]blico-alvo|Requisitos|M[óo]dulos|Metodologia|Institui|N[íi]vel|Idioma|P[áa]gina inicial)", p) or [None, ""])[1]
    return {"id": t[0], "t": t[1][:60], "cat": t[2], "ch": g("Carga-hor[áa]ria"), "pub": g("P[úu]blico-alvo"), "req": g("Requisitos"), "met": g("Metodologia"), "inst": g("Institui[çc][ãa]o"), "niv": g("N[íi]vel")}
amostra = todos[::max(1, len(todos)//60)][:60]
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(info, amostra))
print(collections.Counter(r["met"] for r in res)); print(collections.Counter(r["niv"] for r in res)); print(collections.Counter(r["inst"] for r in res).most_common(8))
print(collections.Counter(r["pub"][:70] for r in res).most_common(25))
for r in res[:8]: print(json.dumps(r, ensure_ascii=False))
