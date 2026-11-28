import re, urllib.request, ssl, sys, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from hosts import HOSTS
PAL = re.compile(r"slot\s?gacor|slot\s?777|slot88|slot\s?maxwin|slot\s?deposit|togel|rajabandot|judi\s?online|situs\s?toto|bandar\s?togel|sbobet|bokep|casino\s?online|deposit\s?5k|rtp\s?gacor|pragmatic\s?play|zeus\s?slot|bet365|apostas\s?online|cassino\s?online|jogo\s?do\s?tigrinho|fortune\s?tiger|viagra|cialis", re.I)
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
def ver(par):
    h, us = par
    out = []
    for u in ["https://" + h + "/"] + us:
        try:
            b = get(u)
        except Exception as e:
            out.append(f"  {u}: não abriu ({type(e).__name__})"); continue
        ms = list(PAL.finditer(b))
        if ms:
            i = ms[0].start()
            esc = bool(re.search(r"display\s*:\s*none|visibility\s*:\s*hidden|position\s*:\s*absolute;\s*left\s*:\s*-\d{3,}", b[max(0, i-3000):i], re.I))
            ctx = re.sub(r"\s+", " ", b[max(0, i-250):i+150])
            out.append(f"  !!! {u}: {len(ms)} ocorrências ({', '.join(sorted(set(m.group(0).lower() for m in ms))[:8])}); escondido perto: {esc} | {ctx}")
        else:
            out.append(f"  ok {u}")
    return h, out
with ThreadPoolExecutor(8) as ex:
    for h, out in ex.map(ver, sorted(HOSTS.items())):
        print("==", h); print("\n".join(out))
