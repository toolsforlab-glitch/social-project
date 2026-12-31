"""Funções compartilhadas pelas rotinas: configuração, arquivos, Claude e verificação de links."""
import datetime
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL_ANTHROPIC = "https://api.anthropic.com/v1/messages"
AGENTE = "Mozilla/5.0 (compatible; ProjetoSocialBot/1.0; +https://github.com)"


def url_ascii(url):
    """Endereço só com ASCII (13/12/2026): links com acentos ou espaços no caminho (notícias de Várzea Grande, do IFFar…)
    davam «UnicodeEncodeError» e a página contava como «não abriu». Codifica o caminho e a pesquisa com %XX e o nome do
    site em IDNA; o que já está codificado fica como está."""
    try:
        url.encode("ascii")
        return url
    except UnicodeEncodeError:
        pass
    p = urllib.parse.urlsplit(url)
    host = p.hostname.encode("idna").decode("ascii") if p.hostname else ""
    netloc = host + (f":{p.port}" if p.port else "")
    if p.username:
        netloc = p.username + (":" + p.password if p.password else "") + "@" + netloc
    return urllib.parse.urlunsplit((p.scheme, netloc, urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._"),
                                    urllib.parse.quote(p.query, safe="=&%+/:?@!$'()*,;~-._"), urllib.parse.quote(p.fragment, safe="")))


class _RedirecionarASCII(urllib.request.HTTPRedirectHandler):
    """Segue redirecionamentos para endereços com acentos (o urllib rebentava com UnicodeEncodeError)."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, url_ascii(newurl))


urllib.request.install_opener(urllib.request.build_opener(_RedirecionarASCII()))


def caminho(*partes):
    return os.path.join(RAIZ, *partes)


def ler_json(rel, padrao):
    p = caminho(rel) if not os.path.isabs(rel) else rel
    if not os.path.exists(p):
        return padrao
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def gravar_json(rel, dados):
    p = caminho(rel) if not os.path.isabs(rel) else rel
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.write("\n")


def config():
    return ler_json("config.json", {})


def hoje():
    return datetime.datetime.now(datetime.timezone.utc).date()


def agora_utc():
    return datetime.datetime.now(datetime.timezone.utc)


# ---------------------------------------------------------------- Claude

class ErroClaude(Exception):
    pass


# Trava de gasto por rodada (pedido do responsável, 31/12/2026): soma o custo estimado de todas as respostas da API
# na mesma rodada (todos os passos do mesmo job do GitHub, pelo arquivo em RUNNER_TEMP) e, ao passar do teto, não
# chama mais a API nessa rodada. O teto vem de CLAUDE_TETO_RODADA (US$), definido em cada rotina; sem ele, US$ 3.
# O último passo de cada rotina lê o arquivo de aviso e faz a rodada falhar, o que manda e-mail ao responsável.
TETO_PADRAO = 3.0


def _pasta_gasto():
    return os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()


def _arquivo_gasto():
    rodada = os.environ.get("GITHUB_RUN_ID") or "local-" + datetime.date.today().isoformat()
    return os.path.join(_pasta_gasto(), f"gasto-claude-{rodada}.json")


def teto_rodada():
    try:
        return float(os.environ.get("CLAUDE_TETO_RODADA") or TETO_PADRAO)
    except ValueError:
        return TETO_PADRAO


def gasto_rodada():
    try:
        with open(_arquivo_gasto(), encoding="utf-8") as f:
            return float(json.load(f).get("usd", 0))
    except (OSError, ValueError, AttributeError):
        return 0.0


def _somar_gasto(usd):
    total = gasto_rodada() + usd
    try:
        with open(_arquivo_gasto(), "w", encoding="utf-8") as f:
            json.dump({"usd": round(total, 4), "teto": teto_rodada()}, f)
    except OSError:
        pass
    return total


def _conferir_teto():
    gasto, teto = gasto_rodada(), teto_rodada()
    if gasto < teto:
        return
    msg = (f"Teto de gasto da IA nesta rodada atingido: cerca de US$ {gasto:.2f} (teto US$ {teto:.2f}). "
           "A rodada não chama mais a API; ver o que gastou tanto antes de subir o teto.")
    aviso = os.path.join(_pasta_gasto(), "teto-claude-atingido")
    if not os.path.exists(aviso):
        print("::error::" + msg)
        try:
            with open(aviso, "w", encoding="utf-8") as f:
                f.write(msg)
        except OSError:
            pass
    raise ErroClaude(msg)


def _post_claude(corpo, tentativas=5):
    chave = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not chave:
        raise ErroClaude("Falta o segredo ANTHROPIC_API_KEY.")
    dados = json.dumps(corpo).encode("utf-8")
    espera = 10
    for n in range(tentativas):
        req = urllib.request.Request(URL_ANTHROPIC, data=dados, method="POST", headers={
            "x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        _conferir_teto()
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                resp = json.loads(r.read().decode("utf-8"))
            uso = resp.get("usage") or {}
            pesquisas = (uso.get("server_tool_use") or {}).get("web_search_requests") or 0
            _somar_gasto(custo_de_resposta(uso, corpo.get("model", "")) + pesquisas * 10 / 1000)
            return resp
        except urllib.error.HTTPError as e:
            texto = e.read().decode("utf-8", "replace")[:500]
            if e.code in (429, 500, 502, 503, 529) and n < tentativas - 1:
                print(f"  Claude respondeu {e.code}; nova tentativa em {espera}s")
                time.sleep(espera)
                espera *= 2
                continue
            raise ErroClaude(f"Erro {e.code} da API: {texto}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"  Sem resposta da API ({type(e).__name__}); tentativa {n + 1}")
            if n < min(tentativas, 2) - 1:
                time.sleep(espera)
                espera *= 2
                continue
            raise ErroClaude(f"Sem ligação à API: {e}")
    raise ErroClaude("Falhou depois de várias tentativas.")


def somar_uso(total, uso):
    for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
        total[k] = total.get(k, 0) + (uso.get(k) or 0)
    pesquisas = (uso.get("server_tool_use") or {}).get("web_search_requests") or 0
    total["pesquisas_web"] = total.get("pesquisas_web", 0) + pesquisas
    return total


# Regra do responsável (21/11/2026): tudo o que as rotinas escrevem para o site e para a folha é em português do
# Brasil. Vai no fim de todas as instruções ao Claude.
IDIOMA = """

