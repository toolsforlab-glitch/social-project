import re, urllib.request, html
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERRO {type(e).__name__}: {e}"
def txt(p):
    p = re.sub(r'(?is)<div[^>]*display\s*:\s*none.*?</div>', ' ', p)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", p))))
t = txt(get("https://moodle.ifrs.edu.br/course/info.php?id=10640")); i = t.find("Sumário Sustent")
print(t[i:i+2500])
p = get("https://moodle.ifrs.edu.br/course/index.php?categoryid=149&perpage=all")
i = p.find("10640"); print("\nLISTA", txt(p[i-200:i+3000])[:1500])
home = get("https://moodle.ifrs.edu.br/")
faq = re.findall(r'href="([^"]+)"[^>]*>\s*Perguntas Frequentes', home); print("\nFAQ link", faq)
if faq:
    f = txt(get(faq[0])); print(len(f))
    for m in re.finditer(r".{0,250}(gratuit|inscri|matr[íi]cula|qualquer pessoa|prazo|turma|certificad).{0,250}", f, re.I): print("  >>", m.group(0)[:500])
