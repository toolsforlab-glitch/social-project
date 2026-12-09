"""Sonda temporária (T8, 9/12/2026): que regionais do Senac publicam editais na plataforma de ingresso? Percorre os ids."""
import json, re, urllib.request, concurrent.futures as cf
API = "https://cloud.plataforma.senac.br/portaisserver/api/PortalCandidato/inscricao/obter-dados-iniciais-inscricao/{}"
H = {"User-Agent": "Mozilla/5.0 EstudarDeGraca/1.0"}
def um(i):
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(API.format(i), headers=H), timeout=20).read())
    except Exception as e:  # noqa: BLE001
        return i, None, str(getattr(e, "code", type(e).__name__))
    v = re.sub(r"<[^>]+>", " ", ((d.get("detalhesEdital") or {}).get("dasVagas") or "") + " " + ((d.get("detalhesEdital") or {}).get("doPrograma") or ""))
    m = re.search(r"(\d{2}/\d{2}/\d{4})\s*a\s*(\d{2}/\d{2}/\d{4})", v)
    return i, d, (f"reg={d.get('regionalId')} uo={d.get('unidadeOperativaId')} tipo={d.get('tipoEdital')} indisp={d.get('inscricaoIndisponivel')} "
                  f"datas={m.groups() if m else '?'} | {re.sub(chr(32)+'+', ' ', d.get('nomeEdital') or '')[:110]}")
with cf.ThreadPoolExecutor(8) as ex:
    res = sorted(ex.map(um, range(1, 260)))
por = {}
for i, d, info in res:
    if d:
        por.setdefault(d.get("regionalId"), []).append(i)
        print(i, info)
print("ERROS:", [(i, info) for i, d, info in res if not d][:15], "...")
print("POR REGIONAL:", {k: (len(v), v[0], v[-1]) for k, v in por.items()})