IDIOMA: todos os textos que você escrever (descrições, notas, passos de inscrição, resumos, motivos, títulos de \
notícias) devem estar em português do Brasil (pt-BR), com vocabulário, ortografia e construções do Brasil: \
"você", "celular", "contato", "registro", "equipe", "tela", "arquivo", "endereço", "ônibus", "fato", "acessar", \
"compartilhar", "em outra" (não "noutra"), gerúndio ("está fazendo", não "está a fazer"), pronomes antes do verbo \
("se inscrever", "a inscrição se abre") e aspas "assim" (não «assim»). Nunca use formas de Portugal. As frases \
copiadas das páginas oficiais (evidências e citações) ficam exatamente como estão na página.

LINGUAGEM SIMPLES (regra do responsável, 25/11/2026): nos textos que você mesmo escreve (descrições, resumos, \
passos de inscrição), use palavras do dia a dia, para quem estudou pouco. Mas REQUISITOS, condições de acesso, \
renda, idade e escolaridade são copiados exatamente como a fonte os escreve (mesmo com "per capita" ou "2,0"): \
não reescreva nem resuma condições, porque isso pode mudar o sentido. Separe cada condição com ";"."""


def claude(modelo, sistema, pedido, max_tokens=4000, ferramentas=None, max_continuacoes=4, pensar=None):
    """Pede uma resposta ao Claude. Devolve (texto, uso). Trata as pausas longas da pesquisa web."""
    mensagens = [{"role": "user", "content": pedido}]
    sistema = (sistema or "") + IDIOMA
    uso_total = {}
    textos = []
    for _ in range(max_continuacoes + 1):
        corpo = {"model": modelo, "max_tokens": max_tokens, "system": sistema, "messages": mensagens}
        if ferramentas:
            corpo["tools"] = ferramentas
        if pensar is False:
            corpo["thinking"] = {"type": "disabled"}  # extração de tabelas longas: o raciocínio gastava o limite
        try:
            resp = _post_claude(corpo)
        except ErroClaude as ex:
            # alguns modelos desligam o raciocínio com outro valor (a própria API diz qual)
            if pensar is False and "between_tools" in str(ex):
                corpo["thinking"] = {"type": "between_tools"}
                resp = _post_claude(corpo)
            else:
                raise
        depurar(f"resposta-{int(time.time() * 1000)}.json", resp)
        somar_uso(uso_total, resp.get("usage") or {})
        uso_total["custo_tokens"] = uso_total.get("custo_tokens", 0) + custo_de_resposta(resp.get("usage") or {}, modelo)
        conteudo = resp.get("content") or []
        textos.append("".join(b.get("text", "") for b in conteudo if b.get("type") == "text"))
        if resp.get("stop_reason") == "pause_turn":
            mensagens.append({"role": "assistant", "content": conteudo})
            continue
        break
    return "".join(textos), uso_total


def extrair_json(texto):
    """Encontra o JSON dentro de <json>...</json>, de um bloco ``` ou o primeiro [..]/{..}."""
    m = re.search(r"<json>\s*(.*?)\s*</json>", texto, re.S)
    candidato = m.group(1) if m else None
    if candidato is None:
        m = re.search(r"```(?:json)?\s*(.*?)```", texto, re.S)
        candidato = m.group(1) if m else None
    if candidato is None:
        inicio = min([i for i in (texto.find("["), texto.find("{")) if i >= 0], default=-1)
        if inicio < 0:
            return None
        candidato = texto[inicio:]
    candidato = candidato.strip()
    for fim in range(len(candidato), 0, -1):
        if candidato[fim - 1] in "]}":
            try:
                return json.loads(candidato[:fim])
            except json.JSONDecodeError:
                continue
    return None


def depurar(nome, conteudo):
    if os.environ.get("DEPURAR") == "1":
        os.makedirs(caminho("logs"), exist_ok=True)
        with open(caminho("logs", nome), "w", encoding="utf-8") as f:
            f.write(conteudo if isinstance(conteudo, str) else json.dumps(conteudo, ensure_ascii=False, indent=1))


def _precos(modelo, tokens_pedido=0):
    """(entrada, saída) em US$ por milhão de tokens. 22/12/2026: os preços estavam desatualizados (Haiku 5.5 a 1/5,
    o preço do Haiku 4.5) e a estimativa saía cerca de 5 vezes acima da fatura; o Haiku 5.5 tem dois escalões pelo
    tamanho do pedido."""
    p = config().get("precos_por_milhao_tokens", {}).get(modelo, [2, 10])
    if isinstance(p, dict):
        return p["acima"] if tokens_pedido > p.get("limite", 100000) else p["ate"]
    return p


def custo_de_resposta(uso, modelo):
    """Custo dos tokens de uma resposta da API (sem a pesquisa web)."""
    pedido = (uso.get("input_tokens") or 0) + (uso.get("cache_read_input_tokens") or 0) + \
        (uso.get("cache_creation_input_tokens") or 0)
    e, s = _precos(modelo, pedido)
    return ((uso.get("input_tokens") or 0) * e + (uso.get("cache_creation_input_tokens") or 0) * e * 1.25
            + (uso.get("cache_read_input_tokens") or 0) * e * 0.1 + (uso.get("output_tokens") or 0) * s) / 1e6


def custo_estimado(uso, modelo):
    """Estimativa em US$: tokens (somados resposta a resposta em claude(), por causa dos escalões) + pesquisa web."""
    if "custo_tokens" in uso:
        tokens = uso["custo_tokens"]
    else:
        tokens = custo_de_resposta(uso, modelo)
    web = uso.get("pesquisas_web", 0) * 10 / 1000
    return round(tokens + web, 4)


# ---------------------------------------------------------------- Links

def verificar_link(url, timeout=25):
    """Devolve o código HTTP final (0 se não respondeu)."""
    for metodo in ("HEAD", "GET"):
        req = urllib.request.Request(url_ascii(url), method=metodo, headers={
            "User-Agent": AGENTE, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language": "pt-PT,pt-BR;q=0.9,pt;q=0.8,en;q=0.5"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if metodo == "HEAD" and e.code in (403, 404, 405, 501):
                continue
            return e.code
        except Exception:
            if metodo == "HEAD":
                continue
            return 0
    return 0


_CONTEXTOS = {}


def _contexto_com_intermedio(host):
    """Alguns sites (ex.: fiema.org.br) não enviam o certificado intermédio. Em vez de desligar a verificação,
    vai-se buscar o intermédio ao endereço que o próprio certificado indica (AIA) e verifica-se com ele."""
    if host in _CONTEXTOS:
        return _CONTEXTOS[host]
    import ssl
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding
    from cryptography.x509.oid import AuthorityInformationAccessOID, ExtensionOID
    folha = x509.load_pem_x509_certificate(ssl.get_server_certificate((host, 443), timeout=20).encode())
    aia = folha.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS).value
    urls = [d.access_location.value for d in aia if d.access_method == AuthorityInformationAccessOID.CA_ISSUERS]
    dados = urllib.request.urlopen(urls[0], timeout=20).read()
    try:
        intermedio = x509.load_der_x509_certificate(dados)
    except ValueError:
        intermedio = x509.load_pem_x509_certificate(dados)
    contexto = ssl.create_default_context()
    contexto.load_verify_locations(cadata=intermedio.public_bytes(Encoding.PEM).decode())
    _CONTEXTOS[host] = contexto
    return contexto


def baixar(url, timeout=30):
    req = urllib.request.Request(url_ascii(url), headers={"User-Agent": AGENTE, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        contexto = _contexto_com_intermedio(urllib.parse.urlparse(url).hostname)
        with urllib.request.urlopen(req, timeout=timeout, context=contexto) as r:
            return r.read()


def baixar_final(url, timeout=30):
    """Como baixar(), mas devolve também o endereço onde se chegou depois dos redirecionamentos
    (ex.: um link de inscrição que, sem sessão iniciada, vai parar à página de acesso)."""
    req = urllib.request.Request(url_ascii(url), headers={"User-Agent": AGENTE, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(), r.geturl()
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        contexto = _contexto_com_intermedio(urllib.parse.urlparse(url).hostname)
        with urllib.request.urlopen(req, timeout=timeout, context=contexto) as r:
            return r.read(), r.geturl()


def dominio_permitido(url, dominios):
    m = re.match(r"https?://([^/:?#]+)", url or "")
    if not m:
        return False
    host = m.group(1).lower()
    return any(host == d or host.endswith("." + d) for d in dominios)
