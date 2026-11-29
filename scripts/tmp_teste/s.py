import re, urllib.request, uuid
def post(regiao):
    b = uuid.uuid4().hex
    corpo = (f"--{b}\r\nContent-Disposition: form-data; name=\"regiao\"\r\n\r\n{regiao}\r\n--{b}--\r\n").encode()
    req = urllib.request.Request("https://sistemafaesc.com.br/senar/agenda-de-treinamentos/dados-regiao", data=corpo,
                                 headers={"User-Agent": "Mozilla/5.0", "Content-Type": f"multipart/form-data; boundary={b}"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
h = post("oeste")
print(len(h)); print(h[:3000])
tot = 0
for r in ["extremoOeste", "oeste", "norte", "meioOeste", "planaltoSerrano", "valeDoItajai", "sul"]:
    try:
        x = post(r); n = len(re.findall(r"<tr", x)); tot += n; print(r, len(x), n)
    except Exception as e:
        print(r, "ERRO", e)
print("total tr", tot)
c = urllib.request.urlopen(urllib.request.Request("https://cnabrasil.org.br/senar/atuacao/formacao-profissional", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8","replace")
print("CNA frase:", "Todas as ofertas são gratuitas" in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)))
