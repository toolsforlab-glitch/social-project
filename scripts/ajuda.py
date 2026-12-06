"""Ajuda de custo, transporte ou alimentação para quem faz o curso (6/12/2026, pedido do responsável: mostrar no cartão
quando o curso dá alguma ajuda, sem prometer mais do que a fonte diz).

Regras:
- só conta uma frase da página oficial que diga que o aluno recebe a ajuda (bolsa-auxílio, ajuda de custo, auxílio
  transporte ou alimentação, vale-transporte, bolsa «de R$ …», lanche oferecido…);
- não contam bolsas de estudo no sentido de desconto («bolsa integral», «bolsa de 100%», «bolsa de estudos»), a
  «Bolsa-Formação» (é o programa que paga o curso, não o aluno) nem frases que negam («não haverá auxílio»);
- no site, a etiqueta diz só o tipo de ajuda, e a frase da fonte aparece por baixo, letra a letra; se a frase põe
  condições («de acordo com os critérios», «para quem tiver frequência», «até», «poderá»), a etiqueta diz «com condições».
"""
import re

POSITIVO = re.compile(
    r"bolsa[\s-]+aux[íi]lio|aux[íi]lio[\s-]+(?:transporte|alimenta[çc][ãa]o|financeiro|deslocamento|perman[êe]ncia|estudantil)|"
    r"ajuda[s]?\s+de\s+custo|vale[\s-]+transporte|passagens?\s+(?:gratuitas?|pagas?|custeadas?)|transporte\s+gratuito|"
    r"bolsa\s+(?:mensal\s+)?(?:de|no\s+valor\s+de)\s+R\$|bolsa\s+perman[êe]ncia|"
    r"(?:lanche|refei[çc][õo]es|refei[çc][ãa]o|alimenta[çc][ãa]o)\s+(?:gratuit|inclu[íi]d|oferecid|fornecid|durante\s+(?:as\s+)?aulas)",
    re.I)
NEGATIVO = re.compile(
    r"bolsas?\s+(?:integra(?:l|is)|parcia(?:l|is)|de\s+estudos?|de\s+desconto|de\s+\d+\s*%)|bolsa[\s-]+forma[çc][ãa]o|"
    r"n[ãa]o\s+(?:h[áa]|haver[áa]|ser[áa]|ser[ãa]o|oferece|oferecemos|disponibiliza|inclui|concede|ter[áa])\s+(?:\w+\s+){0,3}"
    r"(?:bolsa|aux[íi]lio|ajuda|transporte|alimenta|lanche|vale)|sem\s+(?:bolsa|aux[íi]lio|ajuda\s+de\s+custo)|"
    r"(?:bolsa|aux[íi]lio|ajuda|transporte|lanche)\s+(?:\w+\s+){0,4}n[ãa]o\s+(?:ser[áa]|ser[ãa]o|est[áa]|h[áa])", re.I)
CONDICAO = re.compile(r"crit[ée]rio|conforme|de\s+acordo\s+com|frequ[êe]ncia|sujeit[oa]|disponibilidade|poder[áa]|"
                      r"selecionad|mediante|condicionad|limitad|edital|regulament", re.I)


def frase_da_ajuda(texto):
    """A primeira frase do texto que diz que o aluno recebe uma ajuda, ou "". O texto vem de texto_de_html (sem quebras
    de linha): as frases separam-se por ponto, ponto e vírgula, «!» ou «?»."""
    for frase in re.split(r"(?<=[.;!?])\s+(?=[A-ZÀ-Ú0-9(«\"“•-])", texto or ""):
        frase = frase.strip(" •-")
        if 15 <= len(frase) <= 400 and POSITIVO.search(frase) and not NEGATIVO.search(frase):
            return frase
    return ""


def rotulo(frase):
    """Etiqueta curta e sem promessas para o cartão: o tipo de ajuda, e «com condições» quando a frase as põe."""
    t = re.sub(r"\s*;;\s*", "; ", str(frase or ""))
    tipos = []
    if re.search(r"bolsa|ajuda[s]?\s+de\s+custo|aux[íi]lio\s+(?:financeiro|perman|estudantil)|R\$", t, re.I):
        tipos.append("bolsa ou ajuda de custo")
    if re.search(r"transporte|passage|deslocamento", t, re.I):
        tipos.append("ajuda de transporte")
    if re.search(r"lanche|refei[çc]|alimenta", t, re.I):
        tipos.append("lanche ou alimentação")
    if not tipos:
        return ""
    texto = " e ".join(tipos)
    texto = texto[:1].upper() + texto[1:]
    return texto + (" (com condições)" if CONDICAO.search(t) else "")
