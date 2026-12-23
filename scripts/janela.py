"""Quando um curso está aberto, por abrir ou encerrado: a mesma regra em todo o site (8/12/2026).

Até 8/12/2026 cada parte do site decidia à sua maneira: a exportação confiava na situação escrita na planilha, as
páginas fixas olhavam só para os prazos e a busca (app.js, turmasAtuais e janelaCurso) usava as datas. A auditoria
do ChatGPT de 8/12 achou 87 cursos já encerrados ainda nas listas e páginas de curso com turmas passadas. Agora a
exportação (construir_site.exportar_dados) aplica esta regra uma vez e tudo o que vem depois (listas, páginas de
curso, números, llms.txt) usa o resultado. A regra é a mesma de app.js:
- turma atual: com prazo, prazo de hoje em diante; sem prazo, início depois de hoje (ou sem início);
- turma por abrir: inscrição futura com data de abertura, e prazo (ou início) de hoje em diante;
- curso sem turmas: encerrado se o prazo comprovado já passou, ou o último dia comprovado de uma oficina ou evento
  (21/12/2026); por abrir se a abertura é depois de hoje.
A data de «hoje» é a de Brasília (o site é para o Brasil; às 22h em Brasília já é amanhã em UTC).
"""
import datetime
import re

BRASILIA = datetime.timezone(datetime.timedelta(hours=-3))


def hoje():
    return datetime.datetime.now(BRASILIA).date().isoformat()


def _d(v):
    """Só datas AAAA-MM-DD contam; texto livre («a confirmar») é tratado como sem data."""
    v = str(v or "")[:10]
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else ""


def turma_atual(t, dia):
    if t.get("por_abrir"):
        return False
    if _d(t.get("prazo")):
        return _d(t.get("prazo")) >= dia
    if _d(t.get("inicio")):
        return _d(t.get("inicio")) > dia
    return True


def turma_futura(t, dia):
    if not t.get("por_abrir") or not _d(t.get("abertura")):
        return False
    fim = _d(t.get("prazo")) or _d(t.get("inicio"))
    return not fim or fim >= dia


def estado(c, dia):
    """«aberto», «futuro» (só inscrições por abrir) ou «encerrado»."""
    turmas = c.get("turmas") or []
    if turmas:
        if any(turma_atual(t, dia) for t in turmas):
            return "aberto"
        return "futuro" if any(turma_futura(t, dia) for t in turmas) else "encerrado"
    prazo = _d(c.get("inscricoes_ate")) if not c.get("data_por_confirmar") else ""
    if prazo and prazo < dia:
        return "encerrado"
    # oficina, carreta ou evento com período fechado na fonte (21/12/2026): depois do último dia não há onde ir
    if _d(c.get("fim_evento")) and _d(c.get("fim_evento")) < dia:
        return "encerrado"
    # curso sem turmas com abertura futura comprovada («Por abrir», 23/12/2026, auditoria do ChatGPT de 22/12)
    if abre_depois(c, dia):
        return "futuro"
    return "aberto"


def so_por_abrir(c, dia):
    """O curso ainda não tem inscrições abertas: só turmas por abrir (so_futuro) ou, sem turmas, abertura futura.
    Até 23/12/2026 só o so_futuro contava, e 104 cursos «Por abrir» sem turmas apareciam nas listas e nas contagens
    de «inscrições abertas» das páginas de estado, cidade e tema (auditoria do ChatGPT de 22/12/2026, itens 2.4 e 2.5).
    A busca (app.js) continua a mostrá-los com «Inscrições abrem em …» nos 60 dias antes da abertura."""
    if c.get("so_futuro"):
        return True
    return not c.get("turmas") and bool(abre_depois(c, dia))


def abre_depois(c, dia):
    """Data de abertura futura do curso (inscrições que ainda não abriram), ou ''."""
    ab = _d(c.get("abertura"))
    return ab if ab and ab > dia else ""
