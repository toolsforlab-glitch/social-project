"""Temporário (28/11/2026): turmas gratuitas do PSG do Senac Paraná, 1.º semestre de 2027, lidas pelo Claude no Chrome.

O site pr.senac.br recusa o GitHub (403) e, com a VPN do Brasil, as páginas de cursos dão «An error occurred on the
server.»; os PDFs abrem (lidos dentro da página com o leitor de PDF em JavaScript, regra T18):
- Edital 004/2026 (100% PSG, técnicos): cursos/contratos/2027_01/Edital_PSG_2027-1.pdf + Anexo_IV_PSG_2027-1.pdf;
- Edital 003/2026 (misto, técnicos e especializações técnicas; 2 vagas gratuitas por turma):
  cursos/contratos/2027_01/Edital_misto_2027-1.pdf + Anexo_IV_misto_2027-1.pdf.
Inscrições de 13/10/2026 a 12/03/2027 (matrícula até 26/02/2027; depois, lista de espera), por ordem de inscrição,
no site do Senac PR ou na unidade. As especializações técnicas (pedem o Técnico em Enfermagem concluído) ficaram fora.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import HISTORICO, VERIFICACAO_INICIAL, Base, carregar_config, registo_historico  # noqa: E402
from turmas import ABA, garantir_aba, hoje_ceara, id_curso, id_turma, necessidades  # noqa: E402

B = "https://www.pr.senac.br/cursos/contratos/2027_01/"
ED = {"004": (B + "Edital_PSG_2027-1.pdf", B + "Anexo_IV_PSG_2027-1.pdf", "Edital de Processo Seletivo nº 004/2026",
              "a abertura das inscrições para o Processo Seletivo destinado à concessão de vagas gratuitas em cursos de Educação "
              "Profissional Técnica de Nível Médio"),
      "003": (B + "Edital_misto_2027-1.pdf", B + "Anexo_IV_misto_2027-1.pdf", "Edital de Processo Seletivo nº 003/2026",
              "a abertura das inscrições para o Processo Seletivo destinado à concessão de vagas gratuitas em cursos de Educação "
              "Profissional Técnica de Nível Médio e Especialização Técnica de Nível Médio, para ingresso em turmas do 1º semestre de 2027")}
ENTIDADE = "Senac Paraná (Programa Senac de Gratuidade)"
MARCA = "lida no Chrome por Claude a 28/11/2026, no PDF oficial (o site recusa o GitHub)"
F_ORDEM = "As vagas serão preenchidas por ordem de inscrição dos candidatos selecionados"
F_RENDA = "Possuir renda familiar per capita de até 2 (dois) salários-mínimos federais, atestada mediante autodeclaração do candidato."
F_PERIODO = "ocorrerá de 13 de outubro de 2026 a 12 de março de 2027"
F_MOMENTO = "Participar do “Momento Presencial para Apresentação do Curso”"


def titulo(t):
    t = t.title().replace(" Em ", " em ").replace(" De ", " de ").replace(" Do ", " do ").replace(" Da ", " da ")
    return t.replace("Óptica", "Óptica").replace("Inteligência Artificial", "Inteligência Artificial")


def iso(d):
    return f"{d[6:]}-{d[3:5]}-{d[:2]}"


def main():
    base = Base()
    carregar_config(base)
    garantir_aba(base)
    hoje = hoje_ceara()
    linhas = [l.rstrip("\n").split("\t") for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "senac_pr_dados.tsv"), encoding="utf-8") if l.strip()]
    ids = {r.get("ID") for r in base.tabela("Cursos")}
    turmas_ex = {t.get("Link da turma") for t in base.tabela(ABA)}
    cursos, novas = {}, []
    # cada curso aponta para o anexo do edital 004 (mais vagas) se tiver turma lá; senão para o do 003
    tem004 = {titulo(l[3]) for l in linhas if l[0] == "004"}
    for ed, uni, cid, curso, ch, mod, idade, esc, cod, turno, ini, fim, horario, vagas in linhas:
        t = titulo(curso)
        ed_curso = "004" if t in tem004 else "003"
        link_curso = ED[ed_curso][1]
        cid_ = id_curso(link_curso, t)
        if t not in cursos and cid_ not in ids:
            reqs = [f"Idade mínima: {idade} anos" + (" (obrigatório ter 18 anos para a realização do estágio)" if "ENFERMAGEM" in curso else ""),
                    f"Escolaridade mínima: {esc}", "Renda familiar de até 2 salários mínimos por pessoa", "Morar no Paraná",
                    "Participar do «Momento Presencial para Apresentação do Curso» (obrigatório)"]
            cursos[t] = {
                "ID": cid_, "Estado": "Publicado", "Título": t, "Entidade": ENTIDADE, "Link": link_curso, "Local": "BR-PR",
                "Modalidade": "presencial", "País": "BR", "Região": "Paraná", "Cidade": "", "Descrição": "", "Origem da descrição": "",
                "Necessidades": necessidades("", t), "Perfis": "todos", "Condição de acesso": "", "Requisitos": "\n".join(reqs),
                "Certificado": "desconhecido", "Inscrições até": "2027-02-26", "Início": "2027-03-09", "Duração": f"{ch} horas",
                "Link verificado": "SIM", "Primeiro visto": hoje, "Última verificação": hoje, "Origem": "turmas",
                "Notas": ("Curso técnico gratuito pelo Programa Senac de Gratuidade, para o 1.º semestre de 2027. Inscrições até 12/03/2027 "
                          "(matrículas até 26/02/2027; depois, lista de espera), por ordem de inscrição. O anexo do edital diz o número de vagas gratuitas de cada turma."),
                "Como me inscrever": ("1. Veja no anexo do edital a turma, a unidade e as vagas gratuitas.\n"
                                      "2. Inscreva-se no site do Senac Paraná (www.pr.senac.br) ou na unidade onde é a turma.\n"
                                      "3. A vaga é pela ordem de inscrição: inscreva-se cedo.\n"
                                      "4. Vá ao «Momento Presencial para Apresentação do Curso» (obrigatório) e leve os documentos para a matrícula "
                                      "(identidade, CPF, histórico ou declaração escolar, comprovante de residência)."),
                **VERIFICACAO_INICIAL,
                "Nota da verificação": f"{hoje}: curso criado a partir dos editais 003 e 004/2026 do PSG do Senac Paraná, {MARCA}.",
                "Situação das inscrições": "Aberto", "Verificar automaticamente": "FALSE",
                "Evidência": " | ".join([
                    f"gratuito: «{ED[ed_curso][3]}» ({ED[ed_curso][0]}; {MARCA})",
                    f"data: «{F_PERIODO}» ({ED[ed_curso][0]}, item 7.1)",
                    f"vagas: «{F_ORDEM}» ({ED[ed_curso][0]}, item 4.2)",
                    f"renda: «{F_RENDA}» ({ED['004'][0]}, item 3.1.2)"])[:1500],
                "Campos comprovados": "gratuito, data, abertura, vagas, renda",
                "Renda máxima": "Renda familiar de até 2 salários mínimos por pessoa", "O que falta confirmar": ""}
        curso_id = cursos[t]["ID"] if t in cursos else cid_
        link_t = f"{ED[ed][1]}#turma-{re.sub(r'[^a-z0-9]+', '-', uni.lower())}-{cod}"
        if link_t in turmas_ex:
            continue
        n_vagas = re.match(r"\d+", vagas).group(0)
        aviso = " O anexo escreve «25 (duas)»: confirme na unidade." if "duas" in vagas and n_vagas != "2" else ""
        novas.append({
            "ID": id_turma(link_t), "Curso": curso_id, "Estado": "Publicado", "Título na fonte": curso, "Unidade na fonte": f"UEPT {uni}",
            "Cidade": cid, "Unidade": "", "Link da turma": link_t, "Link de matrícula": "https://www.pr.senac.br", "Início": iso(ini), "Fim": iso(fim),
            "Horário": turno, "Dias": horario, "Carga horária": f"{ch} horas", "Vagas": n_vagas, "Prazo de inscrição": "2027-02-26",
            "Idade mínima": idade, "Escolaridade": esc, "Documentos": "",
            "Mais informações": (f"Turma {cod} na UEPT {uni} ({mod.lower()}). Vagas gratuitas: {vagas}.{aviso} Edital {ed}/2026 do PSG do Senac Paraná; "
                                 f"inscrições até 12/03/2027 (matrículas até 26/02/2027)."),
            "Situação": "Aberta", "Primeiro visto": hoje, "Última verificação": hoje, "Falhas seguidas": 0,
            "Evidência": f"Anexo IV do edital {ed}/2026 ({ED[ed][1]}; {MARCA}): turma {cod}, UEPT {uni}, {curso}, período {ini} a {fim}, vagas gratuitas {vagas}",
            "Notas": "", "Auditoria": f"{hoje}: ok (lida no anexo oficial pelo Claude).", "Local na fonte": f"UEPT {uni}",
            "Modo de inscrição": "online ou presencial", "Vagas reservadas": ""})
    base.acrescentar("Cursos", list(cursos.values()))
    base.acrescentar(ABA, novas)
    if HISTORICO in base.abas():
        base.acrescentar(HISTORICO, [registo_historico(c, "Senac PR (navegador)", "Publicado", c, c["Link"]) for c in cursos.values()])
    base.guardar()
    print(f"Senac PR: {len(cursos)} cursos novos, {len(novas)} turmas novas.")
    for t, c in cursos.items():
        print("  +", t, "|", sum(1 for n in novas if n["Curso"] == c["ID"]), "turmas")


if __name__ == "__main__":
    main()
