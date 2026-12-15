"""Temporário (T8, 15/12/2026): fecha pendências da vigia já tratadas ou falsas. Apagar depois."""
import os, sys
sys.path.insert(0, os.getcwd())
from base import PENDENCIAS, Base, sim
H = "2026-12-15"
REGRAS = [
 ("Programa Vencer", "a página diz «INSCRIÇÕES ENCERRADAS» desde 01/12 (3.ª edição fechada, C-09b3246d Expirado); a vigia passou a procurar «ENCERRADAS»."),
 ("SENAI Paraná (cursos técnicos gratuitos", "página lida no Chrome: o edital 2027 está nas chamadas para matrícula (2.ª chamada até 17/12; 1.ª entrada até 31/01/2027), sem edital novo; a vigia passou a procurar «Baixar lista de convocados»."),
 ("Senac Tocantins (PSG; sem lista pública)", "a notícia das 500 vagas só saiu em jornais; a página oficial do PSG não lista turmas (F4). A vigia já não reabre a mesma notícia (lista de notícias vistas)."),
 ("Senac Tocantins (PSG): a lista de cursos não abriu", "tratado no Chrome a 03/12 e 08/12; o leitor senac_to.py voltou a ler a lista."),
 ("EJA – Paraná", "a matrícula na EJA do Paraná acabou a 11/12 (C-4549402b)."),
 ("EJA – Rio Grande do Norte", "já tratado (C-18821eaa, edital 68/2026)."),
 ("EJA – Amapá", "sem página oficial do SESI AP com o período de inscrição (só jornais, F4)."),
 ("EJA – Roraima", "o CadEJA é um cadastro de interesse, sem período de matrícula nem escolas; nada a criar."),
 ("EJA – Mato Grosso do Sul", "sem página oficial da Prefeitura de Nova Andradina (só jornal, F4)."),
 ("EJA – Espírito Santo", "já tratado (C-f5d81058)."),
 ("EJA – Acre", "a notícia de 14/12 é a renovação de matrícula de quem já estuda; a da EJA do SESI em Rio Branco só saiu em jornal, sem página oficial (F4)."),
 ("Senac Paraíba (Seleção PSG no catálogo de matrículas): apareceram", "falso alarme: a resposta é {turmas, avisos} e a vigia contava as 2 chaves; as 179 turmas da lista são todas com vagas «Comercial» (pagas). A vigia passou a contar só turmas com PSG ou gratuidade."),
 ("IF Baiano (notícias de cursos FIC e inscrições): página nova «ProfEPT", "mestrado: fica fora (E11). A vigia do IF Baiano passou a ignorar títulos de graduação e pós-graduação."),
 ("IF Baiano (notícias de cursos FIC e inscrições): página nova «Campus Governador Mangabeira", "pós-graduação: fica fora (E11)."),
 ("IF Baiano (notícias de cursos FIC e inscrições): página nova «IF Baiano oferta 72 vagas em cursos superiores", "cursos superiores: ficam fora (E11)."),
 ("«Cabeleireiro» (C-14117737)", "as turmas do Senac Cedro e do Senac Juazeiro do Norte vinham sem cidade; preenchidas à mão (20 turmas do Senac CE: Iguatu, Maranguape, Cedro, Juazeiro do Norte) e turmas.py passou a usar o nome da unidade quando é um município do Ceará."),
]
base = Base()
alts, usados = [], set()
for r in base.tabela(PENDENCIAS):
    p = r.get("Problema") or ""
    if sim(r.get("Feito")) or not p.strip():
        continue
    for chave, nota in REGRAS:
        if chave in p:
            notas = ((r.get("Notas") or "").strip() + f"\n{H}: {nota}").strip()
            alts.append((r["_linha"], {"Feito": "TRUE", "Visto pela última vez": H, "Notas": notas}))
            usados.add(chave)
            break
base.atualizar(PENDENCIAS, alts)
print(f"fechadas: {len(alts)}; chaves sem linha: {[c for c, _ in REGRAS if c not in usados]}")
