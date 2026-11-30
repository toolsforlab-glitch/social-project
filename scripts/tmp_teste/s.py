import re, urllib.request, html
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)
    return r.read().decode("utf-8", "replace")
u = "https://firjansenai.com.br/sobre/conheca-a-firjan-senai/editais-gratuitos"
t = get(u)
corpo = re.sub(r"(?s)<(script|style|header|footer|nav)[^>]*>.*?</\1>", " ", t)
txt = html.unescape(re.sub(r"<[^>]+>", "\n", corpo))
linhas = [" ".join(l.split()) for l in txt.splitlines() if l.strip()]
i = next((k for k, l in enumerate(linhas) if "dital" in l), 0)
print("\n".join(linhas[max(i-5,0):i+120]))
print("----- LINKS")
for h, a in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', corpo, re.S):
    a = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", a)).split())
    if re.search(r"pdf|edital|inscri|data/files|gratu", h + a, re.I):
        print(a[:90], "=>", h[:160])
