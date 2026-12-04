"""Turmas dos cursos técnicos gratuitos do Senac RJ com o Governo do Estado (PROPAG), lidas no Chrome do responsável.
Sem Claude: este script só passa para a base o que a leitura no Chrome gravou.

Porquê (4/12/2026): o site recusa o GitHub e, até aqui, a tarefa diária atualizava o cartão à mão (prazo, início e
contagem, M12). O responsável pediu um leitor turma a turma, como o do Senac PR. O extrator
scripts/navegador/senac_rj.js corre numa página de www.rj.senac.br, lê o «var DATA = [...]» da lista de turmas e as
frases da página principal, e grava estado/navegador/senac_rj.txt (commit); este script corre no GitHub (passo
«senac_rj_navegador.py» do verificar.yml).

Regras:
- um só cartão para as turmas subsequentes (M8): C-65877a6d; a concomitante fechou a 30/10/2026 e fica fora (turmas
  concomitantes com início futuro só abrem uma pendência, porque a frase da matrícula diz «até 30/10/2026»);
- a matrícula é «enquanto houver vagas»: prazo = véspera do último início futuro; Início = o primeiro início futuro;
  sem turmas futuras, «Encerrado»;
- contagem M12: número de turmas subsequentes com início futuro, com a data da leitura;
- frases (gratuito, vagas, data, requisitos, ajuda, modalidade) conferidas por código no texto lido (I7); sem a frase da
  gratuidade não se altera nada;
- cidades pela unidade (M14), com a tabela UNIDADES; unidade desconhecida abre uma pendência e não entra;
- cartão revisto por pessoa ou oculto: não se mexe; a leitura tem de ter no máximo MAX_DIAS dias.
"""
import datetime
import os
import re
import sys

from base import Base, carregar_config, citacao_valida, registar_pendencia
from turmas import hoje_ceara

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(AQUI, "..", "estado", "navegador", "senac_rj.txt")
MAX_DIAS = 3
ID = "C-65877a6d"
LISTA = "https://www.rj.senac.br/curso-tecnico-gratuito/turmas"
PRINCIPAL = "https://www.rj.senac.br/curso-tecnico-gratuito"

# Unidade do Senac RJ → município (M14: sem bairros). Só unidades conferidas; uma nova abre pendência.
UNIDADES = {
    "Senac Santa Luzia": "Rio de Janeiro", "Senac Marechal Floriano": "Rio de Janeiro",
    "Senac Copacabana": "Rio de Janeiro", "Senac Tijuca": "Rio de Janeiro", "Senac Madureira": "Rio de Janeiro",
    "Senac Bangu": "Rio de Janeiro", "Senac Campo Grande": "Rio de Janeiro", "Senac Barra": "Rio de Janeiro",
    "Senac Botafogo": "Rio de Janeiro", "Senac Flamengo": "Rio de Janeiro", "Senac Méier": "Rio de Janeiro",
    "Senac Nova Friburgo": "Nova Friburgo", "Senac Santo Antônio Pádua": "Santo Antônio de Pádua",
    "Senac Três Rios": "Três Rios", "Senac Niterói": "Niterói", "Senac Nova Iguaçu": "Nova Iguaçu",
    "Senac Duque de Caxias": "Duque de Caxias", "Senac São Gonçalo": "São Gonçalo", "Senac Petrópolis": "Petrópolis",
    "Senac Teresópolis": "Teresópolis", "Senac Volta Redonda": "Volta Redonda", "Senac Resende": "Resende",
    "Senac Barra Mansa": "Barra Mansa", "Senac Macaé": "Macaé", "Senac Cabo Frio": "Cabo Frio",
    "Senac Angra dos Reis": "Angra dos Reis", "Senac Itaperuna": "Itaperuna", "Senac Valença": "Valença",
}

FRASES = {  # campo: frase da página oficial (conferida no texto lido)
    "gratuito": "Os cursos são totalmente gratuitos e não têm mensalidade, nas duas modalidades.",
    "vagas": "Não há prova nem sorteio.",
    "data": "Subsequente: as matrículas estão abertas desde 21/10/2026, enquanto houver vagas.",
    "requisitos": "Subsequente: quem já concluiu o Ensino Médio, em escola pública ou particular.",
    "ajuda": ("O aluno pode receber a Bolsa Permanência de R$ 400 e o Prêmio de Conclusão de Curso de R$ 1.000, de "
              "acordo com as diretrizes do programa EDUTEC."),
    "modalidade": "Todos os cursos são presenciais.",
}


def br(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""


def lista_pt(itens):
    itens = list(itens)
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1] if itens else ""


