// Busca por frase com IA: recebe a frase da pessoa e devolve os filtros que o site já tem (nunca texto para o público,
// nunca cursos). A resposta da IA é conferida contra listas fechadas antes de sair: o que não está nas listas cai fora.
// Frases iguais ficam guardadas 7 dias (Cache API), para não pagar de novo. A frase não é gravada em lugar nenhum.

const ORIGENS = ["https://estudardegraca.com.br", "https://www.estudardegraca.com.br"];
const MODELO = "claude-haiku-5-5";
const VERSAO = "3";
const UFS = ["AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG","PA","PB","PR","PE","PI","RJ","RN","RS","RO","RR","SC","SP","SE","TO"];
const REGIOES = { norte: ["AC","AP","AM","PA","RO","RR","TO"], nordeste: ["AL","BA","CE","MA","PB","PE","PI","RN","SE"],
  "centro-oeste": ["DF","GO","MT","MS"], sudeste: ["ES","MG","RJ","SP"], sul: ["PR","RS","SC"] };
const FACILITA = ["manha","tarde","noite","jovens","sem_internet","sem_escolaridade","ajuda","reservadas","acessivel"];
const QUERO = ["digital","tecnologia","portugues","linguas","profissao","mudar","escola","materias","emprego","negocio","dinheiro","direitos"];
const DURACAO = ["curto","medio","h40","h80","h160","h400","h400mais"];

const INSTRUCOES = `Você transforma a frase de uma pessoa que procura um curso gratuito no Brasil nos filtros de um site de busca.
Responda só com um objeto JSON, sem texto antes ou depois, com estas chaves:
{"uf":"", "regiao":"", "cidade":"", "perto":false, "online":false, "facilita":[], "quero":[], "certificado":false, "duracao":"", "palavra":"", "nao_entendi":[]}

Regras:
- "uf": a sigla do estado (AC, AL, AP, AM, BA, CE, DF, ES, GO, MA, MT, MS, MG, PA, PB, PR, PE, PI, RJ, RN, RS, RO, RR, SC, SP, SE, TO), só se a frase disser o estado ou uma cidade cujo estado seja claro. Cidade com o mesmo nome em vários estados e sem estado na frase: a capital, se for capital; senão deixe "uf" vazio e ponha a cidade em "nao_entendi".
- "regiao": "norte", "nordeste", "centro-oeste", "sudeste" ou "sul", só se a frase falar da região. Com região, "uf" fica vazio.
- "cidade": o nome do município como se escreve oficialmente (com acentos), só se a frase disser a cidade. Bairro, distrito ou região dentro de um estado (ex.: «sul de Minas») não é cidade.
- "perto": true se a frase disser perto de, próximo de, na região de uma cidade.
- "online": true se a frase pedir curso on-line, a distância, EAD ou pela internet.
- "facilita": só destes, quando a frase disser: "manha", "tarde", "noite" (horário); "jovens" (menor de 18 anos ou adolescente); "sem_internet"; "sem_escolaridade" (não precisa ter estudado, não sabe ler); "ajuda" (ajuda de custo, vale-transporte, auxílio); "reservadas" (vagas para mulheres, pessoas negras, LGBTQIA+, indígenas e outros grupos); "acessivel" (pessoa com deficiência).
- "quero": só destes temas, quando a frase falar do assunto inteiro e não de um curso específico: "digital" (usar computador e internet), "tecnologia" (trabalhar com tecnologia, programação), "portugues" (aprender português, para estrangeiros), "linguas" (outra língua), "profissao" (aprender uma profissão), "mudar" (desenvolvimento pessoal e no trabalho), "escola" (terminar o ensino fundamental ou médio, EJA, supletivo), "materias" (matérias da escola, reforço), "emprego" (encontrar emprego), "negocio" (abrir o próprio negócio), "dinheiro" (organizar o dinheiro), "direitos" (conhecer os direitos).
- "certificado": true se a frase pedir certificado.
- "duracao": "curto" (até 4 horas), "medio" (5 a 20 horas), "h40", "h80", "h160", "h400", "h400mais", só se a frase disser horas ou duração clara. «Rápido» sozinho vai para "nao_entendi".
- "palavra": o que a pessoa quer aprender, em uma a três palavras do jeito mais comum de procurar (ex.: «quero ser soldador» → «soldador»; «mexer com unhas» → «manicure»; «eletrisista» → «eletricista»; «confeitaria de Natal» → «confeitaria natal», porque aí Natal é a festa e não a cidade). Vazio se a frase só tiver tema, lugar ou condição.
- Use "palavra" OU "quero" para o mesmo assunto, nunca os dois: «informática» → "palavra": «informática» e "quero" vazio; «aprender a usar o computador» sem curso específico → "quero": ["digital"] e "palavra" vazia.
- "nao_entendi": partes da frase que pedem algo que estes filtros não têm (ex.: «sábado», «barato»). Todos os cursos do site já são gratuitos.
Nunca invente nada que a frase não diga.`;

