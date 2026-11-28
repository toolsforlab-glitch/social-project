import subprocess, re, urllib.request, certifi, ssl
h = "www2.ifsul.edu.br"
leaf = subprocess.run(f"echo | openssl s_client -connect {h}:443 -servername {h} 2>/dev/null | openssl x509", shell=True, capture_output=True, text=True).stdout
open("/tmp/leaf.pem","w").write(leaf)
info = subprocess.run("openssl x509 -in /tmp/leaf.pem -noout -text", shell=True, capture_output=True, text=True).stdout
aia = re.findall(r"CA Issuers - URI:(\S+)", info); print("AIA", aia)
der = urllib.request.urlopen(aia[0], timeout=30).read(); open("/tmp/int.der","wb").write(der)
subprocess.run("openssl x509 -inform DER -in /tmp/int.der -out /tmp/int.pem 2>/dev/null || cp /tmp/int.der /tmp/int.pem", shell=True)
open("/tmp/bundle.pem","w").write(open(certifi.where()).read() + "\n" + open("/tmp/int.pem").read())
ctx = ssl.create_default_context(cafile="/tmp/bundle.pem")
for k, u in [("SAPIRANGA", "https://www2.ifsul.edu.br/vestibular-2027-1/editais/item/download/13150_3f0a17b465a0317c6f5fcdb3e54a47b5"), ("CHARQUEADAS", "https://www2.ifsul.edu.br/vestibular-2027-1/editais/item/download/13146_eb48cd51e175b6844c116ae347ead2bf")]:
    d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=ctx).read()
    open(f"/tmp/{k}.pdf","wb").write(d)
    t = subprocess.run(["pdftotext","-layout",f"/tmp/{k}.pdf","-"],capture_output=True,text=True).stdout
    t = re.sub(r"[ \t]{2,}", "  ", t); t = re.sub(r"\n\s*\n", "\n", t)
    print("=====", k, len(d)); print(t[:22000])
