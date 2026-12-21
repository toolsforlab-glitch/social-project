"""Passo temporário (21/12/2026, pedido do responsável; apagar depois de rodar, regra T8).

No cartão da lista, o «Em resumo» mostra só 2 linhas. Em alguns cursos de título genérico («Cursos técnicos a distância»,
«Cursos gratuitos de qualificação da Fundação Bradesco em …»), os nomes dos cursos ficavam depois do «ler mais».
Aqui as descrições passam a começar pelos nomes dos cursos, sem mudar o conteúdo.
"""
import re

from base import Base, hoje_iso

BRADESCO = re.compile(
    r"^Cursos curtos de qualificação profissional \(Formação Inicial e Continuada, FIC\), gratuitos e presenciais, "
    r"na escola da Fundação Bradesco (em .+?)\. Catálogo da escola em (\d\d/\d\d/\d{4}) \((\d+) cursos?\): (.+?)\.(\s.*)?$", re.S)

POR_ID = {
    "C-6906e86e": ("Cursos técnicos a distância do IF Baiano (Campus Uruçuca) para quem já terminou o ensino médio: ",
                   "Técnico em Vendas (12 meses), Técnico em Secretaria Escolar e Técnico em Informática (18 meses), a distância, "
                   "para quem já terminou o ensino médio. São vagas que sobraram nos cursos do IF Baiano (Campus Uruçuca). Há um "
                   "encontro presencial por semana no polo, e a matrícula é feita por ordem de chegada, até 05/02/2027."),
    "C-11ae08fa": ("Cursos técnicos a distância do IF Baiano (Campus Xique-Xique) para quem já terminou o ensino médio: ",
                   "Técnico em Informática, Multimeios Didáticos, Secretaria Escolar e Vendas (polos de Central, Ipupiara e "
                   "Xique-Xique) e Técnico em Redes de Computadores (Ipupiara), a distância, para quem já terminou o ensino médio. "
                   "São vagas que sobraram nos cursos do IF Baiano (Campus Xique-Xique). Não há prova: a vaga é de quem se "
                   "inscreve primeiro. As inscrições vão até 02/02/2027 e as aulas devem começar a 15/02/2027."),
    "C-0fd22676": ("Cursos técnicos a distância do IF Baiano (Campus Ribeira do Pombal) para quem já terminou o ensino médio: ",
                   "Técnico em Informática, Secretaria Escolar, Multimeios Didáticos e Vendas, a distância, para quem já terminou o "
                   "ensino médio, com 80% das aulas a distância e 20% presenciais nos polos de Ribeira do Pombal, Paripiranga e "
                   "Nova Soure. São 400 vagas do IF Baiano (Campus Ribeira do Pombal). A seleção é por manifestação de interesse e "
                   "a inscrição é gratuita, até 08/01/2027. As aulas devem começar a 22/02/2027."),
}
# troca só da primeira frase, mantendo o resto do texto
INICIO = {
    "C-6bd83298": ("Cursos de qualificação gratuitos e com certificado da Prefeitura de São Paulo, em todas as regiões da cidade: "
                   "cuidador de idosos, assistente administrativo, confeitaria, tortas e salgados, manicure, maquiagem, costura, "
                   "manutenção de computadores e celulares, logística, porteiro, programação (Java, .NET, PHP, React) e outros.",
                   "Cuidador de idosos, assistente administrativo, confeitaria, tortas e salgados, manicure, maquiagem, costura, "
                   "manutenção de computadores e celulares, logística, porteiro, programação (Java, .NET, PHP, React) e outros: "
                   "cursos de qualificação gratuitos e com certificado da Prefeitura de São Paulo, em todas as regiões da cidade."),
    "C-eba6f1e5": ("Cursos gratuitos das escolas técnicas e centros de ensino públicos do Distrito Federal, presenciais e a "
                   "distância. Há formação técnica (saúde, administração, informática e outras áreas) e qualificação profissional "
                   "(beleza, costura, marcenaria, computadores, Libras e outras).",
                   "Formação técnica (saúde, administração, informática e outras áreas) e qualificação profissional (beleza, "
                   "costura, marcenaria, computadores, Libras e outras), gratuitas, nas escolas técnicas e centros de ensino "
                   "públicos do Distrito Federal, presenciais e a distância."),
}


def main():
    base = Base()
    nota = f"{hoje_iso()}: descrição reordenada para começar pelos nomes dos cursos (o cartão mostra só 2 linhas; pedido do responsável)."
    alteracoes, contas = [], {"bradesco": 0, "id": 0, "inicio": 0}
    for r in base.tabela("Cursos"):
        d = r.get("Descrição") or ""
        novo = None
        m = BRADESCO.match(d) if r.get("Título", "").startswith("Cursos gratuitos de qualificação da Fundação Bradesco") else None
        if m:
            end, data, n, lista, resto = m.groups()
            novo = (f"{n} {'curso gratuito e presencial' if n == '1' else 'cursos gratuitos e presenciais'}: {lista}. São cursos "
                    f"curtos de qualificação profissional (Formação Inicial e Continuada, FIC), na escola da Fundação Bradesco "
                    f"{end}. Catálogo da escola em {data}.") + (resto or "")
            contas["bradesco"] += 1
        elif r.get("ID") in POR_ID and d.startswith(POR_ID[r["ID"]][0]):
            novo = POR_ID[r["ID"]][1]
            contas["id"] += 1
        elif r.get("ID") in INICIO and d.startswith(INICIO[r["ID"]][0]):
            novo = INICIO[r["ID"]][1] + d[len(INICIO[r["ID"]][0]):]
            contas["inicio"] += 1
        if novo and novo != d:
            notas = (r.get("Notas") or "").rstrip()
            alteracoes.append((r["_linha"], {"Descrição": novo, "Notas": (notas + "\n" if notas else "") + nota}))
    base.atualizar("Cursos", alteracoes)
    print(f"Descrições reordenadas: {len(alteracoes)} ({contas}).")


if __name__ == "__main__":
    main()