function cors(origem) {
  return { "Access-Control-Allow-Origin": ORIGENS.includes(origem) ? origem : ORIGENS[0], "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
           "Access-Control-Allow-Headers": "Content-Type", "Vary": "Origin" };
}
function json(obj, status, origem) {
  return new Response(JSON.stringify(obj), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...cors(origem) } });
}
function texto(v, max) { return typeof v === "string" ? v.replace(/[<>{}\\]/g, "").trim().slice(0, max) : ""; }
function conferir(r) {
  // só sai o que está nas listas fechadas
  const out = { onde: "", cidade: "", perto: false, facilita: [], quero: [], certificado: false, duracao: "", texto: "", nao: [] };
  if (r.online === true) out.onde = "online";
  else if (typeof r.regiao === "string" && REGIOES[r.regiao]) out.onde = "regiao-" + r.regiao;
  else if (UFS.includes(r.uf)) out.onde = "BR-" + r.uf;
  if (out.onde.startsWith("BR-")) { out.cidade = texto(r.cidade, 60); out.perto = r.perto === true && !!out.cidade; }
  out.facilita = (Array.isArray(r.facilita) ? r.facilita : []).filter((x) => FACILITA.includes(x)).slice(0, 4);
  out.quero = (Array.isArray(r.quero) ? r.quero : []).filter((x) => QUERO.includes(x)).slice(0, 2);
  out.certificado = r.certificado === true;
  out.duracao = DURACAO.includes(r.duracao) ? r.duracao : "";
  out.texto = texto(r.palavra, 60);
  if (out.texto) out.quero = [];  // palavra e tema juntos estreitam demais a busca: fica a palavra
  out.nao = (Array.isArray(r.nao_entendi) ? r.nao_entendi : []).map((x) => texto(x, 40)).filter(Boolean).slice(0, 3);
  return out;
}

