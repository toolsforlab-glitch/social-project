"""Sonda temporária (T8, 9/12/2026): os editais do PSG 2027 do Senac PB abrem a partir do GitHub? Mostra o texto."""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comum import baixar
import html as H
def linhas(h):
    h = re.sub(r"(?i)<br\s*/?>|</(p|li|tr|div|h\d)>", "\n", h)
    h = re.sub(r"(?i)</t[dh]>", " | ", h)
    t = H.unescape(re.sub(r"<[^>]+>", "", h))
    return "\n".join(re.sub(r"[ \t\xa0]+", " ", l).strip() for l in t.splitlines() if l.strip())
pag = baixar("https://pb.senac.br/programa-senac-de-gratuidade/", timeout=60).decode("utf-8", "replace")
ids = sorted(set(re.findall(r"cadastrar-inscricao/(\d+)/(\d+)", pag)))
print("editais na página:", ids)
for e, u in ids:
    url = f"https://cloud.plataforma.senac.br/portaisserver/api/PortalCandidato/inscricao/obter-dados-iniciais-inscricao/{e}"
    try:
        d = json.loads(baixar(url, timeout=60).decode("utf-8", "replace"))
    except Exception as ex:  # noqa: BLE001
        print(f"=== {e}: ERRO {type(ex).__name__} {ex}"); continue
    print(f"=== {e}/{u}: {d.get('nomeEdital')} | indisponível={d.get('inscricaoIndisponivel')} bloquear={d.get('deveBloquearNovasInscricoes')} tipo={d.get('tipoEdital')}")
    for k, v in (d.get("detalhesEdital") or {}).items():
        if v:
            t = linhas(v)
            print(f"--- {k}\n{t}")
