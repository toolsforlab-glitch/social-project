"""Temporário (18/12/2026): visitas por hora e por 10 min, do contador próprio, para ver se o perfil «em serra» é gargalo."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import acessos

def q(sql):
    r = acessos.consultar(sql)
    return r if isinstance(r, list) else (r or {}).get("data", r)

print("== visitas por hora (Brasília), últimos 6 dias ==")
for l in q("SELECT formatDateTime(toStartOfHour(timestamp - INTERVAL '3' HOUR), '%Y-%m-%d %H') AS h, blob1 AS a, "
           "SUM(_sample_interval) AS n FROM estudar_acessos WHERE timestamp >= NOW() - INTERVAL '6' DAY "
           "AND blob1 IN ('visita','acesso','inscricao') GROUP BY h, a ORDER BY h"):
    print(l)
print("== visitas por 10 min, últimas 30 h ==")
for l in q("SELECT formatDateTime(toStartOfInterval(timestamp - INTERVAL '3' HOUR, INTERVAL '10' MINUTE), '%Y-%m-%d %H:%M') AS m, "
           "SUM(_sample_interval) AS n FROM estudar_acessos WHERE timestamp >= NOW() - INTERVAL '30' HOUR "
           "AND blob1 = 'visita' GROUP BY m ORDER BY m"):
    print(l)