export default {
  async fetch(req, env, ctx) {
    const origem = req.headers.get("Origin") || "";
    if (req.method === "OPTIONS") return new Response(null, { headers: cors(origem) });
    // GET /onde: o estado aproximado pelo endereço de internet (dado que o Cloudflare já tem em cada pedido), para a
    // entrada do site sugerir «Parece que você está em…». Devolve só a sigla; nada é gravado, nem o endereço. 9/12/2026.
    if (req.method === "GET" && new URL(req.url).pathname === "/onde") {
      if (!ORIGENS.includes(origem)) return json({ erro: "não permitido" }, 403, origem);
      const cf = req.cf || {};
      const uf = cf.country === "BR" && UFS.includes(cf.regionCode || "") ? cf.regionCode : "";
      return json({ uf }, 200, origem);
    }
    // POST /visto: contador anônimo de acessos (11/12/2026, pedido do responsável). O site manda só a ação («acesso» =
    // página do curso aberta; «inscricao» = clique no botão da inscrição) e o código do curso. Nada mais é gravado:
    // nem endereço de internet, nem navegador, nem cookie (desde 12/12/2026 também «visita», «cookies-sim» e «cookies-nao», abaixo). Robôs (pelo nome do navegador) não contam. Os números vão
    // para o Workers Analytics Engine (apaga sozinho em 3 meses) e a rotina acessos.yml publica os totais.
    if (req.method === "POST" && new URL(req.url).pathname === "/visto") {
      if (!ORIGENS.includes(origem)) return new Response(null, { status: 403 });
      if (/bot|crawl|spider|slurp|preview|headless|lighthouse|facebookexternalhit/i.test(req.headers.get("User-Agent") || ""))
        return new Response(null, { status: 204, headers: cors(origem) });
      if (env.LIMITE_VISTO) {
        const { success } = await env.LIMITE_VISTO.limit({ key: req.headers.get("CF-Connecting-IP") || "sem-ip" });
        if (!success) return new Response(null, { status: 429, headers: cors(origem) });
      }
      let v = {};
      try { v = JSON.parse(await req.text()); } catch (e) { return new Response(null, { status: 400, headers: cors(origem) }); }
      // 12/12/2026: visitas ao site e respostas ao aviso de cookies, para estimar o que o Google Analytics não vê.
      // Só a ação e, na «visita», a escolha que a pessoa já tinha feito no aviso (sim, nao ou pendente).
      if (v.a === "visita" || v.a === "cookies-sim" || v.a === "cookies-nao") {
        const estado = v.a === "visita" ? (["sim", "nao", "pendente"].includes(v.e) ? v.e : "") : "-";
        if (!estado) return new Response(null, { status: 400, headers: cors(origem) });
        if (env.ACESSOS) env.ACESSOS.writeDataPoint({ blobs: [v.a, "", estado], doubles: [1], indexes: ["site"] });
        return new Response(null, { status: 204, headers: cors(origem) });
      }
      const acao = v.a === "acesso" || v.a === "inscricao" ? v.a : "", curso = /^C-[0-9a-f]{8}$/.test(v.c || "") ? v.c : "";
      if (!acao || !curso) return new Response(null, { status: 400, headers: cors(origem) });
      if (env.ACESSOS) env.ACESSOS.writeDataPoint({ blobs: [acao, curso], doubles: [1], indexes: [curso] });
      return new Response(null, { status: 204, headers: cors(origem) });
    }
    if (req.method !== "POST" || !ORIGENS.includes(origem)) return json({ erro: "não permitido" }, 403, origem);
    const ip = req.headers.get("CF-Connecting-IP") || "sem-ip";
    if (env.LIMITE) { const { success } = await env.LIMITE.limit({ key: ip }); if (!success) return json({ erro: "muitas buscas" }, 429, origem); }
    let frase = "";
    try { frase = texto((await req.json()).frase, 160); } catch (e) { return json({ erro: "frase inválida" }, 400, origem); }
    if (frase.length < 3) return json({ erro: "frase curta" }, 400, origem);

    // a versão entra na chave: mudar as instruções ou a conferência invalida as respostas guardadas
    const chave = new Request("https://cache.estudardegraca/frase?v=" + VERSAO + "&q=" + encodeURIComponent(frase.toLowerCase().replace(/\s+/g, " ")));
    const guardada = await caches.default.match(chave);
    if (guardada) { const r = await guardada.json(); return json({ ...r, guardada: true }, 200, origem); }

    const resp = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "x-api-key": env.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json" },
      // sem raciocínio estendido: a tarefa é curta, e o raciocínio gastava o limite de saída (e dinheiro) antes do JSON
      body: JSON.stringify({ model: MODELO, max_tokens: 500, thinking: { type: "disabled" },
        system: [{ type: "text", text: INSTRUCOES, cache_control: { type: "ephemeral" } }],
        messages: [{ role: "user", content: frase }] })
    });
    if (!resp.ok) return json({ erro: "ia indisponível", status: resp.status }, 502, origem);
    const dados = await resp.json();
    const bruto = ((dados.content || []).find((c) => c.type === "text") || {}).text || "";
    let r;
    try { r = conferir(JSON.parse(bruto.slice(bruto.indexOf("{"), bruto.lastIndexOf("}") + 1))); }
    catch (e) { return json({ erro: "resposta inválida", parada: dados.stop_reason || "", inicio: bruto.slice(0, 300) }, 502, origem); }
    ctx.waitUntil(caches.default.put(chave, new Response(JSON.stringify(r), { headers: { "Cache-Control": "max-age=604800", "Content-Type": "application/json" } })));
    return json(r, 200, origem);
  }
};
