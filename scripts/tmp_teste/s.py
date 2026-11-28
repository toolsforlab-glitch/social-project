import re, urllib.request, html
req = urllib.request.Request("https://materiais.sesisc.org.br/matriculas-eja", headers={"User-Agent": "Mozilla/5.0"})
b = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", b))))
for m in re.finditer(r"gratu|sem custo|valor|R\$|mensalidade|pago|investimento|idade|anos", t, re.I):
    print("...", t[max(0, m.start()-200):m.start()+200])
print("FIM", t[5000:9000])
