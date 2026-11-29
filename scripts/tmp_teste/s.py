import ssl, urllib.request, socket
for host in ["www.senar-rs.com.br", "senar-rs.com.br"]:
    try: print(host, "DNS", socket.gethostbyname_ex(host))
    except Exception as e: print(host, "DNS ERRO", e)
    for u in [f"https://{host}/o-senar", f"http://{host}/o-senar"]:
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120"}), timeout=30)
            print(u, r.status, r.geturl(), len(r.read()))
        except Exception as e:
            print(u, "ERRO", repr(e)[:300])
