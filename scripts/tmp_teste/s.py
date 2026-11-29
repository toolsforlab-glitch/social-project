import re, urllib.request, html
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
def txt(p):
    p = re.sub(r'(?s)<div[^>]*display:\s*none.*?</div>', ' ', p)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p))))
home = get("https://moodle.ifrs.edu.br/")
t = txt(home); print("HOME", len(home)); 
for m in re.finditer(r".{0,200}(gratuit|certificad|qualquer pessoa|sem custo|inscri).{0,200}", t, re.I): print("  >>", m.group(0)[:400])
print("CATS", sorted(set(re.findall(r'course/index\.php\?categoryid=(\d+)[^>]*>([^<]{2,80})<', home)))[:60])
c34 = get("https://moodle.ifrs.edu.br/course/index.php?categoryid=34&perpage=all")
print("\nCAT34", len(c34)); print(txt(c34)[:1500])
ids = re.findall(r'course/view\.php\?id=(\d+)[^>]*>([^<]{3,120})<', c34)
print("cursos", len(ids), ids[:10])
subs = sorted(set(re.findall(r'categoryid=(\d+)[^>]*>([^<]{2,80})<', c34)))
print("subcats", subs[:40])
if ids:
    for cid, _ in ids[:2]:
        for u in (f"https://moodle.ifrs.edu.br/course/info.php?id={cid}", f"https://moodle.ifrs.edu.br/course/view.php?id={cid}", f"https://moodle.ifrs.edu.br/enrol/index.php?id={cid}"):
            p = get(u); tt = txt(p)
            print("\n===", u, len(p)); print(tt[tt.find("Resumo") if "Resumo" in tt else 0:][:1500])