def ler():
    if not os.path.exists(FICHEIRO):
        return None
    dia, atualizado, texto, turmas = "", "", [], []
    for linha in open(FICHEIRO, encoding="utf-8").read().splitlines():
        p = [x.strip() for x in linha.split("|")]
        if p[0] == "#LIDO" and len(p) > 1:
            dia = p[1]
            m = re.search(r"atualizado=(\d{2}/\d{2}/\d{4})", linha)
            atualizado = m.group(1) if m else ""
        elif p[0] == "F" and len(p) >= 3:
            texto.append("|".join(p[2:]))
        elif p[0] == "T" and len(p) >= 10:
            turmas.append(dict(zip(["unidade", "curso", "carga", "ini", "fim", "turno", "horario", "dias", "tipo"], p[1:10])))
    return dia, atualizado, "\n".join(texto), turmas


def main():
    base = Base()
    carregar_config(base)
    hoje = hoje_ceara()
    lido = ler()
    if lido is None:
        print("Senac RJ: ainda não há leitura do Chrome (estado/navegador/senac_rj.txt).")
        return 0
    dia, atualizado, texto, turmas = lido
    try:
        idade = (datetime.date.fromisoformat(hoje) - datetime.date.fromisoformat(dia)).days
    except ValueError:
        idade = 999
    if idade > MAX_DIAS:
        print(f"Senac RJ: a última leitura no Chrome é de {dia or '?'} ({idade} dias). Nada alterado.")
        registar_pendencia(base, f"Senac RJ (PROPAG): a leitura no Chrome está atrasada (última: {dia or '?'}).",
                           "Se a tarefa do Chrome correu (computador ligado, Chrome aberto, VPN do Brasil).", LISTA,
                           origem="senac_rj_navegador.py")
        base.guardar()
        return 0
    provas = {c: f for c, f in FRASES.items() if citacao_valida(f, texto)}
    futuras = sorted((t for t in turmas if t["tipo"] == "S" and t["ini"] > hoje), key=lambda t: t["ini"])
    concomitantes = [t for t in turmas if t["tipo"] == "C" and t["ini"] > hoje]
    print(f"Senac RJ: leitura do Chrome de {dia} (página atualizada a {atualizado or '?'}): {len(turmas)} turmas, "
          f"{len(futuras)} subsequentes a começar, {len(concomitantes)} concomitantes a começar; "
          f"gratuidade {'conferida' if 'gratuito' in provas else 'NÃO conferida'}; frases conferidas: {', '.join(provas) or 'nenhuma'}.")
    if "gratuito" not in provas:
        registar_pendencia(base, "Senac RJ (PROPAG): a frase da gratuidade não apareceu na leitura do Chrome.",
                           "Se a página principal mudou o texto «Os cursos são totalmente gratuitos…».", PRINCIPAL,
                           origem="senac_rj_navegador.py")
        base.guardar()
        return 0
    if concomitantes:
        registar_pendencia(base, f"Senac RJ (PROPAG): {len(concomitantes)} turmas concomitantes com início futuro "
                                 f"(a partir de {br(concomitantes[0]['ini'])}).",
                           "Se a modalidade concomitante (alunos do ensino médio) reabriu as matrículas e precisa de cartão (I9).",
                           LISTA, origem="senac_rj_navegador.py")
    linha = next((r for r in base.tabela("Cursos") if (r.get("ID") or "").strip() == ID), None)
    if not linha:
        print(f"Senac RJ: o cartão {ID} não está na base. Nada alterado.")
        return 0
    if linha.get("Estado") == "Oculto" or (linha.get("Revisto por pessoa") or "").strip():
        print(f"Senac RJ: o cartão {ID} está oculto ou foi revisto por pessoa. Nada alterado.")
        base.guardar()
        return 0

    campos = {"Última verificação": hoje, "Turmas contadas em": dia, "O que se contou": "turmas",
              "Turmas abertas (cartão geral)": str(len(futuras))}
    if not futuras:
        campos["Situação das inscrições"] = "Encerrado"
        mudou = (linha.get("Situação das inscrições") or "") != "Encerrado"
        if mudou:
            campos["Notas"] = ((linha.get("Notas") or "").rstrip() +
                               f"\n{hoje}: leitura do Chrome de {dia}: nenhuma turma subsequente a começar; encerrado.").strip()
        base.atualizar("Cursos", [(linha["_linha"], campos)])
        base.guardar()
        print(f"Senac RJ: nenhuma turma subsequente a começar; cartão {'encerrado' if mudou else 'já estava encerrado'}.")
        return 0

    desconhecidas = sorted({t["unidade"] for t in futuras if t["unidade"] not in UNIDADES})
    for u in desconhecidas:
        registar_pendencia(base, f"Senac RJ (PROPAG): unidade «{u}» sem município conhecido.",
                           "Acrescentar a unidade e o município à tabela UNIDADES de scripts/senac_rj_navegador.py (M14).",
                           LISTA, origem="senac_rj_navegador.py")
    inicio, ultimo = futuras[0]["ini"], futuras[-1]["ini"]
    prazo = (datetime.date.fromisoformat(ultimo) - datetime.timedelta(days=1)).isoformat()
    por_cidade = {}
    for t in futuras:
        if t["unidade"] in UNIDADES:
            por_cidade.setdefault(UNIDADES[t["unidade"]], [])
            if t["unidade"] not in por_cidade[UNIDADES[t["unidade"]]]:
                por_cidade[UNIDADES[t["unidade"]]].append(t["unidade"])
    lugares = []  # «Santa Luzia e Marechal Floriano (Rio de Janeiro)», «Nova Friburgo»
    for cidade, unis in por_cidade.items():
        nomes = [u.replace("Senac ", "") for u in unis]
        lugares.append(cidade if len(nomes) == 1 and cidade != "Rio de Janeiro" else f"{lista_pt(nomes)} ({cidade})")
    cursos = list(dict.fromkeys(t["curso"].replace("Técnico em ", "") for t in futuras))
    datas = list(dict.fromkeys(br(t["ini"]) for t in futuras))
    cargas = sorted({int(t["carga"]) for t in futuras if t["carga"].isdigit()})
    descricao = ("Cursos técnicos do Senac RJ, de graça, numa parceria com o Governo do Estado, para quem já terminou o "
                 f"ensino médio. Nas turmas que começam a {lista_pt(datas)}: {lista_pt(cursos)}, nas unidades {lista_pt(lugares)}.")
    if "ajuda" in provas:
        descricao += " O aluno pode receber uma bolsa permanência de R$ 400 e um prêmio de R$ 1.000 ao concluir."
    if "vagas" in provas:
        descricao += " Não há prova nem sorteio: a vaga é de quem se matricula primeiro."
    resumo = (f"lista de turmas da própria página lida no Chrome a {dia}: {len(futuras)} turmas subsequentes a começar "
              f"({lista_pt(datas)}), nas unidades {lista_pt(dict.fromkeys(t['unidade'].replace('Senac ', '') for t in futuras))} "
              f"({LISTA}); prazo = véspera do último início (inscrição «enquanto houver vagas»)")
    evidencia = " | ".join([f"{c}: «{f}» ({PRINCIPAL}; lida no Chrome a {dia}; o site recusa o GitHub)" for c, f in provas.items()]
                           + [f"turmas: {resumo}"])
    comprovados = ",".join(c for c in ["gratuito", "vagas", "data", "requisitos"] if c in provas)
    campos.update({
        "Inscrições até": prazo, "Início": inicio, "Situação das inscrições": "Aberto",
        "Cidade": ", ".join(por_cidade), "Descrição": descricao, "Origem da descrição": "Resumo",
        "Duração": (f"{cargas[0]} horas" if len(cargas) == 1 else f"{cargas[0]} a {cargas[-1]:,} horas".replace(",", "."))
        if cargas else linha.get("Duração", ""),
        "Evidência": evidencia[:1500], "Campos comprovados": comprovados,
        "O que falta confirmar": (f"A página diz «enquanto houver vagas» e não diz se aceita matrículas depois de as aulas "
                                  f"começarem ({br(inicio)})."),
        "Link verificado": "SIM",
    })
    if linha.get("Estado") == "Expirado":
        campos["Estado"] = "Publicado"
    antes = ((linha.get("Inscrições até") or ""), (linha.get("Início") or ""), str(linha.get("Turmas abertas (cartão geral)") or ""))
    if antes != (prazo, inicio, str(len(futuras))) or campos.get("Estado"):
        campos["Notas"] = ((linha.get("Notas") or "").rstrip() +
                           f"\n{hoje}: leitura do Chrome de {dia} (senac_rj_navegador.py): {len(futuras)} turmas subsequentes, "
                           f"início {br(inicio)}, prazo {br(prazo)}" + ("; reaberto" if campos.get("Estado") else "") + ".").strip()
        campos["Nota da verificação"] = (f"{hoje}: atualizado pela leitura do Chrome de {dia}; frases conferidas por código "
                                         f"({', '.join(provas)}).")
    base.atualizar("Cursos", [(linha["_linha"], campos)])
    base.guardar()
    print(f"Senac RJ: cartão {ID}: {len(futuras)} turmas subsequentes, início {br(inicio)}, prazo {br(prazo)}, "
          f"cidades {', '.join(por_cidade)}" + (f"; unidades sem município: {', '.join(desconhecidas)}" if desconhecidas else "")
          + ("; reaberto" if campos.get("Estado") else "") + ".")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"Senac RJ: erro ({type(e).__name__}: {e}).")
        raise
