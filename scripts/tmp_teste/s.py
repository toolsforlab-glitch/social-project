import re, urllib.request, html
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
def tx(b): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b)))).strip()
for u in ["https://moodle.ifrs.edu.br/", "https://moodle.ifrs.edu.br/course/index.php?categoryid=34", "https://moodle.ifrs.edu.br/course/index.php?categoryid=79", "https://moodle.ifrs.edu.br/course/view.php?id=10438"]:
    b = get(u)
    i = b.lower().find("slot gacor")
    print("=====", u, "spam:", i >= 0, "| nº de 'slot':", b.lower().count("slot"))
    if i >= 0: print("   contexto HTML:", b[max(0,i-600):i+100].replace("\n", " ")[:800])
    if "categoryid=79" in u:
        print(tx(b)[:3000])
        print(re.findall(r'course/view\.php\?id=\d+', b)[:30])
