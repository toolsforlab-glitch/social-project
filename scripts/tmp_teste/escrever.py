"""Passo temporário (T8, 12/12/2026): vagas de cada um dos 61 cursos do IFCE (Seleção Complementar 2027.1, Edital
26/2026), do Anexo I do edital (https://qselecao.ifce.edu.br/download.aspx?cod_arquivo_download=75817, lido no
navegador). 33 cursos só têm cadastro de reserva («CR»): a descrição diz isso claramente. Nos cursos a distância (EaD),
a descrição ganha os dias dos encontros, do mesmo anexo. Apagar logo a seguir."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import Base

HOJE = "2026-12-12"
ANEXO = "https://qselecao.ifce.edu.br/download.aspx?cod_arquivo_download=75817"
CR = "CR"
# (campus, tipo, curso como no título do site) -> vagas («CR» = só cadastro de reserva)
VAGAS = {
    ("Aracati", "Subsequente", "Guia de Turismo"): 5,
    ("Baturité", "Subsequente", "Administração"): CR, ("Baturité", "Subsequente", "Eventos (EaD)"): 22,
    ("Baturité", "Subsequente", "Panificação"): 1,
    ("Canindé", "Integrado", "Eletrônica"): CR, ("Canindé", "Integrado", "Eventos"): CR,
    ("Canindé", "Subsequente", "Informática"): 25,
    ("Cedro", "Integrado", "Eletrotécnica (PROEJA)"): 20, ("Cedro", "Subsequente", "Administração (EaD)"): 5,
    ("Crato", "Integrado", "Agroindústria"): CR, ("Crato", "Integrado", "Agropecuária"): CR,
    ("Crato", "Integrado", "Informática para Internet"): CR, ("Crato", "Integrado", "Lazer"): CR,
    ("Crato", "Subsequente", "Agropecuária"): CR,
    ("Guaramiranga", "Integrado", "Gastronomia"): 17, ("Guaramiranga", "Subsequente", "Administração (EaD)"): CR,
    ("Guaramiranga", "Subsequente", "Manutenção e Suporte em Informática"): 13,
    ("Itapipoca", "Integrado", "Edificações"): CR, ("Itapipoca", "Integrado", "Informática"): CR,
    ("Itapipoca", "Integrado", "Mecânica"): CR, ("Itapipoca", "Subsequente", "Edificações"): CR,
    ("Itapipoca", "Subsequente", "Mecânica"): CR,
    ("Iguatu", "Subsequente", "Agroindústria"): 29, ("Iguatu", "Subsequente", "Agropecuária"): 27,
    ("Iguatu", "Subsequente", "Comércio"): 12, ("Iguatu", "Subsequente", "Informática"): 13,
    ("Iguatu", "Subsequente", "Nutrição e Dietética"): 16,
    ("Jaguaribe", "Integrado", "Automação Industrial"): CR, ("Jaguaribe", "Integrado", "Eletromecânica"): CR,
    ("Jaguaribe", "Integrado", "Informática para Internet"): CR, ("Jaguaribe", "Subsequente", "Eletromecânica"): 23,
    ("Jaguaruana", "Subsequente", "Administração"): 22, ("Jaguaruana", "Subsequente", "Computação Gráfica"): 19,
    ("Jaguaruana", "Subsequente", "Informática"): 16,
    ("Juazeiro do Norte", "Subsequente", "Geoprocessamento"): 28,
    ("Juazeiro do Norte", "Subsequente", "Sistemas de Energia Renovável"): 19,
    ("Limoeiro do Norte", "Subsequente", "Informática para Internet (EaD)"): 10,
    ("Limoeiro do Norte", "Subsequente", "Meio Ambiente"): 10, ("Limoeiro do Norte", "Subsequente", "Panificação"): 10,
    ("Maranguape", "Subsequente", "Restaurante e Bar (EaD)"): 8,
    ("Mombaça", "Integrado", "Administração"): CR, ("Mombaça", "Integrado", "Informática"): CR,
    ("Paracuru", "Subsequente", "Informática para Internet (EaD)"): CR, ("Paracuru", "Subsequente", "Meio Ambiente"): CR,
    ("Paracuru", "Subsequente", "Redes de Computadores"): CR,
    ("Pecém", "Subsequente", "Automação Industrial"): CR, ("Pecém", "Subsequente", "Eletromecânica"): CR,
    ("Pecém", "Subsequente", "Eletrotécnica"): CR, ("Pecém", "Subsequente", "Química"): CR,
    ("Sobral", "Subsequente", "Agroindústria"): CR, ("Sobral", "Subsequente", "Agropecuária"): CR,
    ("Sobral", "Subsequente", "Eletrotécnica"): CR, ("Sobral", "Subsequente", "Mecânica"): CR,
    ("Sobral", "Subsequente", "Meio Ambiente"): CR, ("Sobral", "Subsequente", "Panificação"): CR,
    ("Sobral", "Subsequente", "Segurança do Trabalho"): CR,
    ("Tauá", "Integrado", "Agroindústria (EJA)"): 38, ("Tauá", "Subsequente", "Informática para Internet"): 8,
    ("Umirim", "Integrado", "Agropecuária"): 52, ("Umirim", "Integrado", "Informática"): 32,
    ("Umirim", "Subsequente", "Agropecuária"): 20,
}
ENCONTROS = {
    ("Baturité", "Eventos (EaD)"): "Encontros presenciais e on-line durante a semana, à noite.",
    ("Cedro", "Administração (EaD)"): "Encontros presenciais às quartas-feiras à noite; encontros on-line durante a semana, à noite.",
    ("Guaramiranga", "Administração (EaD)"): "Encontros presenciais às quartas-feiras à noite; encontros on-line durante a semana, à noite.",
    ("Limoeiro do Norte", "Informática para Internet (EaD)"): "Encontros presenciais e on-line durante a semana, à noite.",
    ("Maranguape", "Restaurante e Bar (EaD)"): "Encontros presenciais aos sábados, de dia; encontros on-line às terças-feiras à noite.",
    ("Paracuru", "Informática para Internet (EaD)"): "Encontros presenciais e on-line durante a semana, à tarde.",
}
TITULO = re.compile(r"^Técnico (Integrado|Subsequente) em (.+) – IFCE campus (.+) \(Seleção Complementar 2027\.1\)$")
SOBRA = "São vagas que sobraram (Seleção Complementar 2027.1, Edital 26/2026)."

base = Base()
alts, vistos = [], set()
for r in base.tabela("Cursos"):
    m = TITULO.match(r.get("Título", ""))
    if not m or r.get("Estado") != "Publicado":
        continue
    tipo, curso, campus = m.group(1), m.group(2), m.group(3)
    chave = (campus, tipo, curso)
    assert chave in VAGAS, chave
    vistos.add(chave)
    v, d = VAGAS[chave], r.get("Descrição", "")
    assert SOBRA in d, r["ID"]
    if v == CR:
        frase = ("É da Seleção Complementar 2027.1 (Edital 26/2026), mas neste curso o edital só abre cadastro de reserva: "
                 "não há vaga imediata, e quem for sorteado só é chamado se abrir uma vaga.")
    else:
        frase = f"São {v} vaga{'s' if v > 1 else ''} que sobraram (Seleção Complementar 2027.1, Edital 26/2026)."
    d = d.replace(SOBRA, frase)
    enc = ENCONTROS.get((campus, curso))
    if enc and enc not in d:
        d = d.replace(frase, enc + " " + frase)
    falta = ("A notícia e o edital lidos não dizem se há certificado nem quando começam as aulas."
             + (" Só cadastro de reserva (Anexo I do edital)." if v == CR else ""))
    alts.append((r["_linha"], {"Descrição": d, "O que falta confirmar": falta,
                               "Notas": (r.get("Notas", "") + f"\n{HOJE}: vagas do Anexo I do edital ({ANEXO}), lido no "
                                         f"navegador: {'só cadastro de reserva' if v == CR else str(v) + ' vagas'}.").strip()}))
faltam = set(VAGAS) - vistos
assert not faltam, faltam
assert len(alts) == 61, len(alts)
base.atualizar("Cursos", alts)
base.guardar()
print(len(alts), "cursos do IFCE atualizados;", sum(1 for k in VAGAS if VAGAS[k] == CR), "só com cadastro de reserva")
