(function () {
  "use strict";

  // capitais dos territórios: aparecem primeiro nas listas de cidades
  var CAPITAIS = ["Fortaleza", "São Luís", "Rio Branco", "Teresina", "Lisboa"];
  function ordenarCidades(lista) {
    return lista.slice().sort(function (a, b) {
      var ca = CAPITAIS.indexOf(a), cb = CAPITAIS.indexOf(b);
      if (ca >= 0 || cb >= 0) return (ca < 0 ? 99 : ca) - (cb < 0 ? 99 : cb);
      return a.localeCompare(b, "pt");
    });
  }

  // Uma cidade por opção (pedido do responsável, 28/11/2026): campos como «Rio de Janeiro (Centro, Bonsucesso…), Duque de
  // Caxias, Niterói e Petrópolis» viram «Rio de Janeiro», «Duque de Caxias», «Niterói», «Petrópolis»; os bairros entre
  // parênteses saem da lista. «Todo o estado de …» não é uma cidade: não entra na lista, mas o curso aparece em qualquer
  // cidade desse estado (ver valeNoEstado).
  var TODO_ESTADO = /^(todo o estado|todos os munic|em todo o|capital e interior|escolas .* capital)/i;
  var NOMES_COM_E = ["Pontes e Lacerda"];  // municípios com « e » no nome: não se partem
  function separarCidades(lista) {
    var out = [];
    (lista || []).forEach(function (s) {
      if (TODO_ESTADO.test(String(s || "").trim())) return;
      var t = String(s || "").replace(/\([^)]*\)/g, " ");
      NOMES_COM_E.forEach(function (n, i) { t = t.split(n).join("§" + i + "§"); });
      t.split(/\s*[,;\/]\s*|\s+e\s+(?=[A-ZÁÂÃÉÊÍÓÔÕÚÇ])/).forEach(function (x) {
        x = x.replace(/§(\d+)§/g, function (_, i) { return NOMES_COM_E[+i]; });
        x = x.replace(/\s+/g, " ").replace(/^e\s+/, "").replace(/\s+e\s+outr[oa]s\b.*$/i, "").replace(/[.\s]+$/, "").trim();
        if (x && /^[A-ZÁÂÃÉÊÍÓÔÕÚÇ]/.test(x) && !TODO_ESTADO.test(x) && out.indexOf(x) < 0) out.push(x);
      });
    });
    return out;
  }
  function valeNoEstado(brutas) {
    return (brutas || []).some(function (x) { return TODO_ESTADO.test(String(x || "").trim()); });
  }

  // Ligações para fora do site abrem noutra aba, para a pessoa não perder o lugar onde estava.
  function marcarExternos(raiz) {
    [].forEach.call((raiz || document).querySelectorAll('a[href^="http"]'), function (a) {
      if (a.host === location.host || a.getAttribute("target")) return;
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener");
      if (!a.querySelector(".so-leitor")) a.insertAdjacentHTML("beforeend", '<span class="so-leitor"> (abre em outra aba)</span>');
    });
  }
  marcarExternos(document);

  // Palavras difíceis explicadas (pedido do responsável, 7/12/2026): os requisitos, os documentos e as condições ficam
  // com as palavras exatas da fonte (regra M1); as palavras difíceis ganham um pontilhado cinza e, ao passar o mouse ou
  // tocar, um balão com uma explicação curta escrita pelo projeto. Uma vez em cada caixa (cada turma). A lista é fixa e revista pelo responsável: para tirar ou
  // mudar uma explicação, basta mexer aqui.
  var GLOSSARIO = [
    [/renda (familiar )?(mensal )?(bruta )?per ?capita/i, "A renda de todas as pessoas da casa somada e dividida pelo número de pessoas que moram nela.", "guia-programa-senac-de-gratuidade.html"],
    [/cad[úu]nico|cadastro [úu]nico/i, "O Cadastro Único do governo federal, para famílias de baixa renda. É feito no CRAS ou no setor do Cadastro Único da prefeitura.", "https://www.gov.br/pt-br/servicos/inscrever-se-no-cadastro-unico-para-programas-sociais-do-governo-federal"],
    [/\bNIS\b/, "Número de Identificação Social: o número que a pessoa recebe quando entra no CadÚnico.", "https://www.gov.br/pt-br/servicos/inscrever-se-no-cadastro-unico-para-programas-sociais-do-governo-federal"],
    [/proeja|eja[- ]?ept/i, "A EJA junto com um curso técnico ou de qualificação profissional.", "guia-eja-como-voltar-a-estudar.html"],
    [/\bEJA\b/, "Educação de Jovens e Adultos: ensino fundamental e médio gratuitos para quem não terminou a escola na idade certa.", "guia-eja-como-voltar-a-estudar.html"],
    [/(ensino )?fundamental II\b|fundamental 2\b|anos finais do (ensino )?fundamental/i, "Do 6º ao 9º ano da escola."],
    [/(ensino )?fundamental I\b|fundamental 1\b|anos iniciais do (ensino )?fundamental/i, "Do 1º ao 5º ano da escola."],
    [/ensino fundamental/i, "Do 1º ao 9º ano da escola."],
    [/ensino m[ée]dio/i, "Do 1º ao 3º ano, depois do ensino fundamental."],
    [/concomitante/i, "Curso técnico feito ao mesmo tempo que o ensino médio, em outro turno ou em outra escola."],
    [/subsequente/i, "Curso técnico para quem já terminou o ensino médio."],
    [/\bFIC\b/, "Formação Inicial e Continuada: cursos de qualificação profissional mais curtos que um curso técnico.", "guia-cursos-fic-institutos-federais.html"],
    [/\bPcD\b/, "Pessoa com deficiência."],
    [/vulnerabilidade social/i, "Situação de quem tem pouca renda ou pouco acesso a direitos como moradia, saúde e educação."],
    [/egress[oa]s? (da|de|das|de escolas?|da rede) ?(rede )?p[úu]blicas?/i, "Quem estudou em escola pública. O edital diz por quanto tempo (por exemplo, todo o ensino médio)."],
    [/autodeclara[çc][ãa]o/i, "Uma declaração escrita e assinada pela própria pessoa."],
    [/comprovante de resid[êe]ncia/i, "Um documento que mostra o seu endereço, como uma conta de luz, água ou telefone."],
    [/hist[óo]rico escolar/i, "Documento da escola com as séries que a pessoa terminou."],
    [/declara[çc][ãa]o (de escolaridade|escolar)/i, "Documento da escola que diz em que série a pessoa está ou até onde estudou."],
    [/reservista/i, "Documento que mostra que o homem cumpriu ou foi dispensado do serviço militar. É pedido aos homens a partir dos 18 anos."],
    [/\bCTPS\b|carteira de trabalho/i, "A Carteira de Trabalho. Pode ser a digital, no aplicativo Carteira de Trabalho Digital."],
    [/sal[áa]rios? m[íi]nimos?/i, "O menor salário que se pode pagar no Brasil. O valor muda todo ano."],
    [/\bedital\b/i, "O documento oficial com as regras, as datas e as vagas do curso."]
  ];
  function explicarTermos(raiz) {
    if (!raiz || !raiz.querySelectorAll) return;
    var caixas = [].slice.call(raiz.querySelectorAll(".requisitos, .levar, p.condicao"));
    if (raiz.matches && raiz.matches(".requisitos, .levar, p.condicao")) caixas.push(raiz);
    caixas.forEach(function (cx) {
      if (cx.getAttribute("data-glossario")) return;
      cx.setAttribute("data-glossario", "1");
      // uma vez por caixa (cada turma tem a sua caixa de requisitos): o mesmo termo fica marcado em todas as turmas,
      // para não parecer que umas têm a explicação e outras não (pedido do responsável, 7/12/2026)
      var vistos = {};
      var andar = document.createTreeWalker(cx, NodeFilter.SHOW_TEXT, null), nos = [], n;
      while ((n = andar.nextNode())) nos.push(n);
      nos.forEach(function (no) {
        if (no.parentNode.closest("button, a, .termo")) return;
        // todos os termos deste texto, pela ordem em que aparecem; um termo dentro de outro já achado não conta
        // («ensino fundamental» dentro de «ensino fundamental II»)
        var achados = [];
        GLOSSARIO.forEach(function (g, i) {
          if (vistos[i]) return;
          var m = g[0].exec(no.nodeValue);
          if (!m) return;
          var ini = m.index, fim = m.index + m[0].length;
          if (achados.some(function (x) { return ini < x.fim && fim > x.ini; })) return;
          achados.push({ i: i, ini: ini, fim: fim, termo: m[0] });
        });
        if (!achados.length) return;
        achados.sort(function (x, y) { return y.fim - x.fim; }).forEach(function (x) {
          vistos[x.i] = 1;
          // a palavra fica dentro de um <span> com pontilhado cinza; o texto da fonte não muda
          no.splitText(x.fim);
          var meio = no.splitText(x.ini);
          var sp = document.createElement("span");
          sp.className = "termo"; sp.setAttribute("tabindex", "0"); sp.setAttribute("role", "button");
          sp.setAttribute("aria-expanded", "false"); sp.setAttribute("data-termo", x.i);
          meio.parentNode.insertBefore(sp, meio);
          sp.appendChild(meio);
        });
      });
    });
  }
  // balão da explicação: abre ao passar o mouse (computador) ou ao tocar na palavra (celular); fecha ao tocar fora,
  // com Esc ou ao sair com o mouse (pedido do responsável, 7/12/2026: pontilhado e balão, sem botão)
  var balao = null, termoAberto = null, fixo = false, relogioBalao = null;
  function fecharBalao() {
    clearTimeout(relogioBalao);
    if (balao) balao.hidden = true;
    if (termoAberto) { termoAberto.setAttribute("aria-expanded", "false"); termoAberto.removeAttribute("aria-describedby"); }
    termoAberto = null; fixo = false;
  }
  function abrirBalao(sp, prender) {
    clearTimeout(relogioBalao);
    if (termoAberto === sp) { if (prender) fixo = true; return; }
    fecharBalao();
    var g = GLOSSARIO[+sp.getAttribute("data-termo")];
    if (!g) return;
    if (!balao) {
      balao = document.createElement("div");
      balao.id = "termo-balao"; balao.className = "termo-balao"; balao.setAttribute("role", "tooltip");
      balao.addEventListener("mouseenter", function () { clearTimeout(relogioBalao); });
      balao.addEventListener("mouseleave", function () { if (!fixo) relogioBalao = setTimeout(fecharBalao, 250); });
      document.body.appendChild(balao);
    }
    balao.innerHTML = esc(g[1]) + (g[2] ? ' <a href="' + g[2] + '">Saiba mais</a>' : "");
    balao.hidden = false;
    var r = sp.getBoundingClientRect(), largura = Math.min(288, document.documentElement.clientWidth - 16);
    balao.style.maxWidth = largura + "px";
    var esq = Math.max(8, Math.min(r.left + window.scrollX + r.width / 2 - balao.offsetWidth / 2, window.scrollX + document.documentElement.clientWidth - balao.offsetWidth - 8));
    var topo = r.top + window.scrollY - balao.offsetHeight - 10;
    balao.classList.toggle("abaixo", r.top - balao.offsetHeight - 10 < 0);
    if (r.top - balao.offsetHeight - 10 < 0) topo = r.bottom + window.scrollY + 10;
    balao.style.left = esq + "px"; balao.style.top = topo + "px";
    sp.setAttribute("aria-expanded", "true"); sp.setAttribute("aria-describedby", "termo-balao");
    termoAberto = sp; fixo = !!prender;
  }
  var comRato = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  if (comRato) {
    document.addEventListener("mouseover", function (ev) {
      var sp = ev.target.closest && ev.target.closest("span.termo");
      if (sp) abrirBalao(sp, false);
    });
    document.addEventListener("mouseout", function (ev) {
      var sp = ev.target.closest && ev.target.closest("span.termo");
      if (sp && sp === termoAberto && !fixo) relogioBalao = setTimeout(fecharBalao, 250);
    });
  }
  document.addEventListener("click", function (ev) {
    var sp = ev.target.closest && ev.target.closest("span.termo");
    if (sp) {
      ev.preventDefault();  // dentro de «O que levar», tocar na palavra não marca a caixinha
      if (termoAberto === sp && fixo) fecharBalao(); else abrirBalao(sp, true);
      return;
    }
    if (balao && !balao.hidden && !(ev.target.closest && ev.target.closest("#termo-balao"))) fecharBalao();
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") { fecharBalao(); return; }
    var sp = ev.target.closest && ev.target.closest("span.termo");
    if (sp && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); if (termoAberto === sp) fecharBalao(); else abrirBalao(sp, true); }
  });
  window.addEventListener("resize", fecharBalao);
  explicarTermos(document);
  new MutationObserver(function (lista) {
    lista.forEach(function (m) { [].forEach.call(m.addedNodes, function (n) { if (n.nodeType === 1) { marcarExternos(n.parentNode || n); explicarTermos(n); } }); });
  }).observe(document.body, { childList: true, subtree: true });

  var pagina = document.body.getAttribute("data-pagina");
  // Contador anônimo de acessos (11/12/2026, pedido do responsável; não depende dos cookies): manda ao servidor da busca
  // só a ação e o código do curso, uma vez por curso e por ação em cada visita (sessionStorage). Nada que identifique a
  // pessoa. «acesso» = página do curso aberta; «inscricao» = clique no botão que leva à inscrição. Totais na página Números.
  var URL_CONTADOR = "https://estudar-busca-frase.tools-for-lab.workers.dev/visto";
  function contar(acao, curso) {
    if (!curso || !navigator.sendBeacon) return;
    var chave = "contado-" + acao + "-" + curso;
    try { if (sessionStorage.getItem(chave)) return; sessionStorage.setItem(chave, "1"); } catch (e) {}
    try { navigator.sendBeacon(URL_CONTADOR, JSON.stringify({ a: acao, c: curso })); } catch (e) {}
  }
  function cursoDaPagina() {
    var m = location.pathname.match(/\/curso-[^\/]*-c-([0-9a-f]{8})\.html$/i);
    return m ? "C-" + m[1].toLowerCase() : "";
  }
  function cursoDoCartao(el) {
    if (el.closest(".curso-pagina")) return cursoDaPagina();
    var cartao = el.closest(".curso, .ficha"); if (!cartao) return "";
    var m = (cartao.id || "").match(/^curso-C-([0-9a-f]{8})$/i);
    if (m) return "C-" + m[1].toLowerCase();
    var link = cartao.querySelector('a[href*="curso-"]');
    m = link && (link.getAttribute("href") || "").match(/-c-([0-9a-f]{8})\.html/i);
    return m ? "C-" + m[1].toLowerCase() : "";
  }
  // Cobertura do Google Analytics (12/12/2026): o mesmo contador regista, sem cookie e sem nada que identifique a pessoa,
  // uma «visita» por sessão («sim» = medida pelo GA, «nao» = pediu para não ser medida; até ao fim do aviso de cookies,
  // também «pendente») e os cliques no botão da página Sobre («cookies-nao» = deixar de ser medido, «cookies-sim» =
  // voltar). Os totais ficam em estado/visitas.json, não no site.
  function contarSite(acao, estado) {
    if (!navigator.sendBeacon) return;
    var chave = "contado-" + acao;
    try { if (sessionStorage.getItem(chave)) return; sessionStorage.setItem(chave, "1"); } catch (e) {}
    try { navigator.sendBeacon(URL_CONTADOR, JSON.stringify({ a: acao, e: estado || "" })); } catch (e) {}
  }
  if (cursoDaPagina()) contar("acesso", cursoDaPagina());
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest("a.botao");
    if (a && a.closest(".curso, .ficha, .curso-pagina")) contar("inscricao", cursoDoCartao(a));
  }, true);
  // Medição (Google Analytics): só envia se a pessoa aceitou os cookies (ver o bloco do aviso, mais abaixo).
  function medir(nome, dados) {
    if (!window.__gaLigado || typeof window.gtag !== "function") return;
    dados = dados || {}; dados.pagina = pagina;
    if (saindo) dados.transport_type = "beacon";
    window.gtag("event", nome, dados);
  }
  // Evento seguido de mudança de página (busca por frase, 11/12/2026): sem esperar, o navegador sai antes de o GA enviar
  // e o evento perde-se. Envia por «beacon» e só muda de página quando o GA confirma, ou ao fim de 1 s, o que vier primeiro.
  function medirEIr(nome, dados, url) {
    var foi = false;
    function ir() { if (!foi) { foi = true; location.href = url; } }
    if (!window.__gaLigado || typeof window.gtag !== "function") { ir(); return; }
    dados = dados || {}; dados.pagina = pagina; dados.transport_type = "beacon"; dados.event_callback = ir;
    setTimeout(ir, 1000);
    window.gtag("event", nome, dados);
  }
  // Clique num link do próprio site que abre na mesma aba (11/12/2026): segura a navegação até o GA confirmar (até 1 s).
  // Ctrl, Cmd, Shift, botão do meio ou link para outra aba seguem normais (a página atual fica aberta). Dentro do Instagram,
  // Facebook, TikTok e LinkedIn (APP_INTERNO) até o link «para outra aba» abre na mesma tela: aí também se segura.
  function medirLink(ev, a, nome, dados) {
    var mesmaAba = !a.target || a.target === "_self" || !!APP_INTERNO;
    if (!mesmaAba || ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || a.hasAttribute("download")) {
      medir(nome, dados); return;
    }
    ev.preventDefault();
    medirEIr(nome, dados, a.href);
  }
  // Medições que esperam a pessoa parar (busca digitada, lista vazia, sugestão; 1,5 s): se ela sair da página
  // ou trocar de aba antes, vão na hora, por beacon (11/12/2026). Antes perdiam-se.
  var pendentes = {}, saindo = false;
  function adiar(chave, fn, ms) {
    cancelarAdiado(chave);
    pendentes[chave] = { fn: fn, t: setTimeout(function () { delete pendentes[chave]; fn(); }, ms) };
  }
  function cancelarAdiado(chave) { if (pendentes[chave]) { clearTimeout(pendentes[chave].t); delete pendentes[chave]; } }
  function despejarPendentes() {
    saindo = true;
    Object.keys(pendentes).forEach(function (k) { var p = pendentes[k]; clearTimeout(p.t); delete pendentes[k]; try { p.fn(); } catch (e) {} });
    saindo = false;
  }
  window.addEventListener("pagehide", despejarPendentes);
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "hidden") despejarPendentes(); });
  // texto digitado na busca: curto e sem nada que pareça e-mail, telefone ou documento (ninguém deve ser identificável)
  function termoSeguro(s) {
    s = (s || "").toLowerCase().replace(/\s+/g, " ").trim().slice(0, 40);
    return /@|\d{4,}/.test(s) ? "" : s;
  }
  // parte da frase que a busca não entendeu, para o Google Analytics: curta, sem números (idades, telefones,
  // endereços) e sem nada que pareça e-mail (pedido do responsável, 9/12/2026: nunca a frase inteira)
  function naoEntendiSeguro(lista) {
    var s = (lista || []).join(", ").toLowerCase();
    if (/@/.test(s)) return "";
    return s.replace(/\d+/g, " ").replace(/\s+/g, " ").replace(/^[\s,]+|[\s,]+$/g, "").slice(0, 40);
  }
  var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
               "setembro", "outubro", "novembro", "dezembro"];

  function esc(t) {
    return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  // Telefones clicáveis no celular (revisão de 23/11/2026): cada número com DDD vira um link «tel:»; o WhatsApp abre a
  // conversa (wa.me). Recebe texto sem escapar e devolve HTML seguro.
  function telefones(t, whatsapp) {
    return esc(t).replace(/(?:\(?\d{2}\)?[\s.]?)\d{4,5}[\s.-]?\d{4}\b/g, function (m) {
      var d = m.replace(/\D/g, "");
      if (d.length < 10 || d.length > 11) return m;
      return '<a class="tel" href="' + (whatsapp ? "https://wa.me/55" + d : "tel:+55" + d) + '"' + (whatsapp ? ' rel="noopener"' : "") + ">" + m + "</a>";
    });
  }
  // números com ponto de milhar (2.497), em todo o site (pedido do responsável, 14/12/2026)
  function mil(n) { return Number(n).toLocaleString("pt-BR"); }
  function dataBonita(iso) {
    if (!iso) return "";
    var p = iso.slice(0, 10).split("-");
    return parseInt(p[2], 10) + " de " + MESES[parseInt(p[1], 10) - 1] + " de " + p[0];
  }
  // Data e hora da última atualização da base (pedido do responsável, 1/12/2026). O «atualizado» dos JSON já vem no
  // horário de Brasília (construir_site.py, BRASILIA).
  function horaBrasilia(iso) {
    return iso && iso.length >= 16 ? dataBonita(iso) + ", às " + iso.slice(11, 13) + "h" + iso.slice(14, 16) + " (horário de Brasília)" : "";
  }
  function marcarAtualizacao(iso) {
    var s = document.getElementById("cursos-atualizado");
    if (s && horaBrasilia(iso)) s.textContent = "; a última atualização foi em " + horaBrasilia(iso);
  }
  // On-line para todo o Brasil; um curso on-line de uma instituição estadual (local BR-XX) só aparece no seu estado
  // (30/11/2026, turmas 100% on-line da Firjan SENAI)
  function onlineNacional(c) { return c.modalidade === "online" && !/^BR-/.test(c.local || ""); }
  // Cada ficheiro é pedido uma vez só; a lista de cursos começa a descer logo ao abrir a página (30/11/2026)
  var PEDIDOS = {};
  function carregar(url) {
    if (!PEDIDOS[url]) {
      PEDIDOS[url] = fetch(url, { cache: "no-cache" }).then(function (r) {
        if (!r.ok) throw new Error(url);
        return r.json();
      }).then(function (d) { return d && d.padrao_curso ? hidratar(d) : d; });
      PEDIDOS[url].catch(function () { delete PEDIDOS[url]; });
    }
    return PEDIDOS[url];
  }
  // Versão leve dos cursos (construir_site.py/gravar_versao_web): repõe os campos vazios e os «destino» partilhados
  function hidratar(d) {
    function repor(r, padrao) {
      for (var k in padrao) {
        if (!(k in r)) r[k] = typeof padrao[k] === "object" && padrao[k] !== null ? JSON.parse(JSON.stringify(padrao[k])) : padrao[k];
      }
      if (typeof r.destino === "number") r.destino = d.destinos[r.destino];
      return r;
    }
    var cam = d.caminhos || { p: [], c: {} };
    d.cursos.forEach(function (c) {
      repor(c, d.padrao_curso);
      var pc = cam.p[cam.c[c.id]];
      if (pc) c.caminho = { url: pc[0], texto: pc[1] };
      (c.turmas || []).forEach(function (t) { repor(t, d.padrao_turma); });
    });
    return { atualizado: d.atualizado, cursos: d.cursos, estudo_livre: d.estudo_livre || [] };
  }
  function el(id) { return document.getElementById(id); }

  // celular: o botão «Menu» abre e fecha os links do topo (16/12/2026)
  (function () {
    var botao = el("menu-botao"), menu = el("menu-principal");
    if (!botao || !menu) return;
    botao.addEventListener("click", function () {
      var abrir = botao.getAttribute("aria-expanded") !== "true";
      botao.setAttribute("aria-expanded", abrir ? "true" : "false");
      menu.classList.toggle("aberto", abrir);
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && menu.classList.contains("aberto")) { menu.classList.remove("aberto"); botao.setAttribute("aria-expanded", "false"); botao.focus(); }
    });
  })();
  // O dia muda à meia-noite de Brasília, não à meia-noite do relógio de quem abre o site (pedido do responsável, 28/11/2026)
  // 4/12/2026: o formatador e o resultado ficam guardados um minuto. Criar um Intl.DateTimeFormat a cada chamada
  // (milhares por página da lista, uma por curso e por turma) ocupava ~90% do tempo de desenhar a lista.
  var fmtHoje = null, hojeGuardado = "", hojeValidoAte = 0;
  function hojeIso() {
    var agora = Date.now();
    if (hojeGuardado && agora < hojeValidoAte) return hojeGuardado;
    var v = "";
    try {
      if (!fmtHoje) fmtHoje = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit" });
      var p = {};
      fmtHoje.formatToParts(new Date(agora)).forEach(function (x) { p[x.type] = x.value; });
      if (p.year && p.month && p.day) v = p.year + "-" + p.month + "-" + p.day;
    } catch (e) { /* navegador antigo: usa o relógio do aparelho */ }
    if (!v) {
      var d = new Date(agora);
      v = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
    }
    hojeGuardado = v; hojeValidoAte = agora + 60000;
    return v;
  }
  function dataCurtaG(iso) { var p = (iso || "").slice(0, 10).split("-"); return p.length === 3 ? p[2] + "/" + p[1] : ""; }
  // Turmas lidas das páginas oficiais: some quando passa o prazo ou, sem prazo, quando a turma começa
  // Período escolhido no calendário da página de cursos ({ini, fim} em AAAA-MM-DD); null = «inscrições abertas hoje».
  var periodo = null;
  // A janela de inscrição [ini, fim] cruza o período escolhido (ou, sem período, inclui hoje)?
  function abertaNoPeriodo(ini, fim) {
    var h = hojeIso();
    ini = ini || h; fim = fim || "9999-12-31";
    if (!periodo) return ini <= h && fim >= h;
    return ini <= periodo.fim && fim >= periodo.ini;
  }
  // opções abertas de um cartão: as turmas atuais; num cartão geral (ex.: Senac SP), as turmas que reúne; senão 1 (28/11/2026)
  function opcoesAbertas(c) { return (c.turmas || []).length ? turmasAtuais(c).filter(function (t) { return !turmaAbreEmBreve(t); }).length : (c.turmas_abertas || 1); }
  // Oportunidades = curso por cidade (12/12/2026, decisão do responsável, que substitui a contagem por turma de 28/11 e
  // 9/12): o mesmo curso na mesma cidade conta 1, tenha uma turma ou vinte; o mesmo curso em três cidades conta 3. Umas
  // instituições publicam cada turma e outras não, e contar turmas comparava coisas diferentes (o Firjan SENAI era 38% do
  // total). On-line conta 1; no Distrito Federal o município é um só (Brasília), por isso cada curso conta 1.
  // A mesma regra está em construir_site.py (gravar_resumo_busca) e em paginas_lugar.py (ofertas).
  function ofertasAbertas(c) {
    if ((c.turmas || []).length && !opcoesAbertas(c)) return 0;
    // curso cuja inscrição ainda não abriu não é «inscrição aberta» (auditoria dos números, 26/12/2026: o mapa contava 645
    // em São Paulo e a página do estado, que já os tira, 607); a busca mostra-o à parte, em «abrem em breve»
    if (!(c.turmas || []).length && porAbrir(c)) return 0;
    if (c.modalidade === "online" || c.local === "BR-DF") return 1;
    return Math.max(1, cidadesDe(c).length);
  }
  // Busca por cidade (pedido do responsável, 2/12/2026): mostra também as turmas cuja inscrição abre nos próximos
  // DIAS_POR_ABRIR dias, com a data de abertura em destaque, para quem procura na sua cidade não achar a lista vazia.
  // Só a lista de cursos liga isto (comPorAbrir), e só sem período escolhido no calendário.
  var comPorAbrir = false;
  function turmaAbreEmBreve(t) {
    return comPorAbrir && !periodo && !!t.por_abrir && !!t.abertura && t.abertura > hojeIso() && diasAte(t.abertura) <= DIAS_POR_ABRIR;
  }
  function turmasAtuais(c) {
    var h = hojeIso();
    return (c.turmas || []).filter(function (t) {
      if (t.prazo ? t.prazo < h : (t.inicio && t.inicio <= h)) return false;
      if (t.por_abrir && !t.abertura) return false;  // inscrição futura sem data de abertura: não se mostra
      if (turmaAbreEmBreve(t)) return true;
      return abertaNoPeriodo(t.por_abrir ? t.abertura : "", t.prazo || t.inicio || "");
    });
  }
  // cursos que só têm inscrições futuras ficam fora das listas que não têm calendário (início, encaminhar)
  // curso sem turmas: inscrição aberta no período (sem período: hoje), ou que abre nos próximos DIAS_POR_ABRIR dias
  var DIAS_POR_ABRIR = 60;
  function porAbrir(c) { return !!(c.abertura && c.abertura > hojeIso()); }
  function janelaCurso(c) {
    if (porAbrir(c)) return periodo ? abertaNoPeriodo(c.abertura, c.inscricoes_ate || "") : diasAte(c.abertura) <= DIAS_POR_ABRIR;
    // oficina ou evento com último dia comprovado (21/12/2026, janela.py): depois desse dia sai da lista
    if (c.fim_evento && c.fim_evento < hojeIso()) return false;
    return abertaNoPeriodo("", c.inscricoes_ate || "");
  }
  function semFuturos(lista) { return (lista || []).filter(function (c) { return !c.so_futuro; }); }
  // Prazos a terminar: dias que faltam até ao fim das inscrições (0 = hoje). Só com prazo comprovado.
  var DIAS_ALERTA = 3;
  function diasAte(iso) {
    if (!iso) return null;
    var p = iso.slice(0, 10).split("-"), d = Date.UTC(+p[0], +p[1] - 1, +p[2]);
    var q = hojeIso().split("-"), h = Date.UTC(+q[0], +q[1] - 1, +q[2]);
    return Math.round((d - h) / 864e5);
  }
  function prazoProximo(c) {
    var turmas = turmasAtuais(c).filter(function (t) { return !turmaAbreEmBreve(t); });
    var prazos = (c.turmas || []).length ? turmas.map(function (t) { return t.prazo; }).filter(Boolean)
                                          : (c.inscricoes_ate ? [c.inscricoes_ate] : []);
    prazos = prazos.filter(function (x) { var n = diasAte(x); return n !== null && n >= 0; }).sort();
    return prazos[0] || "";
  }
  // «Novo no site»: o curso entrou hoje ou nos 2 dias anteriores (pedido do responsável, 25/11/2026)
  var DIAS_NOVO = 2;
  function recente(c) { var n = diasAte(c.primeiro_visto); return n !== null && n <= 0 && n >= -DIAS_NOVO; }
  function terminaEmBreve(c) { var n = diasAte(prazoProximo(c)); return n !== null && n >= 0 && n <= DIAS_ALERTA; }
  function quandoTermina(iso) {
    var n = diasAte(iso);
    return n === 0 ? "Último dia: inscrições até hoje" : n === 1 ? "Últimos dias: inscrições até amanhã"
         : "Últimos dias: inscrições até " + dataCurtaG(iso);
  }
  // «Lembrar-me»: evento de calendário (.ics) no dia do fim das inscrições, com aviso na véspera ao meio-dia.
  // Fica no telemóvel da pessoa: o site não guarda nenhum dado.
  // Agenda no iPhone e nos navegadores internos (8/12/2026, pedido do responsável: «No iOS adicionar agenda não funciona»).
  // O iPhone não abre na agenda o arquivo criado dentro da página (data:): lá o link vai para o arquivo de verdade em
  // /agenda/ (gerado por construir_site.py/gravar_agenda, com o mesmo nome e conteúdo). O navegador interno do
  // Instagram, Facebook, TikTok e LinkedIn não deixa abrir nenhum dos dois: no lugar do link aparece como sair dele.
  var UA = navigator.userAgent || "";
  var EH_IOS = /iPad|iPhone|iPod/.test(UA) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var APP_INTERNO = /Instagram/i.test(UA) ? "Instagram" : /FBAN|FBAV|FB_IAB|FBIOS/.test(UA) ? "Facebook"
    : /musical_ly|Bytedance|TikTok/i.test(UA) ? "TikTok" : /LinkedInApp/i.test(UA) ? "LinkedIn" : "";
  function chaveAgenda(titulo, link) {
    return Math.abs(String(titulo + link).split("").reduce(function (a, ch) { return (a * 31 + ch.charCodeAt(0)) | 0; }, 7));
  }
  function linkAgenda(ics, nome, arquivo, texto) {
    if (APP_INTERNO) return '<p class="lembrar-aviso">A agenda não abre dentro do ' + APP_INTERNO +
      ". Para adicionar à agenda, toque nos três pontinhos no canto da tela e escolha abrir no navegador.</p>";
    if (EH_IOS && arquivo) return '<a class="lembrar" href="/agenda/' + esc(arquivo) + '">' + texto + "</a>";
    return '<a class="lembrar" href="data:text/calendar;charset=utf-8,' + encodeURIComponent(ics) + '" download="' + esc(nome) + '">' + texto + "</a>";
  }
  function icsTexto(t) { return String(t || "").replace(/\\/g, "\\\\").replace(/([,;])/g, "\\$1").replace(/\r?\n/g, "\\n"); }
  // curso «por abrir»: o lembrete é para o dia em que a inscrição abre
  function lembrarAberturaHtml(titulo, abre, link, sitio, semArquivo) {
    var d = abre.slice(0, 10).replace(/-/g, ""), p = abre.slice(0, 10).split("-");
    var fim = new Date(+p[0], +p[1] - 1, +p[2] + 1);
    var dfim = fim.getFullYear() + ("0" + (fim.getMonth() + 1)).slice(-2) + ("0" + fim.getDate()).slice(-2);
    var agora = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
    var ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Estudar de Graça//PT-BR", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
      "UID:abre-" + d + "-" + chaveAgenda(titulo, link) + "@cursos-gratuitos",
      "DTSTAMP:" + agora, "DTSTART;VALUE=DATE:" + d, "DTEND;VALUE=DATE:" + dfim,
      "SUMMARY:" + icsTexto("Abre a inscrição: " + titulo),
      "DESCRIPTION:" + icsTexto((sitio ? sitio + ". " : "") + "A inscrição abre hoje. Confirme na página oficial: " + link),
      "URL:" + link, "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    var nome = "abre-" + titulo.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").slice(0, 40) + ".ics";
    return linkAgenda(ics, nome, semArquivo ? "" : "abre-" + d + "-" + chaveAgenda(titulo, link) + ".ics",
      "Adicionar à agenda o dia em que a inscrição abre");
  }
  // semArquivo: cartão que junta vários cursos (o título é montado aqui, não há arquivo em /agenda/ para ele)
  function lembrarHtml(titulo, prazo, link, sitio, abre, semArquivo) {
    if (!prazo || !(diasAte(prazo) >= 1)) return "";
    if (abre) return lembrarAberturaHtml(titulo, abre, link, sitio, semArquivo);
    var d = prazo.slice(0, 10).replace(/-/g, "");
    var p = prazo.slice(0, 10).split("-"), fim = new Date(+p[0], +p[1] - 1, +p[2] + 1);
    var dfim = fim.getFullYear() + ("0" + (fim.getMonth() + 1)).slice(-2) + ("0" + fim.getDate()).slice(-2);
    var agora = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
    var resumo = "Último dia de inscrição: " + titulo;
    var ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Estudar de Graça//PT-BR", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
      "UID:" + d + "-" + chaveAgenda(titulo, link) + "@cursos-gratuitos",
      "DTSTAMP:" + agora, "DTSTART;VALUE=DATE:" + d, "DTEND;VALUE=DATE:" + dfim,
      "SUMMARY:" + icsTexto(resumo),
      "DESCRIPTION:" + icsTexto((sitio ? sitio + ". " : "") + "Inscreva-se até hoje. Confirme na página oficial: " + link),
      "URL:" + link, "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT12H",
      "DESCRIPTION:" + icsTexto("Amanhã é o último dia de inscrição: " + titulo), "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    var nome = "inscricao-" + titulo.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").slice(0, 40) + ".ics";
    return linkAgenda(ics, nome, semArquivo ? "" : "prazo-" + d + "-" + chaveAgenda(titulo, link) + ".ics",
      "Adicionar o prazo à agenda do celular");
  }
  // turno pelo horário de início da turma: antes das 12h manhã, até às 18h tarde, depois noite
  function turnosDe(c) {
    if (!(c.turmas || []).length) return c.turnos || [];
    // turno pelo horário da turma («08:00 - 12:00»). Turma de dia inteiro (ex.: 08:00 - 17:00) não conta como
    // «de manhã» nem «à tarde», porque ocupa os dois (25/11/2026).
    return turmasAtuais(c).map(turnoDaTurma).filter(Boolean);
  }
  function turnoDaTurma(t) {
    var m = /(\d{1,2})[:h](\d{2})?\s*(?:-|–|às|a)?\s*(?:(\d{1,2})[:h]\d{0,2})?/.exec(t.horario || "");
    if (!m) return "";
    var ini = +m[1], fim = m[3] !== undefined ? +m[3] : null;
    if (ini >= 17) return "Noite";
    if (fim !== null && ini < 12 && fim > 13) return "";
    return ini < 12 ? "Manhã" : "Tarde";
  }
  // Bloco das unidades do curso («Onde se inscrever», «Onde são as aulas» ou «Onde é a matrícula»); também dentro de
  // «Sobre este curso» nos resultados agrupados (29/12/2026, achado da auditoria: o grupo não mostrava o endereço)
  function ondeHtml(c) {
    return c.onde_inscrever && c.onde_inscrever.length ? '<div class="onde"><p class="onde-titulo">' + esc(c.onde_titulo || "Onde se inscrever") + '</p><ul>' +
          c.onde_inscrever.map(function (u) {
            var linhas = ["<strong>" + esc(u.nome) + "</strong>"];
            var morada = [u.morada, u.bairro, u.municipio].filter(Boolean).join(", ");
            // endereço sem número («s/n»): o mapa procura também pelo nome da unidade, senão abre só a rua (29/12/2026)
            if (morada) linhas.push(esc(morada) + mapaHtml((/\bs\/n\b/i.test(morada) ? u.nome + ", " : "") + morada, c.local));
            if (u.horario) linhas.push("Atendimento: " + esc(u.horario));
            var contactos = [u.telefone ? "Telefone " + telefones(u.telefone) : "", u.whatsapp ? "WhatsApp " + telefones(u.whatsapp, true) : ""].filter(Boolean);
            if (contactos.length) linhas.push(contactos.join(" · "));
            if (u.o_que_levar) linhas.push("Leve: " + esc(u.o_que_levar));
            return "<li>" + linhas.join("<br>") + "</li>";
          }).join("") + "</ul></div>" : "";
  }
  function semAncora(u) { return String(u || "").split("#")[0]; }
  // «Abrir no mapa» (1/12/2026): link de busca do Google Maps com o endereço que a fonte deu (não usa API nem chave)
  function mapaHtml(endereco, uf) {
    if (!endereco) return "";
    var q = endereco + (uf && /^BR-/.test(uf) ? ", " + uf.slice(3) : "") + ", Brasil";
    return ' <a class="mapa" href="https://www.google.com/maps/search/?api=1&amp;query=' + encodeURIComponent(q) + '" rel="noopener">Abrir no mapa</a>';
  }
  // «O que levar» (1/12/2026): os documentos da fonte em itens para ir marcando (as marcas não se guardam)
  function levarHtml(texto) {
    var t = String(texto || "").replace(/\.$/, "").trim();
    if (!t) return "";
    // só se separa onde a fonte separou com «;» ou mudança de linha: separar por vírgulas mudava o sentido
    // («Comprovante de RG, CPF e residência»)
    var itens = t.split(/\s*(?:;|\n)\s*/);
    itens = itens.map(function (x) { return x.replace(/^\s*e\s+/, "").trim(); }).filter(Boolean);
    return '<div class="levar"><p class="levar-titulo">O que levar</p><ul>' + itens.map(function (x) {
      return '<li><label><input type="checkbox"> ' + esc(x.charAt(0).toUpperCase() + x.slice(1)) + "</label></li>"; }).join("") + "</ul></div>";
  }
  // «Ver o caminho em … em …» (28/12/2026, pedido do responsável): link para a página da área (as etapas, do curso
  // curto ao técnico) no fim do cartão da busca. Antes só se chegava a essas páginas vindo do Google. Ficou no lugar
  // de «Mandar para o meu WhatsApp» (1/12 a 28/12/2026), tirado porque quase ninguém usava (1 clique em 28 dias).
  function caminhoHtml(c) {
    if (!c.caminho) return "";
    return '<p class="caminho-area"><a href="' + esc(c.caminho.url) + '">Ver o caminho em ' + esc(c.caminho.texto) + "</a>" +
      "<span>Do curso curto ao técnico: os outros cursos gratuitos desta área.</span></p>";
  }
  // «Ouvir» (1/12/2026): lê o cartão em voz alta com a voz do próprio aparelho (speechSynthesis); sem custo
  var VOZ = typeof window !== "undefined" && "speechSynthesis" in window && typeof SpeechSynthesisUtterance !== "undefined";
  function ouvirHtml() { return VOZ ? '<button type="button" class="ouvir" data-ouvir aria-pressed="false">Ouvir</button>' : ""; }
  if (!VOZ) document.addEventListener("DOMContentLoaded", function () { document.querySelectorAll("[data-ouvir]").forEach(function (b) { b.remove(); }); });
  if (VOZ) {
    document.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-ouvir]");
      if (!b) return;
      var falando = b.getAttribute("aria-pressed") === "true";
      window.speechSynthesis.cancel();
      document.querySelectorAll("[data-ouvir][aria-pressed=true]").forEach(function (x) { x.setAttribute("aria-pressed", "false"); x.textContent = "Ouvir"; });
      if (falando) return;
      var alvo = b.closest("li.curso, main, article") || document.body;
      var partes = [];
      alvo.querySelectorAll("h1, h2, .entidade, .factos li, .perfil-marca, .vagas-aviso, .requisitos li, .onde li > strong, .prazo, .info-bloco p, .info-ocupacoes li")
        .forEach(function (n) { var t = n.innerText || n.textContent; if (t && partes.indexOf(t.trim()) < 0) partes.push(t.trim()); });
      var u = new SpeechSynthesisUtterance(partes.join(". ").replace(/·/g, ",").replace(/R\$\s?/g, "reais ").slice(0, 3000));
      u.lang = "pt-BR";
      var vozes = window.speechSynthesis.getVoices().filter(function (v) { return /^pt(-|_)BR/i.test(v.lang); });
      if (vozes.length) u.voice = vozes[0];
      u.rate = 0.95;
      u.onend = u.onerror = function () { b.setAttribute("aria-pressed", "false"); b.textContent = "Ouvir"; };
      b.setAttribute("aria-pressed", "true"); b.textContent = "Parar";
      window.speechSynthesis.speak(u);
      // medida do uso (29/12/2026): conta quando alguém manda ler, com o tipo de página
      try { medir("ouvir", { onde: b.closest("li.curso") ? "resultado_busca" : (location.pathname.split("/").pop() || "index.html").replace(/-c-[0-9a-f]+\.html$/, "").slice(0, 60) }); } catch (e) {}
    });
  }

  function turmaHtml(t, comBotao, tituloCurso, curso) {
    var l = ["<strong>" + esc(t.unidade || (t.local && t.local.nome) || "") + "</strong>" + (t.cidade ? " (" + esc(t.cidade) + ")" : "")];
    // «Dias» às vezes repete o período («23/11/2026 a 18/12/2026»), que já aparece no início da linha
    var diasT = /^\s*\d{1,2}\/\d{1,2}(\/\d{2,4})?\s*(a|até|-)\s*\d{1,2}\/\d{1,2}(\/\d{2,4})?\s*$/i.test(t.dias || "") && t.inicio ? "" : t.dias;
    var quando = [t.inicio ? dataCurtaG(t.inicio) + (t.fim ? " a " + dataCurtaG(t.fim) : "") : "", t.horario, diasT]
      .filter(Boolean).join(" · ");
    if (quando) l.push(esc(quando));
    var urgente = t.prazo && diasAte(t.prazo) >= 0 && diasAte(t.prazo) <= DIAS_ALERTA;
    if (t.por_abrir && t.abertura) l.push('<span class="prazo">Inscrições de ' + esc(dataBonita(t.abertura)) + (t.prazo ? " a " + esc(dataBonita(t.prazo)) : "") + "</span>");
    else l.push(t.prazo ? '<span class="prazo' + (urgente ? ' urgente' : '') + '">' + (urgente ? esc(quandoTermina(t.prazo)) : "Inscrições até " + esc(dataBonita(t.prazo))) + "</span>"
           : t.inscricao === "pagina" ? '<span class="prazo">Prazo de inscrição não indicado: confirme na página da turma</span>'
           : '<span class="prazo">Inscrições abertas. O prazo não está indicado: inscreva-se antes do início da turma</span>');
    // Detalhes da turma: no celular cada curso ocupava ~1,5 ecrã. Na lista, ficam numa caixa «Ver detalhes da turma»
    // que abre ao tocar (decisão do responsável, 23/11/2026); nas fichas para imprimir (sem botão) ficam à vista.
    var det = [], tipos = [];
    if (t.info) det.push(esc(t.info));
    if (t.inscricao === "online") l.push(t.info ? "Inscrição pela internet." : "Aulas on-line ao vivo. Inscrição pela internet.");
    if (t.inscricao === "presencial") l.push("Inscrição presencial" + (t.local_texto ? " em: " + esc(t.local_texto) + (comBotao ? mapaHtml(t.local_texto, curso && curso.local) : "") : " na unidade"));
    if (t.inscricao !== "pagina" && t.telefone) { det.push("Dúvidas: " + telefones(t.telefone)); tipos.push("telefone"); }
    var reqs = requisitosDe(curso, t);
    if (reqs.length) l.push(requisitosHtml(reqs));
    if (t.documentos) { det.push(comBotao ? levarHtml(t.documentos) : "Documentos: " + esc(t.documentos.replace(/\.$/, ""))); tipos.splice(tipos.indexOf("telefone") >= 0 ? tipos.length - 1 : tipos.length, 0, "documentos"); }
    // turma com local de inscrição próprio (Centec presencial): não mostrar também a morada da unidade
    var u = (t.inscricao === "presencial" && t.local_texto) ? null : t.local;
    if (u) {
      var morada = [u.morada, u.bairro, u.municipio].filter(Boolean).join(", ");
      if (morada) { det.push(esc(morada) + (comBotao ? mapaHtml(morada, curso && curso.local) : "")); tipos.push("endereço"); }
      if (u.telefone) { det.push("Telefone " + telefones(u.telefone)); if (tipos.indexOf("telefone") < 0) tipos.push("telefone"); }
    }
    if (det.length && comBotao) {
      var ordem = ["documentos", "endereço", "telefone"].filter(function (x) { return tipos.indexOf(x) >= 0; });
      var rotulo = ordem.length ? ordem.length === 1 ? ordem[0] : ordem.slice(0, -1).join(", ") + " e " + ordem[ordem.length - 1] : "";
      l.push('<details class="turma-detalhes"><summary>Mais detalhes da turma' + (rotulo ? " <span>(" + esc(rotulo) + ")</span>" : "") +
             "</summary>" + det.join("<br>") + "</details>");
    } else {
      l = l.concat(det);
    }
    if (comBotao) {
      var b = destinoBotao(t.destino, true, t.inscricao);
      if (b.nota) l.push(guiaHtml(b.nota, "span"));
      l.push('<a class="botao acao" href="' + esc(t.link) + '" rel="noopener">' + esc(b.rotulo) + "</a>");
    }
    if (comBotao && tituloCurso) l.push(lembrarHtml(tituloCurso, t.prazo, t.link, [t.unidade, t.cidade].filter(Boolean).join(", ")));
    return "<li>" + l.join("<br>").replace(/<br>(<details|<div class="requisitos")/g, "$1").replace(/(<\/details>|<\/ul><\/div>)<br>/g, "$1") + "</li>";
  }

  // Requisitos num lugar só (pedido do responsável, 25/11/2026): substitui o questionário «Posso me inscrever?» e a
  // linha «Requisitos:» soltas. Nas turmas, os requisitos da turma (idade, escolaridade) vêm primeiro e os do curso
  // (renda, público, outros) juntam-se a eles.
  var ESCOLARIDADE_TXT = {
    "Saber ler e escrever": "Saber ler e escrever", "Fundamental incompleto": "Ter estudado parte do ensino fundamental",
    "Fundamental completo": "Ter o ensino fundamental completo", "Médio incompleto": "Ter começado o ensino médio",
    "Médio completo": "Ter o ensino médio completo", "Superior": "Ter curso superior"
  };
  // Requisitos: o texto da fonte, sem reescrever (decisão do responsável, 25/11/2026: reescrever pode mudar o sentido;
  // a ferramenta pode errar). Só se tiram espaços a mais e a pontuação do fim, e a primeira letra fica maiúscula.
  function simples(x) {
    x = String(x || "").replace(/\s+/g, " ").trim().replace(/[.;,]\s*$/, "");
    return x.charAt(0).toUpperCase() + x.slice(1);
  }
  // um requisito por linha: separa por linhas, por «;», por fim de frase e antes dos rótulos da fonte («Requisito de Idade:»,
  // «Escolaridade mínima:», «Idade maior ou igual…»), sem apagar nenhuma palavra
  function partesDe(texto) {
    return String(texto || "")
      // uma linha da fonte é um requisito; tira a numeração do início («1)», «2.», «a)») para não ficar solta
      .replace(/\s*\n+\s*/g, "; ")
      .replace(/(^|;\s*)(?:\d{1,2}|[a-e])[).]\s+/g, "$1")
      .replace(/\s+(?:\d{1,2})\)\s+(?=[A-ZÀ-Ú])/g, "; ")
      .replace(/\s+(?=Requisito\s+(?:de\s+idade|espec[íi]fico)\s*:)/gi, "; ")
      .replace(/(Requisito\s+de)\s+(Idade)/gi, "$1\u0001$2")  // «Requisito de Idade:» fica junto
      .replace(/([^;\s–:-])\s+(?=(?:Escolaridade|Idade)(?:\s+m[íi]nima)?\s*:)/g, "$1; ")  // depois de «–» ou «:» não corta
      .replace(/([^;\s–:-])\s+(?=Idade\s+(?:m[íi]nima|maior|igual|a partir))/g, "$1; ")
      .split(/;\s*|\.\s+(?=[A-ZÀ-Ú])/).map(function (p) { return p.replace(/\u0001/g, " "); })
      .map(function (p) { return p.trim(); }).filter(Boolean);
  }

  function requisitosDe(c, t) {
    // 1.º o texto da fonte (escolaridade da turma, requisitos do curso, renda, público), uma parte por linha;
    // 2.º só o que a fonte não diz por escrito, a partir dos números lidos (idade) e dos campos do curso.
    var fonte = [];
    if (t && t.escolaridade && !/\([^)]*$/.test(t.escolaridade)) {  // cortada na fonte: vale a do texto do curso
      partesDe(t.escolaridade).map(simples).forEach(function (x, i) { fonte.push(i === 0 && !/^escolaridade/i.test(x) ? "Escolaridade: " + x : x); });
    }
    if (c) {
      partesDe(c.requisitos).map(simples).forEach(function (x) { fonte.push(x); });
      if (c.renda && !fonte.some(function (x) { return /renda|sal[áa]rio/i.test(x); })) fonte.push(simples(c.renda));
      if (c.exclusivo_para && !jaDito(c.exclusivo_para, fonte)) fonte.push(simples(c.exclusivo_para));
    }
    var falaIdade = fonte.some(function (x) { return /\bidade\b|\banos\b/i.test(x) && !/renda|escolaridade/i.test(x); });
    var numIdade = function (x) { var m = /(\d+)\s*anos\b/i.exec(x); return m && !/renda|escolaridade/i.test(x) ? +m[1] : null; };
    var idadesFonte = fonte.map(numIdade).filter(function (n) { return n !== null; });
    var temEscola = fonte.some(function (x) { return /escolaridade|ensino (fundamental|m[ée]dio)|alfabetiz|superior/i.test(x); });
    var gerados = [];
    var idade = function (min, max) {
      return min && max ? "Ter de " + min + " a " + max + " anos" : min ? "Ter " + min + " anos ou mais" : max ? "Ter até " + max + " anos" : "";
    };
    var min = (t && t.idade_minima) || (c && c.idade_minima), max = (t && t.idade_maxima) || (c && c.idade_maxima);
    if ((min || max) && !falaIdade && !(min && idadesFonte.indexOf(+min) >= 0) && !(!min && max && idadesFonte.indexOf(+max) >= 0)) gerados.push(idade(min, max));
    if (c && !temEscola && c.escolaridade && ESCOLARIDADE_TXT[c.escolaridade]) gerados.push(ESCOLARIDADE_TXT[c.escolaridade]);
    if (c && /aperfei[cç]oamento/i.test(c.documentos || "") && !fonte.some(function (x) { return /experi[êe]ncia/i.test(x); }))
      gerados.push("Ter experiência na área (é um curso de aperfeiçoamento)");
    // sem repetir: compara sem o rótulo («Escolaridade mínima:», «Requisito de Idade:»…) e sem maiúsculas
    var chave = function (x) {
      return x.toLowerCase().replace(/^(requisito\s+(de\s+idade|espec[íi]fico)|escolaridade(\s+m[íi]nima|\s+a\s+partir\s+de)?|idade(\s+m[íi]nima)?)\s*:\s*/, "")
              .replace(/[^a-z0-9à-ú]+/g, " ").trim();
    };
    var vistos = {};
    var porCurso = fonte.filter(function (x) { return /^[A-ZÀ-Ú0-9 \/]{4,}\s+[–-]\s/.test(x); }).length >= 2;
    var saida = [];
    gerados.concat(fonte).forEach(function (x) {
      var k = chaveIdade(x) || chave(x);
      if (k && (!vistos[k] || (porCurso && fonte.indexOf(x) >= 0))) { vistos[k] = 1; saida.push(x); }
    });
    return saida;
  }
  // a mesma regra de cartao_curso.py (auditoria de 8/12/2026): linha que só diz a idade mínima tem uma chave só
  var PALAVRAS_IDADE = {};
  "o a aluno aluna candidato candidata devera deverá no na do da de inicio início curso ter possuir idade minima mínima minimo mínimo anos completos ou mais a partir maior igual"
    .split(" ").forEach(function (w) { PALAVRAS_IDADE[w] = 1; });
  function chaveIdade(x) {
    var m = /(\d+)\s*anos/i.exec(x);
    if (!m) return "";
    var resto = (x.toLowerCase().match(/[a-zà-ú]+/g) || []).filter(function (w) { return !PALAVRAS_IDADE[w]; });
    return resto.length ? "" : "idade:" + m[1];
  }
  function jaDito(texto, fonte) {
    var palavras = {}; (String(texto).toLowerCase().match(/[a-zà-ú]{5,}/g) || []).forEach(function (w) { palavras[w] = 1; });
    var lista = Object.keys(palavras); if (!lista.length) return false;
    var junto = fonte.join(" ").toLowerCase();
    var n = lista.filter(function (w) { return junto.indexOf(w.slice(0, 6)) >= 0; }).length;
    return n >= Math.max(2, lista.length * 0.5);
  }
  function requisitosHtml(itens) {
    if (!itens.length) return "";
    return '<div class="requisitos"><p class="requisitos-titulo">Requisitos</p><ul>' +
      itens.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul></div>";
  }

  // Botão e nota a partir do destino do link (paginas.py: curso, acesso, lista, pdf, formulario, inicio, geral).
  // Regra do projeto: quem clica tem de saber que página vai abrir e o que fazer lá.
  function destinoBotao(d, emTurma, inscricao, jaTemGuiaGovbr) {
    d = d || {};
    var conta = d.conta || "";
    var govbr = /gov\.br/i.test(conta);
    var extra = d.nota ? " " + esc(d.nota) : "";
    var umaConta = /^conta\b/i.test(conta) ? "uma " + conta : "uma conta em " + conta;
    // 26/12/2026 (auditoria): se a nota da fonte já fala da conta, não repetir a frase (igual a cartao_curso.py)
    var precisaConta = conta && d.tipo !== "acesso" && !/\bconta\b|cadastr/i.test(d.nota || "") ? " Para se inscrever, é preciso entrar com " + esc(umaConta) + "." +
      (govbr && !jaTemGuiaGovbr ? ' Veja como criar a conta e subir de nível em <a href="antes.html#govbr">Antes de se inscrever</a>.' : "") : "";
    switch (d.tipo) {
      case "curso":
        return { rotulo: emTurma ? "Ver esta turma e se inscrever" : "Ver o curso e se inscrever", nota: (precisaConta + extra).trim() };
      case "acesso":
        return { rotulo: "Entrar no " + (conta || "site") + " e se inscrever",
                 nota: "O botão abre a página de acesso" + (conta ? " do " + esc(conta) : "") + ", não o curso." + (d.nota && !/\bconta\b/i.test(d.nota) ? "" : " Entre com a sua conta.") +
                       (d.nota ? extra : " Se ainda não tem conta, é preciso criar uma nessa página. Depois de entrar, clique outra vez no botão.") };
      case "lista":
        // turma presencial sem página própria (ex.: Centec): a inscrição é na unidade e o botão serve só para conferir
        // (pedido do responsável, 23/11/2026)
        if (emTurma && inscricao === "presencial")
          return { rotulo: "Conferir na página " + (d.nome ? "do " + d.nome : "oficial"),
                   nota: "Esta turma não tem página própria: o botão abre a lista geral" + (d.nome ? " do " + esc(d.nome) : "") + ", só para conferir. " +
                         (d.procurar ? "Lá, procure “" + esc(d.procurar) + "”." : "Lá, procure o nome do curso.") + extra };
        return { rotulo: "Abrir a lista de cursos", nota: "O botão abre uma lista geral, não o curso. " +
                 (d.procurar ? "Na lista, procure “" + esc(d.procurar) + "”." : "Na lista, procure o nome do curso.") + precisaConta + extra };
      case "inicio":
        return { rotulo: "Abrir o site oficial", nota: "O botão abre a página inicial do site, não o curso. " +
                 (d.procurar ? "Procure “" + esc(d.procurar) + "”." : "Procure o nome do curso.") + precisaConta + extra };
      case "pdf":
        return { rotulo: "Ver o edital (PDF)", nota: "O botão abre o documento completo, em PDF." + extra };
      // 21/12/2026: marcado como edital, mas o link é uma página (notícia oficial, página do processo seletivo)
      case "pagina":
        return { rotulo: "Ver na página oficial", nota: "O botão abre a página oficial com as informações deste processo seletivo." + extra };
      case "formulario":
        return { rotulo: "Abrir o formulário de inscrição", nota: "O botão abre o formulário de inscrição deste curso." + precisaConta + extra };
      case "geral":
        return { rotulo: "Ver na página oficial", nota: "A página oficial não mostra este curso diretamente: confirme com a entidade antes de ir." };
      default:
        return { rotulo: inscricao === "online" ? "Fazer a inscrição on-line" : emTurma ? "Ver na página oficial" : "Procurar este curso na página oficial", nota: "" };
    }
  }

  // A instrução do botão, sempre logo antes dele, com título próprio (25/12/2026; igual a guia_html em cartao_curso.py)
  function guiaHtml(nota, tag) {
    tag = tag || "p";
    return nota ? "<" + tag + ' class="guia-link"><span class="guia-titulo">Ao clicar no botão</span> ' + nota + "</" + tag + ">" : "";
  }

  // Nota do destino em texto simples (para a ficha impressa e o texto do WhatsApp)
  function notaSimples(d, emTurma) {
    if (!d || d.tipo === "curso" && !d.conta) return "";
    return destinoBotao(d, emTurma, "").nota.replace(/<[^>]+>/g, "").replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/&#39;/g, "'");
  }
  var GRATUIDADE_AVISO = "A página oficial não diz por escrito que este curso é gratuito: confirme antes de se inscrever";
  // Descrição: um texto reescrito pela rotina mostra-se como resumo; o texto copiado da página oficial, sem rótulo.
  // curta = cartão da lista de cursos: a descrição mostra 2 linhas e um botão «ler mais» (revisão do celular, 23/11/2026)
  function descricaoHtml(c, curta) {
    if (!c.descricao) return "";
    return '<p class="descricao' + (curta ? ' curta' : '') + '">' + (c.descricao_origem === "pagina" ? "" : '<span class="rotulo">Em resumo:</span> ') +
      esc(c.descricao) + "</p>";
  }
  function idCartao(c, i) { return "curso-" + (c.id ? String(c.id).replace(/[^\w-]/g, "") : i); }

  var TODO_BRASIL = "Todo o Brasil";
  function preencherOnde(select, locais, valor) {
    // o site é para o país todo: os estados aparecem só pelo nome («Ceará», não «Brasil – Ceará») e por ordem
    // alfabética, depois de «Todo o Brasil» e «On-line» (pedido do responsável, 22/11/2026)
    // «Todo o Brasil» era «Mostrar tudo» até 8/12/2026: os outros filtros continuam valendo, então não é «tudo»
    var html = '<option value="">' + TODO_BRASIL + '</option>';
    var nome = function (l) { return String(l.rotulo || "").replace(/^Brasil\s*[–-]\s*/, ""); };
    var online = locais.filter(function (l) { return l.id === "online"; });
    var estados = locais.filter(function (l) { return l.id !== "online"; })
      .sort(function (a, b) { return nome(a).localeCompare(nome(b), "pt-BR"); });
    online.concat(estados).forEach(function (l) {
      html += '<option value="' + esc(l.id) + '"' + (l.id === valor ? " selected" : "") + ">" + esc(nome(l)) + "</option>";
    });
    // região vinda de uma frase: entra como opção só quando escolhida (o seletor de sempre continua com os estados)
    if (/^regiao-/.test(valor || "") && NOME_REGIAO[valor.slice(7)]) {
      html += '<option value="' + esc(valor) + '" selected>Região ' + esc(NOME_REGIAO[valor.slice(7)]) + " (" + REGIOES[valor.slice(7)].length + " estados)</option>";
    }
    select.innerHTML = html;
  }

  // «O que facilita para você?»: o curso passa nesta opção? (usada no filtro e para contar)
  // Turmas abertas de um curso nas cidades indicadas (19/12/2026, pedido do responsável): com uma cidade escolhida, os
  // filtros que dependem da turma (turno, idade, prazo acabando) olham só as turmas dessa cidade (ou das cidades a até
  // 50 km), as mesmas que o cartão mostra. Antes, «Campinas + À noite» trazia um curso cuja turma à noite era na capital.
  // Sem turma nessas cidades (curso válido em todo o estado), vale o curso inteiro, como no cartão.
  function turmasNasCidades(c, cidades) {
    var n = function (t) { return semAcentos(t || "").replace(/[^a-z0-9]+/g, " ").trim(); };
    var alvo = cidades.map(n);
    var lista = turmasAtuais(c).filter(function (t) { return alvo.indexOf(n(t.cidade || (t.local && t.local.municipio) || "")) >= 0; });
    return lista.length ? lista : null;
  }
  function prazoDasTurmas(turmas) {
    return turmas.filter(function (t) { return !turmaAbreEmBreve(t); }).map(function (t) { return t.prazo; })
      .filter(function (x) { var d = diasAte(x); return x && d !== null && d >= 0; }).sort()[0] || "";
  }
  function passaBarreira(c, id, turmas) {
    var turnos = turmas ? turmas.map(turnoDaTurma).filter(Boolean) : null;
    if (id === "noite") return (turnos || turnosDe(c)).indexOf("Noite") >= 0;
    if (id === "manha") return (turnos || turnosDe(c)).indexOf("Manhã") >= 0;
    if (id === "tarde") return (turnos || turnosDe(c)).indexOf("Tarde") >= 0;
    // aceita menores de 18 anos: idade mínima abaixo de 18 escrita na fonte (no curso ou numa turma aberta)
    if (id === "jovens") {
      var idades = [c.idade_minima].concat((turmas || ((c.turmas || []).length ? turmasAtuais(c) : [])).map(function (t) { return t.idade_minima; }))
        .map(function (x) { return parseInt(x, 10); }).filter(function (x) { return !isNaN(x); });
      return idades.some(function (x) { return x < 18; });
    }
    // aulas sem internet (20/12/2026, decisão do responsável): a fonte diz que não precisa, ou o curso é só presencial
    // (sem a fonte dizer que precisa). A inscrição pode ser pela internet: o botão fala das aulas.
    if (id === "sem_internet") return c.internet === "Não" || (c.modalidade === "presencial" && c.internet !== "Sim");
    if (id === "sem_escolaridade") return ["Nenhuma", "Saber ler e escrever"].indexOf(c.escolaridade) >= 0;
    if (id === "ajuda") return !!c.ajuda && !/^n[aã]o/i.test(c.ajuda);
    if (id === "reservadas") return !!(c.etiquetas || []).length;
    // «Para pessoas com deficiência» (pedido do responsável, 27/11/2026): cursos só para elas, com vagas reservadas para elas
    // ou com acessibilidade confirmada na página oficial
    if (id === "acessivel") return !!(c.acessibilidade || []).length ||
      (c.etiquetas || []).some(function (e) { return /defici/i.test(e.texto || ""); });
    if (id === "fecha_breve") {
      if (!turmas) return terminaEmBreve(c);
      var n = diasAte(prazoDasTurmas(turmas));
      return n !== null && n >= 0 && n <= DIAS_ALERTA;
    }
    if (id === "recente") return recente(c);
    return true;
  }
  // botões que não encontram nenhum curso ficam escondidos e voltam sozinhos quando houver cursos (25/11/2026).
  // Tira também a opção da escolha (vinda de um link antigo), para a lista não ficar vazia sem botão para desmarcar.
  function esconderSemCursos(ul, atributo, escolhidas, temCurso) {
    if (!ul) return;
    ul.querySelectorAll("button[" + atributo + "]").forEach(function (b) {
      var id = b.getAttribute(atributo), vazio = !temCurso(id);
      b.parentNode.hidden = vazio;
      var i = escolhidas.indexOf(id);
      if (vazio && i >= 0) { escolhidas.splice(i, 1); b.setAttribute("aria-pressed", "false"); }
    });
  }
  function necessidadeTemCurso(cursos) {
    return function (id) { return cursos.some(function (c) { return (c.necessidades || []).indexOf(id) >= 0; }); };
  }

  // Busca por palavra: cada palavra digitada tem de aparecer como palavra inteira no texto do curso, não dentro de
  // outra («excel» não acha «excelência»). Aceita até 3 letras a mais no fim, para plurais e flexões
  // («curso» acha «cursos», «eletricist» acha «eletricista»). Com várias palavras, todas têm de aparecer.
  // «NR10», «NR 10» e «NR-10» são a mesma norma (7/12/2026)
  function juntarSiglas(t) { return t.replace(/\bnr\s*-?\s*(\d+)/g, "nr$1"); }
  // plural da palavra buscada (7/12/2026): «manicures» acha «manicure», «auxiliares» acha «auxiliar», «vendas» acha
  // «venda». Só tira o «s» ou o «es» do fim e compara a palavra inteira, sem folga. O feminino é tratado à parte
  // (formaDaBusca), só quando a palavra escrita não existe em nenhum curso.
  var prefixoLivre = false;
  function mesmaPalavra(p, termo) {
    if (p === termo || (p.indexOf(termo) === 0 && p.length - termo.length <= 3 && termo.length >= 3)) return true;
    // palavra pela metade (19/12/2026, buscas sem resultado no GA: «admi», «auriculo», «contabi»): só quando a busca
    // normal dá zero (camada 3b da M26, `prefixoLivre`), com 4 letras ou mais, o começo de qualquer palavra serve.
    // Sempre ligada, trazia outro assunto («excel» → «excelência», «moda» → «modalidade», «arte» → «arterial»).
    if (prefixoLivre && termo.length >= 4 && p.indexOf(termo) === 0) return true;
    if (termo.length < 5 || !/s$/.test(termo)) return false;
    var s1 = termo.slice(0, -1), s2 = /es$/.test(termo) ? termo.slice(0, -2) : "";
    return p === s1 || (s2.length >= 4 && p === s2);
  }
  // abreviações comuns nas buscas (19/12/2026, buscas sem resultado no GA): valem a sigla escrita no curso ou as palavras
  // por extenso. «info» e «admi» já acham pelo começo da palavra (mesmaPalavra).
  var ABREVIACOES = { adm: "administracao", enf: "enfermagem", mkt: "marketing", rh: "recursos humanos",
                      ti: "tecnologia informacao", seg: "seguranca" };
  function bateBusca(alvo, busca) {
    var palavras = juntarSiglas(alvo.toLowerCase()).split(/[^a-z0-9]+/).filter(Boolean);
    function tem(termo) { return palavras.some(function (p) { return mesmaPalavra(p, termo); }); }
    return juntarSiglas(busca.toLowerCase()).split(/[^a-z0-9]+/).filter(Boolean).every(function (termo) {
      if (ABREVIACOES[termo]) return tem(termo) || ABREVIACOES[termo].split(" ").every(tem);  // só acrescenta, nunca tira
      return tem(termo);
    });
  }
  function semAcentos(t) {
    return String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  }

  // Busca por frase (em teste desde 9/12/2026; ligada para todos a 9/12/2026, pedido do responsável). ?frase=0 desliga
  // na aba (para comparar com a entrada antiga), ?frase=1 volta a ligar.
  // A frase só preenche os filtros que o site já tem (estado, cidade, até 50 km, on-line, horário, idade, temas,
  // certificado e a palavra que sobra); quem mostra os cursos é a lista de sempre. Sem IA: regras simples e visíveis,
  // e a pessoa vê o que foi entendido e tira com o ✕. coords = dados/municipios.json ({UF: {Município: [lat, lon]}}).
  var FRASE_ATIVA = true;
  try {
    if (/[?&]frase=0\b/.test(location.search)) sessionStorage.setItem("frase", "0");
    if (/[?&]frase=1\b/.test(location.search)) sessionStorage.removeItem("frase");
    FRASE_ATIVA = sessionStorage.getItem("frase") !== "0";
  } catch (e) { FRASE_ATIVA = !/[?&]frase=0\b/.test(location.search); }
  var FRASE_VAZIAS = ("quero queria gostaria procuro procurando busco buscando preciso precisava curso cursos oficina oficinas " +
    "workshop minicurso gratis gratuito gratuitos gratuita gratuitas barato bom boa de do da dos das em no na nos nas " +
    "para pra por um uma uns umas o a os as e com que eu me meu minha aprender fazer estudar tenho anos moro sou " +
    "perto proximo proxima cidade regiao qualquer algum alguma tipo sobre area horario periodo turno aula aulas " +
    "presencial presenciais online ai aqui la onde tem ter").split(" ");
  var REGIOES = { norte: ["AC", "AP", "AM", "PA", "RO", "RR", "TO"], nordeste: ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "centro-oeste": ["DF", "GO", "MT", "MS"], sudeste: ["ES", "MG", "RJ", "SP"], sul: ["PR", "RS", "SC"] };
  var NOME_REGIAO = { norte: "Norte", nordeste: "Nordeste", "centro-oeste": "Centro-Oeste", sudeste: "Sudeste", sul: "Sul" };
  // endereço do servidor da busca por frase com IA (Cloudflare Worker, workers/busca-frase); vazio = só as regras
  var BUSCA_IA_URL = "https://estudar-busca-frase.tools-for-lab.workers.dev";
  var FRASE_CAPITAIS = { "BR-AC": "Rio Branco", "BR-AL": "Maceió", "BR-AP": "Macapá", "BR-AM": "Manaus", "BR-BA": "Salvador",
    "BR-CE": "Fortaleza", "BR-DF": "Brasília", "BR-ES": "Vitória", "BR-GO": "Goiânia", "BR-MA": "São Luís", "BR-MT": "Cuiabá",
    "BR-MS": "Campo Grande", "BR-MG": "Belo Horizonte", "BR-PA": "Belém", "BR-PB": "João Pessoa", "BR-PR": "Curitiba",
    "BR-PE": "Recife", "BR-PI": "Teresina", "BR-RJ": "Rio de Janeiro", "BR-RN": "Natal", "BR-RS": "Porto Alegre",
    "BR-RO": "Porto Velho", "BR-RR": "Boa Vista", "BR-SC": "Florianópolis", "BR-SP": "São Paulo", "BR-SE": "Aracaju", "BR-TO": "Palmas" };
  function lerFrase(frase, locais, coords) {
    var t = " " + semAcentos(frase).replace(/[^a-z0-9]+/g, " ") + " ";
    var r = { onde: "", cidade: "", perto: false, facilita: [], quero: [], certificado: false, texto: "", nao: [] };
    var tira = function (re) { var m = t.match(re); if (m) t = t.replace(re, " "); return m; };
    var junta = function (lista, id) { if (lista.indexOf(id) < 0) lista.push(id); };
    if (tira(/ (on ?line|a distancia|ead|pela internet|remoto|remota) /)) r.onde = "online";
    var estados = (locais || []).filter(function (l) { return /^BR-/.test(l.id); }).map(function (l) {
      return { id: l.id, n: semAcentos(String(l.rotulo || "").replace(/^Brasil\s*[–-]\s*/, "")).replace(/[^a-z0-9]+/g, " ").trim() };
    }).sort(function (a, b) { return b.n.length - a.n.length; });
    // cidade: só depois de «em», «perto de», «moro em»… (evita «curso de natal» virar a cidade de Natal)
    if (!r.onde && coords) {
      var PREP = "(?:em|perto de|perto da|perto do|proximo de|proximo a|moro em|sou de|na cidade de|cidade de|regiao de|na regiao de|em torno de)";
      var achadas = [];
      Object.keys(coords).forEach(function (uf) {
        Object.keys(coords[uf]).forEach(function (nomeC) {
          var n = semAcentos(nomeC).replace(/[^a-z0-9]+/g, " ").trim();
          if (n.length < 3 || t.indexOf(" " + n + " ") < 0) return;
          var m = t.match(new RegExp(" (" + PREP + ") " + n + " "));
          var parteDeEstado = estados.some(function (e) { return e.n.indexOf(n + " ") === 0 && t.indexOf(" " + e.n + " ") >= 0; });
          if (m && !parteDeEstado && !/ estado d[eo] $/.test(t.slice(0, m.index + 1))) achadas.push({ uf: "BR-" + uf, n: n, nome: nomeC, prep: m[1] });
        });
      });
      if (achadas.length) {
        var maior = Math.max.apply(null, achadas.map(function (x) { return x.n.length; }));
        achadas = achadas.filter(function (x) { return x.n.length === maior; });
        var prep = achadas[0].prep, nome = achadas[0].n;
        t = t.replace(new RegExp(" " + prep + " " + nome + " "), " ");
        var dica = estados.filter(function (e) { return new RegExp(" " + e.n + " ").test(t) && e.n !== "para"; })[0];
        var capital = achadas.filter(function (x) { return FRASE_CAPITAIS[x.uf] === x.nome; });
        var esc1 = dica ? achadas.filter(function (x) { return x.uf === dica.id; })[0]
          : achadas.length === 1 ? achadas[0] : capital.length === 1 ? capital[0] : null;  // mesmo nome em vários estados: a capital
        if (esc1) { r.onde = esc1.uf; r.cidade = esc1.nome; r.perto = /perto|proximo|regiao|torno/.test(prep); if (dica) t = t.replace(new RegExp(" (?:no |na |do |da |de |em )?" + dica.n + " "), " "); }
        else r.nao.push(achadas[0].nome + " (de que estado?)");
      }
    }
    if (!r.onde && tira(/ (?:no |em |de |do )?(?:sul |norte |triangulo |interior )?(?:de |do )?minas(?! gerais) /)) r.onde = "BR-MG";
    if (!r.onde) estados.some(function (e) {
      // «Pará» sem acento é igual a «para»: só conta com «no»/«do» antes
      var re = e.n === "para" ? / (?:no|do) para / : new RegExp(" (?:no estado d[eo] |no |na |do |da |em |de )?" + e.n + " ");
      if (tira(re)) { r.onde = e.id; return true; }
      return false;
    });
    var idade = tira(/ (\d{1,2}) anos /);
    if (idade && +idade[1] < 18) junta(r.facilita, "jovens");
    if (tira(/ (menor de idade|adolescente|adolescentes) /)) junta(r.facilita, "jovens");
    if (tira(/ (a |de |pela |da )?(noite|noturno|noturna) /)) junta(r.facilita, "noite");
    if (tira(/ (de |pela |da )?(manha|matutino|matutina) /)) junta(r.facilita, "manha");
    if (tira(/ (a |de |pela |da )?(tarde|vespertino|vespertina) /)) junta(r.facilita, "tarde");
    if (tira(/ sem (internet|computador) /)) junta(r.facilita, "sem_internet");
    if (tira(/ (ajuda de custo|vale transporte|auxilio transporte|bolsa auxilio|auxilio) /)) junta(r.facilita, "ajuda");
    if (tira(/ (pcd|pessoa com deficiencia|pessoas com deficiencia|deficiente|deficiencia|cadeirante|surdo|surdos|cego|cegos) /)) junta(r.facilita, "acessivel");
    if (tira(/ (sem escolaridade|sem estudo|nao sei ler) /)) junta(r.facilita, "sem_escolaridade");
    if (tira(/ (com )?(certificado|certificacao|diploma) /)) r.certificado = true;
    if (tira(/ (terminar|concluir|acabar) (o |a |os |meus |meu |minha )?(ensino medio|ensino fundamental|escola|estudos) | (supletivo|eja|educacao de jovens e adultos) /)) junta(r.quero, "escola");
    if (tira(/ (abrir|montar|ter) (o |um |meu |o meu )?(proprio )?negocio | empreender | empreendedorismo /)) junta(r.quero, "negocio");
    // região («nordeste», «sul»…): vira o filtro de região (os estados da região), e sai da palavra (9/12/2026)
    var regiao = t.match(/ (?:na |no |da |do )?(regiao )?(norte|nordeste|centro oeste|sudeste|sul)( do brasil| do pais)? /);
    if (regiao && (regiao[1] || / (nordeste|sudeste|centro oeste) /.test(regiao[0]) || / (na|no|regiao) (norte|sul) /.test(regiao[0]))) {
      var idReg = regiao[2] === "centro oeste" ? "centro-oeste" : regiao[2];
      if (!r.onde) r.onde = "regiao-" + idReg; else r.nao.push(regiao[2]);
      t = t.replace(regiao[0], " ");
    }
    var naoFiltra = t.match(/ (sabado|sabados|domingo|domingos|fim de semana|final de semana|rapido|rapidos|curto|curtos) /g);
    (naoFiltra || []).forEach(function (x) { r.nao.push(x.trim()); t = t.replace(x, " "); });
    r.texto = t.split(" ").filter(function (w) { return w.length >= 2 && FRASE_VAZIAS.indexOf(w) < 0; }).join(" ").slice(0, 60);
    return r;
  }
  function urlDaFrase(r) {
    var q = ["entendemos=1"];
    if (r.onde) q.push("onde=" + encodeURIComponent(r.onde));
    if (r.cidade) q.push("cidade=" + encodeURIComponent(r.cidade));
    if (r.perto && r.cidade) q.push("perto=50");
    if (r.quero.length) q.push("quero=" + r.quero.join(","));
    if (r.facilita.length) q.push("facilita=" + r.facilita.join(","));
    if (r.certificado) q.push("certificado=gratuito");
    if (r.duracao) q.push("duracao=" + encodeURIComponent(r.duracao));
    if (r.texto) q.push("texto=" + encodeURIComponent(r.texto));
    if (r.nao.length) q.push("nao=" + encodeURIComponent(r.nao.join(", ").slice(0, 80)));
    return "cursos.html?" + q.join("&");
  }
  function irParaFrase(frase, locais) {
    var limpa = String(frase || "").trim().slice(0, 120);
    if (!limpa) return;
    try { sessionStorage.setItem("ultimaFrase", limpa); } catch (e) {}
    // com o servidor da IA ligado, frases de 3 palavras ou mais vão para a IA (até 5 s); se falhar, valem as regras
    var pedirIA = function () {
      if (!BUSCA_IA_URL || limpa.split(/\s+/).length < 3 || !window.fetch) return Promise.resolve(null);
      var controle = window.AbortController ? new AbortController() : null;
      var prazo = setTimeout(function () { if (controle) controle.abort(); }, 5000);
      return fetch(BUSCA_IA_URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ frase: limpa }),
                                   signal: controle ? controle.signal : undefined })
        .then(function (resp) { clearTimeout(prazo); return resp.ok ? resp.json() : null; })
        .catch(function () { clearTimeout(prazo); return null; });
    };
    pedirIA().then(function (ia) {
      if (ia && typeof ia.onde === "string") {
        var rIA = { onde: ia.onde, cidade: ia.cidade || "", perto: !!ia.perto, facilita: ia.facilita || [], quero: ia.quero || [],
                    certificado: !!ia.certificado, duracao: ia.duracao || "", texto: ia.texto || "", nao: ia.nao || [] };
        medirEIr("frase", { por: "ia", entendeu: [rIA.onde, rIA.cidade ? "cidade" : "", rIA.facilita.join("+"), rIA.quero.join("+")].filter(Boolean).join(" ").slice(0, 90),
                         sobra: termoSeguro(rIA.texto), nao_entendi: naoEntendiSeguro(rIA.nao) }, urlDaFrase(rIA));
        return;
      }
      porRegras();
    });
    function porRegras() {
    carregar("dados/municipios.json").catch(function () { return null; }).then(function (coords) {
      var r = lerFrase(limpa, locais, coords);
      medirEIr("frase", { entendeu: [r.onde ? "estado" : "", r.cidade ? "cidade" : "", r.perto ? "perto" : "", r.quero.join("+"),
        r.facilita.join("+"), r.certificado ? "certificado" : ""].filter(Boolean).join(" ").slice(0, 90), sobra: termoSeguro(r.texto),
        nao_entendi: naoEntendiSeguro(r.nao) }, urlDaFrase(r));
    });
    }
  }

  // «Você quis dizer…?» (pedido do responsável, 7/12/2026): quando a busca não acha nada, sugerir a palavra dos cursos
  // mais parecida com a digitada («estelica» → «estética», «andaima» → «andaime»). Só sugere, nunca troca sozinha.
  // Distância de edição: até 1 letra nas palavras de 4 a 8 letras, até 2 nas de 9 ou mais; menos de 4 letras, nada
  // («andaima» com 2 dava «anima»). A sugestão só aparece se der algum curso com os filtros escolhidos.
  function distancia(a, b, limite) {
    if (Math.abs(a.length - b.length) > limite) return limite + 1;
    var ant = [], i, j;
    for (j = 0; j <= b.length; j++) ant.push(j);
    for (i = 1; i <= a.length; i++) {
      var cur = [i], menor = i;
      for (j = 1; j <= b.length; j++) {
        cur.push(Math.min(ant[j] + 1, cur[j - 1] + 1, ant[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)));
        if (cur[j] < menor) menor = cur[j];
      }
      if (menor > limite) return limite + 1;
      ant = cur;
    }
    return ant[b.length];
  }
  // grafia pelo som (7/12/2026, «makiador» não achava «maquiador»): troca as letras que soam igual em português
  // (qu/k, ç/ss/s/z, ch/x, g/j antes de e e i, h mudo, y/i, w/v) antes de medir a distância
  function pelaPronuncia(w) {
    return w.replace(/ph/g, "f").replace(/qu/g, "k").replace(/q/g, "k").replace(/[cs]h/g, "x")
      .replace(/lh/g, "li").replace(/nh/g, "ni").replace(/c(?=[ei])/g, "s").replace(/c/g, "k")
      .replace(/g(?=[ei])/g, "j").replace(/z/g, "s").replace(/y/g, "i").replace(/w/g, "v").replace(/h/g, "")
      .replace(/(.)\1+/g, "$1");
  }
  var vocabularioDe = null, vocabulario = null;
  function montarVocabulario(cursos) {
    if (vocabularioDe === cursos) return vocabulario;
    var conta = {}, forma = {};
    cursos.forEach(function (c) {
      var vistas = {};
      [c.titulo, c.descricao, c.entidade, c.cidade, c.regiao].join(" ").toLowerCase().split(/[^a-zà-ÿ0-9]+/).forEach(function (w) {
        if (w.length < 4) return;
        var k = semAcentos(w);
        if (vistas[k]) return;
        vistas[k] = 1;
        conta[k] = (conta[k] || 0) + 1;
        forma[k] = forma[k] || {};
        forma[k][w] = (forma[k][w] || 0) + 1;
      });
    });
    vocabulario = Object.keys(conta).map(function (k) {
      var f = forma[k], melhor = Object.keys(f).sort(function (x, y) { return f[y] - f[x]; })[0];
      return { k: k, p: pelaPronuncia(k), forma: melhor, n: conta[k] };
    });
    vocabularioDe = cursos;
    return vocabulario;
  }
  // devolve o texto corrigido (com acentos, como aparece nos cursos) ou "" se não houver sugestão clara
  function sugerirBusca(texto, cursos) {
    var termos = semAcentos(texto).split(/[^a-z0-9]+/).filter(Boolean);
    if (!termos.length) return "";
    var voc = montarVocabulario(cursos), mudou = false;
    var novos = termos.map(function (t) {
      var existe = voc.some(function (v) { return mesmaPalavra(v.k, t); });
      if (existe || t.length < 4) return t;
      var limite = t.length >= 9 ? 2 : 1, melhor = null, dMelhor = limite + 1, tp = pelaPronuncia(t);
      // distância pela pronúncia; em empate, a mais parecida na escrita e depois a que aparece em mais cursos
      // quem digita errado quase nunca erra a primeira letra: a sugestão começa pelo mesmo som («bordadeira» não vira «verdadeira»)
      voc.forEach(function (v) {
        if (v.p.charAt(0) !== tp.charAt(0)) return;
        var d = distancia(tp, v.p, limite);
        if (d > limite) return;
        var e = distancia(t, v.k, 9);
        if (!melhor || d < dMelhor || (d === dMelhor && (e < melhor.e || (e === melhor.e && v.n > melhor.n)))) {
          dMelhor = d; melhor = { forma: v.forma, n: v.n, e: e };
        }
      });
      if (!melhor || dMelhor > limite) return t;
      mudou = true;
      return melhor.forma;
    });
    return mudou ? novos.join(" ") : "";
  }
  // feminino (7/12/2026): «maquiadora», «cozinheira», «cuidadora» aparecem nos cursos no masculino («Maquiador»,
  // «Cozinheiro», «Cuidador»). Só quando a busca não dá nenhum curso, as palavras terminadas em «a» ou «as» passam a
  // valer pela raiz sem o «a» final («maquiador», «cozinheir»), que acha a forma masculina. Com resultados, nada muda
  // («básica», «técnica», «pública» não passam a trazer «básico», «técnico» ou «público-alvo»).
  function formaMasculina(texto, cursos) {
    var voc = montarVocabulario(cursos), mudou = false;
    var termos = semAcentos(texto || "").split(/[^a-z0-9]+/).filter(Boolean).map(function (t) {
      if (t.length < 5 || !/as?$/.test(t)) return t;
      var raiz = t.replace(/as?$/, "");
      if (raiz.length < 4 || !voc.some(function (v) { return mesmaPalavra(v.k, raiz); })) return t;
      mudou = true;
      return raiz;
    });
    return mudou ? termos.join(" ") : texto;
  }


  // horas do curso a partir do texto da duração («10 horas», «20h/aula», «Em média 6 horas»); null se não houver
  // formatos curtos (regra I11, decisão do responsável de 29/11/2026): oficina, workshop ou minicurso, pelo título.
  // «Oficina Volante» (lugar, não formato) não conta: a palavra tem de abrir o título ou vir seguida de «de», «:» ou travessão.
  function formatoCurto(c) {
    var m = /^(oficinas?|workshops?|minicursos?)\b/i.exec(c.titulo || "") ||
      /\b(oficinas?|workshops?|minicursos?)\s+(?:de\b|:|–|-)/i.exec(c.titulo || "");
    if (!m) return "";
    var w = m[1].toLowerCase().replace(/s$/, "");
    return w.charAt(0).toUpperCase() + w.slice(1);
  }
  function horasDe(c) {
    var m = /(\d+(?:[.,]\d+)?)\s*(h\b|h\/|horas?)/i.exec(c.duracao || "");
    return m ? parseFloat(m[1].replace(",", ".")) : null;
  }
  // faixas de duração (em horas). «longo» (mais de 20 h) fica só para links antigos; as faixas longas foram
  // divididas a pedido do responsável (27/11/2026), porque há cursos de 160, 240 horas e técnicos de 800 horas ou mais.
  var FAIXAS_DURACAO = [["curto", "Até 4 horas", 0, 4], ["medio", "De 5 a 20 horas", 4, 20], ["h40", "De 21 a 40 horas", 20, 40],
    ["h80", "De 41 a 80 horas", 40, 80], ["h160", "De 81 a 160 horas", 80, 160], ["h400", "De 161 a 400 horas", 160, 400],
    ["h400mais", "Mais de 400 horas", 400, Infinity], ["longo", "Mais de 20 horas", 20, Infinity],
    ["sem", "Não informada", null, null]];  // cursos sem duração na fonte (pedido do responsável, 28/11/2026)
  function naDuracao(c, faixa) {
    var h = horasDe(c);
    if (faixa === "sem") return h === null;
    if (h === null) return false;
    var f = FAIXAS_DURACAO.filter(function (x) { return x[0] === faixa; })[0];
    return f ? h > f[2] && h <= f[3] : true;
  }
  function marcasDe(c) {
    return (c.certificado === "gratuito" ? ["cert-gratuito"] : [])
      .concat(c.gratuidade_comprovada === false ? ["grat-confirmar"] : [])
      .concat((c.etiquetas || []).map(function (e) { return "pub:" + e.texto; }))
      .concat((c.acessibilidade || []).map(function (e) { return "acc:" + e.texto; }));
  }
  function cidadesBrutas(c) {
    if ((c.turmas || []).length) return turmasAtuais(c).map(function (t) { return t.cidade; }).filter(Boolean);
    var l = [c.cidade].concat((c.onde_inscrever || []).map(function (u) { return u.municipio; }));
    return l.filter(Boolean);
  }
  function cidadesDe(c) { return separarCidades(cidadesBrutas(c)); }
  var estadosDaCidade = {};  // cidade → estados (local) dos cursos que a nomeiam, para os cursos de «todo o estado»
  function bateCidade(c, cid) {
    if (cidadesDe(c).indexOf(cid) >= 0) return true;
    return valeNoEstado(cidadesBrutas(c)) && !!(estadosDaCidade[cid] || {})[c.local];
  }

  // Uma busca (o que a pessoa escolheu nos filtros) como objeto, a partir do endereço ?quero=…&onde=…
  function buscaDe(p) {
    var lista = function (k) { return (p.get(k) || "").split(",").filter(Boolean); };
    var marca = p.get("marca") || "";
    return { quero: lista("quero"), onde: p.get("onde") || "", facilita: lista("facilita"),
             marca: marca === "cert-gratuito" ? "" : marca, cidade: p.get("cidade") || "",
             certificado: p.get("certificado") === "gratuito" || marca === "cert-gratuito",
             duracao: p.get("duracao") || "", texto: p.get("texto") || "", soTitulo: p.get("em") === "titulo" };
  }
  // O curso entra nesta busca? (a mesma regra da lista de cursos e das buscas salvas)
  function passaBusca(c, f) {
    if (f.quero.length && !(c.necessidades || []).some(function (n) { return f.quero.indexOf(n) >= 0; })) return false;
    if (f.onde === "online" && !onlineNacional(c)) return false;
    // estado escolhido: só os cursos presenciais desse estado; os on-line têm a opção própria «On-line»
    // região (só pela busca por frase, 9/12/2026): os cursos presenciais dos estados da região
    if (/^regiao-/.test(f.onde)) { if (onlineNacional(c) || (REGIOES[f.onde.slice(7)] || []).indexOf(String(c.local || "").slice(3)) < 0) return false; }
    else if (f.onde && f.onde !== "online" && (onlineNacional(c) || c.local !== f.onde)) return false;
    var escopo = f.facilita.length && (c.turmas || []).length && (f.cidadesTurmas || f.cidade)
      ? turmasNasCidades(c, f.cidadesTurmas || [f.cidade]) : null;
    if (!f.facilita.every(function (id) { return passaBarreira(c, id, escopo); })) return false;
    if (f.marca && marcasDe(c).indexOf(f.marca) < 0) return false;
    // calendário: o curso tem de ter inscrições abertas em algum dia do período (sem período: hoje)
    if ((c.turmas || []).length) { if (!turmasAtuais(c).length) return false; }
    else if (!janelaCurso(c)) return false;
    if (f.certificado && c.certificado !== "gratuito") return false;
    if (f.duracao && !naDuracao(c, f.duracao)) return false;
    if (f.cidade && !bateCidade(c, f.cidade)) return false;
    var t = semAcentos(f.texto.trim());
    // «em=titulo» (links da página de informações, 30/11/2026): as palavras só contam no título do curso
    // a sigla do estado entra no texto do curso (19/12/2026: «fotografo rj» não achava nada): «rj» acha os cursos do RJ
    if (t && !bateBusca(semAcentos(f.soTitulo ? c.titulo : [c.titulo, c.descricao, c.entidade, c.cidade, c.regiao,
        /^BR-[A-Z]{2}$/.test(c.local || "") ? c.local.slice(3) : ""].join(" ")), t)) return false;
    return true;
  }

  // ------------------------------------------------------------ Buscas salvas (só neste aparelho)
  // Pedido do responsável (25/11/2026): «salvar a busca» em vez de avisos por e-mail. Nada sai do aparelho: a lista
  // fica no armazenamento do navegador (localStorage). Cada busca guarda o endereço, um nome e o dia da última
  // visita; «novos» são os cursos da busca que entraram no site depois desse dia.
  var CHAVE_BUSCAS = "buscas-salvas", MAX_BUSCAS = 10;
  function lerBuscas() {
    try { var v = JSON.parse(localStorage.getItem(CHAVE_BUSCAS) || "[]"); return Array.isArray(v) ? v : []; }
    catch (e) { return []; }
  }
  function gravarBuscas(l) { try { localStorage.setItem(CHAVE_BUSCAS, JSON.stringify(l.slice(0, MAX_BUSCAS))); return true; } catch (e) { return false; } }
  function chaveBusca(q) {  // a mesma busca, qualquer que seja a página ou a ordem dos parâmetros
    var p = new URLSearchParams(q); p.delete("pagina");
    var k = []; p.forEach(function (v, n) { if (v) k.push(n + "=" + v); });
    return k.sort().join("&");
  }
  function novosNaBusca(cursos, b) {
    var f = buscaDe(new URLSearchParams(b.q));
    return cursos.filter(function (c) { return (c.primeiro_visto || "").slice(0, 10) > (b.visto || "") && passaBusca(c, f); }).length;
  }
  function buscasSalvasHtml(cursos, atual) {
    var l = lerBuscas();
    if (!l.length) return "";
    return '<h2 id="titulo-buscas-salvas">Suas buscas salvas</h2><ul class="buscas-salvas">' + l.map(function (b, i) {
      var n = cursos ? novosNaBusca(cursos, b) : 0, aqui = atual && chaveBusca(b.q) === atual;
      return '<li><a href="cursos.html?' + esc(b.q) + '"' + (aqui ? ' aria-current="true"' : "") + ">" + esc(b.nome) + "</a>" +
        (n ? ' <span class="novos">' + (n === 1 ? "1 curso novo" : mil(n) + " cursos novos") + "</span>" : "") +
        ' <button type="button" class="ler-mais" data-remover-busca="' + i + '">remover</button></li>';
    }).join("") + '</ul><p class="discreto">Ficam só neste aparelho. Ninguém recebe seus dados.</p>';
  }

  function botoesOpcoes(ul, necessidades, escolhidas, aoMudar) {
    ul.innerHTML = necessidades.map(function (n) {
      var on = escolhidas.indexOf(n.id) >= 0;
      return '<li><button type="button" class="opcao" data-id="' + esc(n.id) + '" aria-pressed="' + on + '">' +
        '<span class="ic ic-' + esc(n.id) + '" aria-hidden="true"></span>' + esc(n.rotulo) + "</button></li>";
    }).join("");
    ul.addEventListener("click", function (ev) {
      var b = ev.target.closest("button.opcao");
      if (!b) return;
      var id = b.getAttribute("data-id");
      var i = escolhidas.indexOf(id);
      if (i >= 0) escolhidas.splice(i, 1); else escolhidas.push(id);
      b.setAttribute("aria-pressed", i < 0);
      aoMudar();
    });
  }

  function noticiaHtml(n, comData) {
    var meta = esc(n.fonte);
    if (n.idioma_original && n.idioma_original !== "pt") meta += ", em inglês";
    if (comData && n.data) meta = dataBonita(n.data) + ", " + meta;
    return '<li class="noticia"><h3><a href="' + esc(n.link) + '" rel="noopener">' + esc(n.titulo) + "</a></h3>" +
      "<p>" + esc(n.resumo) + '</p><p class="meta">' + meta + "</p></li>";
  }

  // ------------------------------------------------------------ Página inicial
  function inicio(site) {
    var escolhidas = [];
    var onde = el("inicio-onde");
    var ver = el("inicio-ver");
    function atualizar() {
      var q = [];
      if (escolhidas.length) q.push("quero=" + escolhidas.join(","));
      if (onde.value) q.push("onde=" + onde.value);
      ver.href = "cursos.html" + (q.length ? "?" + q.join("&") : "");
    }
    botoesOpcoes(el("inicio-opcoes"), site.necessidades, escolhidas, atualizar);
    // o site é para o país todo: a página inicial abre com «Todo o Brasil», como a lista de cursos (25/11/2026)
    preencherOnde(onde, site.locais, "");
    onde.addEventListener("change", atualizar);
    atualizar();

    // "Inscrições terminando": cursos do lugar escolhido cujo prazo mais próximo (turma ou curso) acaba nos
    // próximos 10 dias. Sem nenhum, diz isso (em vez de deixar o bloco vazio) e leva à lista completa.
    var caixa = el("inicio-ultimos"), todos = null;
    function desenharUltimos() {
      if (!todos) return;
      var o = onde.value;
      var ultimos = todos.filter(function (c) {
        if (o === "online" && !onlineNacional(c)) return false;
        // estado escolhido: só os cursos presenciais desse estado; os on-line têm a opção própria «On-line»
        if (o && o !== "online" && (onlineNacional(c) || c.local !== o)) return false;
        var n = diasAte(prazoProximo(c));
        return n !== null && n >= 0 && n <= 10;
      }).sort(function (a, b) { return prazoProximo(a).localeCompare(prazoProximo(b)); }).slice(0, 5);
      if (!ultimos.length) {
        caixa.innerHTML = '<li class="vazio">' + (o === "online"
          ? "Nenhum curso on-line com inscrições terminando nos próximos 10 dias. Os cursos on-line costumam ficar abertos por mais tempo."
          : "Nenhum curso com inscrições terminando nos próximos 10 dias neste lugar.") +
          ' <a href="' + ver.getAttribute("href") + '">Ver todos os cursos</a></li>';
        return;
      }
      caixa.innerHTML = ultimos.map(function (c) {
        var sitio = c.modalidade === "online" ? "On-line" : [c.cidade, c.regiao].filter(Boolean)[0] || "";
        return '<li class="noticia"><h3><a href="cursos.html' + (o ? "?onde=" + o : "") + "#" + idCartao(c, 0) + '">' + esc(c.titulo) + "</a></h3>" +
          '<p class="meta">' + (sitio ? esc(sitio) + ". " : "") + "Inscrições até " + esc(dataBonita(prazoProximo(c))) + "</p></li>";
      }).join("");
    }
    onde.addEventListener("change", desenharUltimos);
    carregar("dados/cursos-web.json").then(function (d) {
      todos = semFuturos(d.cursos);
      esconderSemCursos(el("inicio-opcoes"), "data-id", escolhidas, necessidadeTemCurso(todos));
      // buscas salvas neste aparelho, com os cursos novos de cada uma desde a última visita (25/11/2026)
      var caixaBuscas = el("inicio-buscas");
      var desenharBuscas = function () { var h = buscasSalvasHtml(todos, ""); caixaBuscas.innerHTML = h; caixaBuscas.hidden = !h; };
      if (caixaBuscas) {
        desenharBuscas();
        caixaBuscas.addEventListener("click", function (ev) {
          var r = ev.target.getAttribute("data-remover-busca");
          if (r !== null) { var l = lerBuscas(); l.splice(+r, 1); gravarBuscas(l); desenharBuscas(); }
        });
      }
      atualizar();
      desenharUltimos();
    }).catch(function () { caixa.parentNode.style.display = "none"; });
  }

  // «Avisar um erro neste curso»: abre o formulário de sugestões com o tipo e o nome do curso já preenchidos
  var FORM = {};
  function avisarErroHtml(c, naLinha) {
    if (!FORM.url) return "";
    var q = "?usp=pp_url&" + FORM.campo_tipo + "=" + encodeURIComponent(FORM.tipo_erro || "") + "&" + FORM.campo_curso + "=" +
      encodeURIComponent(c.titulo + (c.entidade ? " – " + c.entidade : "") + " (" + (c.url || "") + ")");
    var a = '<a href="' + esc(FORM.url + q) + '" target="_blank" rel="noopener">Avisar um erro' + (naLinha ? "" : " neste curso") + "</a>";
    return naLinha ? ' <span class="avisar">' + a + "</span>" : '<p class="avisar">' + a + "</p>";
  }

  // ------------------------------------------------------------ Números (23/11/2026)
  // Resumo dos cursos abertos hoje, com a mesma regra da página de cursos (turmas atuais; sem os só futuros).
  function numeros(site) {
    // mapa do Brasil em quadrados: [UF, linha, coluna, nome]
    var GRADE = [["RR", 0, 2, "Roraima"], ["AP", 0, 4, "Amapá"],
      ["AC", 1, 0, "Acre"], ["AM", 1, 1, "Amazonas"], ["PA", 1, 3, "Pará"], ["MA", 1, 4, "Maranhão"], ["CE", 1, 5, "Ceará"], ["RN", 1, 6, "Rio Grande do Norte"],
      ["RO", 2, 1, "Rondônia"], ["MT", 2, 2, "Mato Grosso"], ["TO", 2, 3, "Tocantins"], ["PI", 2, 4, "Piauí"], ["PE", 2, 5, "Pernambuco"], ["PB", 2, 6, "Paraíba"],
      ["MS", 3, 2, "Mato Grosso do Sul"], ["GO", 3, 3, "Goiás"], ["BA", 3, 4, "Bahia"], ["AL", 3, 5, "Alagoas"],
      ["DF", 4, 3, "Distrito Federal"], ["MG", 4, 4, "Minas Gerais"], ["SE", 4, 5, "Sergipe"],
      ["PR", 5, 2, "Paraná"], ["SP", 5, 3, "São Paulo"], ["RJ", 5, 4, "Rio de Janeiro"], ["ES", 5, 5, "Espírito Santo"],
      ["SC", 6, 2, "Santa Catarina"], ["RS", 7, 2, "Rio Grande do Sul"]];
    function horas(c) { var m = /(\d+(?:[.,]\d+)?)\s*(h\b|h\/|horas?)/i.exec(c.duracao || ""); return m ? parseFloat(m[1].replace(",", ".")) : null; }
    carregar("dados/cursos-web.json").then(function (d) {
      var todos = semFuturos(d.cursos).filter(function (c) {
        return (c.turmas || []).length ? turmasAtuais(c).length > 0 : janelaCurso(c) && !porAbrir(c);  // só abertos (26/12/2026)
      });
      // Oportunidades: curso por cidade (ofertasAbertas, 12/12/2026). É a mesma conta da
      // entrada da busca (resumo-busca.json, construir_site.py/gravar_resumo_busca). On-line é todo curso on-line, também
      // o que só aceita moradores de um estado (9/12/2026, pedido do responsável: números iguais, nas unidades maiores;
      // antes o on-line de um estado contava como presencial).
      var soma = function (lista) { return lista.reduce(function (n, c) { return n + ofertasAbertas(c); }, 0); };
      var resultados = todos.length;
      var total = soma(todos);
      var online = soma(todos.filter(function (c) { return c.modalidade === "online"; }));
      var cert = soma(todos.filter(function (c) { return c.certificado === "gratuito"; }));
      var onlineBrasil = todos.filter(function (c) { return onlineNacional(c); }).length;  // o que a opção «On-line» da busca mostra
      // uma casa decimal, para uma faixa com cursos nunca aparecer como 0% (pedido do responsável, 27/11/2026)
      var pct = function (n) {
        if (!total || !n) return "0%";
        var v = n * 100 / total;
        return v < 0.05 ? "<0,1%" : v.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%";
      };
      var quando = d.atualizado ? dataBonita(d.atualizado.slice(0, 10)) + ", às " + d.atualizado.slice(11, 16) : "";
      el("numeros-data").textContent = "Fonte: base interna do site. Lista atualizada em " + quando + " (horário de Brasília).";
      // números que não vêm do Google Analytics: fonte «base interna» e data da última atualização (pedido do responsável, 13/12/2026)
      Array.prototype.forEach.call(document.querySelectorAll(".fonte-interna"), function (x) {
        x.textContent = "Fonte: base interna do site, atualizada em " + quando + " (horário de Brasília).";
      });
      el("numeros-cartoes").innerHTML = [[total, "oportunidades com inscrições abertas, em " + resultados.toLocaleString("pt-BR") + " cursos e oficinas"], [total - online, "presenciais (" + pct(total - online) + ")"],
        [online, "on-line (" + pct(online) + ")", onlineBrasil && onlineBrasil < online ? onlineBrasil.toLocaleString("pt-BR") + " para todo o Brasil" : ""],
        [cert, "oportunidades com certificado gratuito (" + pct(cert) + ")"]].map(function (x) {
        return '<div class="numero-cartao"><b>' + x[0].toLocaleString("pt-BR") + "</b><span>" + esc(x[1]) + "</span>" +
          (x[2] ? '<span class="numero-detalhe">' + esc(x[2]) + "</span>" : "") + "</div>";
      }).join("");
      var limites = FAIXAS_DURACAO.filter(function (x) { return x[0] !== "longo" && x[0] !== "sem"; });
      var faixas = limites.map(function (x) { return [x[1], 0]; }).concat([["Não informada", 0]]);
      todos.forEach(function (c) {
        var h = horas(c), i = limites.length;
        if (h !== null) limites.forEach(function (x, k) { if (h > x[2] && h <= x[3]) i = k; });
        faixas[i][1] += ofertasAbertas(c);
      });
      el("numeros-duracao").innerHTML = faixas.map(function (f) {
        // o fundo da barra é o total (100%); a parte azul é a parcela desta faixa (pedido do responsável, 25/11/2026)
        return '<div class="barra"><span>' + esc(f[0]) + '</span><span class="barra-fundo"><span class="barra-cheia" style="width:' + (total ? f[1] * 100 / total : 0).toFixed(1) + '%"></span></span>' +
          '<span class="barra-valor">' + pct(f[1]) + " (" + f[1] + ")</span></div>";
      }).join("");
      var porUf = {}, ativos = {};
      (site.locais || []).forEach(function (l) { if (/^BR-/.test(l.id)) ativos[l.id.slice(3)] = 1; });
      // cada turma aberta conta como uma opção: curso com turmas conta as turmas atuais; cartão geral (ex.: Senac SP)
      // conta as turmas que reúne; os outros contam 1 (pedido do responsável, 28/11/2026)
      var opcoes = ofertasAbertas;
      todos.forEach(function (c) { if (c.modalidade !== "online" && /^BR-/.test(c.local || "")) porUf[c.local.slice(3)] = (porUf[c.local.slice(3)] || 0) + opcoes(c); });
      var max = Math.max.apply(null, [1].concat(Object.keys(porUf).map(function (k) { return porUf[k]; })));
      var svg = el("mapa-brasil"), g = el("mapa-bolinhas");
      var nomeUf = {}; GRADE.forEach(function (x) { nomeUf[x[0]] = x[3]; });
      function textoDica(uf) {
        var n = porUf[uf] || 0;
        return (nomeUf[uf] || uf) + ": " + (!ativos[uf] ? "ainda não faz parte do site"
          : n === 1 ? "1 oportunidade presencial" : n.toLocaleString("pt-BR") + " oportunidades presenciais");
      }
      if (svg && g) {
        var marcas = "";
        svg.querySelectorAll(".uf-forma").forEach(function (f) {
          var uf = f.getAttribute("data-uf");
          if (!ativos[uf]) return;
          f.classList.add("ativo");
          var b = f.getBBox(), n = porUf[uf] || 0;
          var r = n >= 1000 ? 20 : n >= 100 ? 17 : n >= 10 ? 14 : 12;
          // posição da bolinha: centro da caixa do estado (ajustes para estados de forma irregular)
          var ajuste = { PE: [-25, 0], PI: [0, 8], MA: [0, 10], BA: [-6, 0], PB: [-4, -2], AL: [3, -3], SE: [2, 3], RN: [4, 0] }[uf] || [0, 0];
          var x = b.x + b.width / 2 + ajuste[0], y = b.y + b.height / 2 + ajuste[1];
          marcas += '<g class="bolinha' + (n ? "" : " zero") + '" data-uf="' + uf + '"><title>' + esc(textoDica(uf)) + '</title><circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + r + '"></circle>' +
            '<text x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" font-size="' + (r > 12 ? 12 : 11) + '">' + n + "</text></g>";
        });
        g.innerHTML = marcas;
        // ao passar o mouse (ou tocar) num estado ou na bolinha, aparece o nome do estado e o número de cursos
        var caixaMapa = svg.parentNode, dica = document.createElement("div");
        dica.className = "mapa-dica"; dica.hidden = true; dica.setAttribute("role", "status");
        caixaMapa.appendChild(dica);
        svg.querySelectorAll(".uf-forma title").forEach(function (t) { t.parentNode.removeChild(t); });  // sem a dica nativa repetida
        var mostrarDica = function (ev) {
          var alvo = ev.target.closest("[data-uf]");
          svg.querySelectorAll(".uf-forma.realce").forEach(function (f) { f.classList.remove("realce"); });
          if (!alvo) { dica.hidden = true; return; }
          var uf = alvo.getAttribute("data-uf"), forma = svg.querySelector('.uf-forma[data-uf="' + uf + '"]');
          if (forma) forma.classList.add("realce");
          dica.textContent = textoDica(uf); dica.hidden = false;
          var r = caixaMapa.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
          dica.style.left = Math.max(0, Math.min(x + 12, r.width - dica.offsetWidth)) + "px";
          dica.style.top = Math.max(0, y - dica.offsetHeight - 10) + "px";
        };
        svg.addEventListener("mousemove", mostrarDica);
        svg.addEventListener("click", mostrarDica);
        svg.addEventListener("mouseleave", function () {
          dica.hidden = true;
          svg.querySelectorAll(".uf-forma.realce").forEach(function (f) { f.classList.remove("realce"); });
        });
      }
      // «Onde há mais e menos»: cada curso conta uma vez (12/12/2026, pedido do responsável: o Firjan SENAI traz as turmas
      // uma a uma e a maioria das fontes não, por isso contar turmas comparava coisas diferentes entre estados)
      ondeNumeros(porUf, ativos, nomeUf);  // a mesma conta do mapa: curso por cidade (12/12/2026)
    }).catch(function () { el("numeros-cartoes").innerHTML = '<p class="vazio">Não foi possível carregar os números agora.</p>'; });
    // «O que as pessoas mais procuram» fora da página desde 14/12/2026 (pedido do responsável: só dados do Google
    // Analytics, e o quadro fica de fora até haver números consistentes). O contador (acessos.yml) continua a gravar.
    // acessosNumeros();
  }
  // «O que as pessoas mais procuram» (11/12/2026): totais do contador anônimo, gravados de hora em hora em
  // dados/acessos.json pela rotina acessos.yml. Enquanto o contador não tem números, mostra a carga única do Google
  // Analytics (dados/acessos_ga.json, 4 a 10/12/2026), com a fonte dita por extenso (pedido do responsável), até 18/12.
  // «Onde há mais e menos cursos gratuitos» (12/12/2026, pedido do responsável): cursos presenciais abertos por 100 mil
  // moradores em cada estado (cada curso conta uma vez, mesmo com várias turmas) e cursos presenciais abertos nas capitais (contados por
  // cobertura.py, com a regra das páginas por cidade). População do Censo 2022 (IBGE) em dados/onde.json.
  function ondeNumeros(porUf, ativos, nomeUf) {
    var caixa = el("onde");
    if (!caixa) return;
    carregar("dados/onde.json").then(function (d) {
      var num = function (v) { return v.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); };
      var barras = function (linhas, unidade) {
        var max = Math.max.apply(null, [0.1].concat(linhas.map(function (x) { return x.taxa; })));
        return linhas.map(function (x) {
          return '<div class="barra"><span>' + esc(x.nome) + '</span><span class="barra-fundo"><span class="barra-cheia" style="width:' +
            (x.taxa * 100 / max).toFixed(1) + '%"></span></span><span class="barra-valor" title="' + x.n.toLocaleString("pt-BR") + " " +
            (x.n === 1 ? unidade[0] : unidade[1]) + '">' + num(x.taxa) + " (" + x.n.toLocaleString("pt-BR") + ")</span></div>";
        }).join("");
      };
      var estados = Object.keys(d.estados || {}).filter(function (uf) { return ativos[uf] && d.estados[uf] > 0; }).map(function (uf) {
        var n = porUf[uf] || 0;
        return { nome: nomeUf[uf] || uf, n: n, taxa: n * 100000 / d.estados[uf] };
      }).sort(function (a, b) { return b.taxa - a.taxa; });
      // as capitais saíram da página a 13/12/2026 (pedido do responsável: «deixar o dos Estados»)
      if (!estados.length) return;
      el("onde-estados").innerHTML = barras(estados, ["oportunidade", "oportunidades"]);
      caixa.hidden = false;
    }).catch(function () {});
  }
  function acessosNumeros() {
    var caixa = el("acessos"); if (!caixa) return;
    var vezes = function (n, um, varios) { return n.toLocaleString("pt-BR") + " " + (n === 1 ? um : varios); };
    var lista = function (id, itens, um, varios, vazio) {
      el(id).innerHTML = itens.length ? itens.map(function (c) {
        var nome = c.pagina ? '<a href="' + esc(c.pagina) + '">' + esc(c.titulo) + "</a>" : esc(c.titulo);
        return "<li>" + nome + '<span class="discreto"> · ' + esc([c.entidade, c.lugar].filter(Boolean).join(", ")) +
          " · " + vezes(c.n, um, varios) + "</span></li>";
      }).join("") : '<li class="vazio">' + vazio + "</li>";
    };
    var barras = function (id, est, um, varios) {
      var maior = est.length ? est[0].n : 0;
      el(id).innerHTML = est.length ? est.map(function (e) {
        return '<div class="barra"><span>' + esc(e.estado) + '</span><span class="barra-fundo"><span class="barra-cheia" style="width:' +
          (maior ? e.n * 100 / maior : 0).toFixed(1) + '%"></span></span><span class="barra-valor">' + vezes(e.n, um, varios) + "</span></div>";
      }).join("") : '<p class="vazio">Ainda não há números.</p>';
    };
    // cursos como barras, no mesmo estilo dos estados (pedido do responsável, 11/12/2026); o nome só é link se o curso
    // continua com inscrições abertas ou por abrir na lista do site (cursos-web.json)
    var ativos = {};
    var barrasCursos = function (id, itens, um, varios) {
      var maior = itens.length ? itens[0].n : 0;
      el(id).innerHTML = itens.map(function (c) {
        var nome = c.pagina && ativos[c.id] ? '<a href="' + esc(c.pagina) + '">' + esc(c.titulo) + "</a>" : esc(c.titulo);
        var quem = [(c.entidade || "").replace(/\s*\([^)]*\)\s*/g, " ").trim(), c.lugar].filter(Boolean).join(" · ");
        return '<div class="barra"><span>' + nome + (quem ? '<small class="barra-sub">' + esc(quem) + "</small>" : "") +
          '</span><span class="barra-fundo"><span class="barra-cheia" style="width:' + (maior ? c.n * 100 / maior : 0).toFixed(1) +
          '%"></span></span><span class="barra-valor">' + vezes(c.n, um, varios) + "</span></div>";
      }).join("");
    };
    // «Mais procurados no seu estado» (11/12/2026, pedido do responsável: o gráfico por estado não levava a nada). O estado
    // da pessoa vem do último lugar buscado neste aparelho ou, se não houver, do estado aproximado pelo endereço de
    // internet (o servidor da busca devolve só a sigla). Com cursos desse estado, mostra-os em barras com link; sem
    // estado ou sem cursos com números suficientes, links «Ver os cursos de …» para os estados mais procurados.
    var preposicao = function (nome) {
      var no = ["Acre", "Amapá", "Amazonas", "Ceará", "Distrito Federal", "Espírito Santo", "Maranhão", "Mato Grosso",
        "Mato Grosso do Sul", "Pará", "Paraná", "Piauí", "Rio de Janeiro", "Rio Grande do Norte", "Rio Grande do Sul", "Tocantins"];
      return (no.indexOf(nome) >= 0 ? "no " : ["Bahia", "Paraíba"].indexOf(nome) >= 0 ? "na " : "em ") + nome;
    };
    var estadoDaPessoa = new Promise(function (resolve) {
      var u = null;
      try { u = JSON.parse(localStorage.getItem("ultimo-lugar") || "null"); } catch (e) { u = null; }
      if (u && /^BR-[A-Z]{2}$/.test(u.onde || "")) return resolve(u.onde);
      if (!BUSCA_IA_URL || !window.fetch) return resolve("");
      var fim = setTimeout(function () { resolve(""); }, 3000);
      fetch(BUSCA_IA_URL + "/onde").then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { clearTimeout(fim); resolve(d && /^[A-Z]{2}$/.test(d.uf || "") ? "BR-" + d.uf : ""); })
        .catch(function () { clearTimeout(fim); resolve(""); });
    });
    var blocoEstado = function (pre, dados, um, varios) {
      var est = dados.estados || [], por = dados.por_estado || {};
      return estadoDaPessoa.then(function (uf) {
        var nome = ((est.filter(function (e) { return e.id === uf; })[0]) || {}).estado || "";
        var meus = uf && por[uf] ? por[uf] : [];
        el(pre + "-estado-cursos").innerHTML = ""; el(pre + "-estado-links").innerHTML = "";
        if (meus.length && nome) {
          el(pre + "-estado-titulo").textContent = "Mais procurados " + preposicao(nome);
          barrasCursos(pre + "-estado-cursos", meus, um, varios);
          el(pre + "-estado-links").innerHTML = '<a href="cursos.html?onde=' + encodeURIComponent(uf) + '">Ver todos os cursos ' + esc(preposicao(nome)) + "</a>";
        } else {
          // sem o estado da pessoa (ou sem cursos dele), o bloco não aparece: os links «Estados com mais procura» saíram
          // a 13/12/2026, a pedido do responsável
          return false;
        }
        return true;
      });
    };
    var semNada = function () { return Promise.resolve(null); };
    Promise.all([carregar("dados/acessos.json").catch(semNada), carregar("dados/acessos_ga.json").catch(semNada),
                 carregar("dados/cursos-web.json").catch(semNada)]).then(function (r) {
      var d = r[0], g = r[1];
      ((r[2] && r[2].cursos) || []).forEach(function (c) {
        if ((c.turmas || []).length ? turmasAtuais(c).length > 0 : janelaCurso(c)) ativos[c.id] = 1;
      });
      // os dois quadros podem aparecer juntos; o do Google Analytics sai sozinho a 19/12/2026, quando o contador já tem 7 dias
      if (d && d.atualizado) {
        el("acessos-data").textContent = "Atualizada algumas vezes por dia; última atualização em " + new Date(d.atualizado).toLocaleString("pt-BR",
          { timeZone: "America/Sao_Paulo", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) + " (horário de Brasília).";
        // só aparecem os blocos que têm números; sem nenhum, uma frase curta diz que o contador está a começar
        var hoje = d.hoje || [], insc = d.inscricoes || [], est = d.estados || [];
        barrasCursos("acessos-hoje", hoje, "vez", "vezes"); el("acessos-bloco-hoje").hidden = !hoje.length;
        barrasCursos("acessos-inscricoes", insc, "clique", "cliques"); el("acessos-bloco-inscricoes").hidden = !insc.length;
        if (hoje.length || insc.length) blocoEstado("acessos", d, "vez", "vezes").then(function (ok) { el("acessos-bloco-estado").hidden = !ok; });
        // sem listas, a explicação do contador fica escondida e só uma frase no fim diz que ele começou (11/12/2026)
        var temListas = !!(hoje.length || insc.length);
        el("acessos-contador").hidden = !temListas;
        caixa.hidden = false;
      }
      if (g && (g.cursos || []).length && Date.now() < Date.parse("2026-12-19T03:00:00Z")) {
        barrasCursos("acessos-ga-cursos", g.cursos, "pessoa", "pessoas");
        blocoEstado("acessos-ga", g, "pessoa", "pessoas").then(function (ok) { el("acessos-ga-bloco-estado").hidden = !ok; });
        el("acessos-ga").hidden = false; caixa.hidden = false;
      }
    });
  }

  // ------------------------------------------------------------ Cursos
  function cursos(site) {
    var calendarioRedesenhar = function () {};
    var params = new URLSearchParams(location.search);
    var escolhidas = (params.get("quero") || "").split(",").filter(Boolean);
    var onde = el("cursos-onde");
    var texto = el("cursos-texto");
    if (params.get("texto")) texto.value = params.get("texto").slice(0, 60);
    var textoSoTitulo = params.get("em") === "titulo" ? texto.value : null;  // vale só enquanto o texto for o mesmo
    // busca por frase (em teste): a lista veio de uma frase? então os filtros escolhidos chamam-se «Entendemos assim»,
    // até a pessoa mexer num filtro; «nao» traz as partes da frase que não viraram filtro (9/12/2026)
    var deFrase = params.get("entendemos") === "1", deFraseNao = (params.get("nao") || "").slice(0, 80);
    var cidadeDaFrase = deFrase ? (params.get("cidade") || "") : "", municipiosCoords = null;
    if (!FRASE_ATIVA) {  // sem a busca por frase (?frase=0), a caixa de palavra volta à coluna dos filtros
      var campoSoTexto = texto.closest(".campo");
      if (campoSoTexto) campoSoTexto.hidden = false;
    }
    if (FRASE_ATIVA) {
      var rotTexto = document.querySelector('label[for="cursos-texto"]');
      if (rotTexto) rotTexto.textContent = "Buscar por palavra ou frase";
      texto.placeholder = "Ex.: costura perto de Recife";
      // a caixa «O que você procura?», no topo dos resultados, faz as duas coisas; esta sai da coluna dos filtros
      // (pedido do responsável, 13/12/2026) mas fica escondida: guarda a palavra dos links «?texto=»
      // 16/12/2026: escondida já no HTML («hidden»), não por JavaScript depois de carregar: esconder depois
      // empurrava a coluna dos filtros e dava 0,34 de mudança de layout (CLS) no PageSpeed do celular

      // Enter numa frase com lugar, horário, idade…: vira filtros; uma ou duas palavras soltas continuam como hoje
      texto.addEventListener("keydown", function (ev) {
        if (ev.key !== "Enter") return;
        var r = lerFrase(texto.value, site.locais, null);
        var temMais = r.onde || r.facilita.length || r.quero.length || r.certificado || /\b(em|perto|proximo|moro|sou de)\b/.test(semAcentos(texto.value));
        if (temMais && texto.value.trim().split(/\s+/).length > 2) { ev.preventDefault(); irParaFrase(texto.value, site.locais); }
      });
    }
    var lista = el("cursos-lista");
    var contagem = el("cursos-contagem");
    var botaoVerLista = el("cursos-ver-lista");
    var todos = [], todosComFuturos = [];
    // «Para estudar por conta própria» (regra F11, 18/12/2026): grupo à parte, fora das contagens; aparece no fim da lista
    // quando o tema ou a palavra buscada combinam com alguma aula
    var estudoLivre = [], estudoTodos = false;
    // paginação: 10 cursos por página, para a lista não ficar pesada (pedido do responsável, 25/11/2026)
    var hashInicial = location.hash;  // o filtrar() reescreve o endereço sem o #curso-…: guardar o destino antes
    var POR_PAGINA = 10, pagina = Math.max(1, parseInt(params.get("pagina"), 10) || 1), manterPagina = true, ultimoRes = [];
    // «Incluir cidades até 50 km» (1/12/2026, pedido do responsável): com uma cidade escolhida, junta à lista os
    // cursos presenciais de outras cidades do mesmo estado a até 50 km em linha reta, depois dos da cidade, do mais
    // perto para o mais longe, cada um com «Em Y, a N km de X». Coordenadas (IBGE) em dados/cidades-coords.json.
    var perto50 = el("cursos-perto50"), perto50Rotulo = el("cursos-perto50-rotulo"), coordsCidades = null, pertoDe = new Map();
    if (perto50 && params.get("perto") === "50") perto50.checked = true;
    // a mesma navegação aparece no começo e no fim da lista (pedido do responsável, 25/11/2026)
    var navsPaginas = ["acima", "abaixo"].map(function (onde) {
      var nav = document.createElement("nav");
      nav.className = "paginacao paginacao-" + onde; nav.hidden = true;
      nav.setAttribute("aria-label", onde === "acima" ? "Páginas da lista de cursos (início)" : "Páginas da lista de cursos (fim)");
      lista.insertAdjacentElement(onde === "acima" ? "beforebegin" : "afterend", nav);
      return nav;
    });
    var caixaBuscas = document.createElement("div");
    caixaBuscas.className = "buscas-caixa"; caixaBuscas.id = "cursos-buscas";
    contagem.insertAdjacentElement("afterend", caixaBuscas);
    var buscaAoAbrir = chaveBusca(location.search), novosDesde = null;  // dia da visita anterior a esta busca salva
    function nomeDaBusca() {
      var partes = [];
      if (onde.value) partes.push(onde.options[onde.selectedIndex].text.replace(/^Brasil\s*[–-]\s*/, ""));
      escolhidas.forEach(function (id) { partes.push(rotulos[id] || id); });
      barreiras.forEach(function (id) { var bt = ulBarreiras.querySelector('[data-barreira="' + id + '"]'); partes.push(bt ? bt.textContent : id); });
      if (cidade.value) partes.push(cidade.value);
      if (duracao && duracao.value) partes.push(duracao.options[duracao.selectedIndex].text);
      if (certificado && certificado.checked) partes.push("Certificado gratuito");
      if (marcaEscolhida) partes.push(textoMarca(marcaEscolhida));
      if (texto.value.trim()) partes.push("“" + texto.value.trim().slice(0, 40) + "”");
      return partes.join(", ") || "Todos os cursos";
    }
    function desenharBuscasSalvas(q) {
      var atual = chaveBusca(q), l = lerBuscas();
      var salva = l.some(function (b) { return chaveBusca(b.q) === atual; });
      var botao = !atual ? "" : salva
        ? '<p class="busca-salva">Esta busca está salva neste aparelho.</p>'
        : '<button type="button" class="botao secundario pequeno" id="cursos-salvar-busca">Salvar esta busca</button>' +
          '<span class="discreto"> Quando voltar, você vê quantos cursos novos apareceram.</span>';
      caixaBuscas.innerHTML = botao + '<div class="buscas-lista">' + buscasSalvasHtml(todos, atual) + "</div>";
    }
    caixaBuscas.addEventListener("click", function (ev) {
      var q = location.search.replace(/^\?/, "");
      if (ev.target.id === "cursos-salvar-busca") {
        var l = lerBuscas().filter(function (b) { return chaveBusca(b.q) !== chaveBusca(q); });
        l.unshift({ q: q.replace(/(^|&)pagina=\d+/, ""), nome: nomeDaBusca(), visto: hojeIso() });
        if (!gravarBuscas(l)) { caixaBuscas.insertAdjacentHTML("beforeend", '<p class="discreto">Este navegador não deixa guardar buscas.</p>'); return; }
        medir("salvar_busca", { estado: onde.value || "todos", total_salvas: Math.min(l.length, MAX_BUSCAS) });
        desenharBuscasSalvas(q);
        return;
      }
      var r = ev.target.getAttribute("data-remover-busca");
      if (r !== null) { var l2 = lerBuscas(); l2.splice(+r, 1); gravarBuscas(l2); desenharBuscasSalvas(q); }
    });
    var guiasPorId = {};
    var barreiras = (params.get("facilita") || "").split(",").filter(Boolean);
    var marcaEscolhida = params.get("marca") || "";
    var certificado = el("cursos-certificado");
    var duracao = el("cursos-duracao");
    if (certificado) certificado.checked = params.get("certificado") === "gratuito" || marcaEscolhida === "cert-gratuito";
    if (duracao && params.get("duracao") === "longo" && !duracao.querySelector('option[value="longo"]')) {
      // link antigo com «Mais de 20 horas»: a opção volta a aparecer só para este link
      var opt = document.createElement("option"); opt.value = "longo"; opt.textContent = "Mais de 20 horas"; duracao.appendChild(opt);
    }
    if (duracao && FAIXAS_DURACAO.some(function (x) { return x[0] === params.get("duracao"); })) duracao.value = params.get("duracao");
    if (marcaEscolhida === "cert-gratuito") marcaEscolhida = "";  // links antigos: agora é o filtro «Certificado»
    var marcaSumiu = "";  // marca de um link antigo que já nenhum curso tem
    var cidade = el("cursos-cidade");
    var notaBarreiras = el("cursos-nota-barreiras");
    var rotulos = {};
    site.necessidades.forEach(function (n) { rotulos[n.id] = n.rotulo; });
    var nomesLocal = {};
    site.locais.forEach(function (l) { nomesLocal[l.id] = l.rotulo; });

    var TURNO = { "Manhã": "De manhã", "Tarde": "À tarde", "Noite": "À noite" };

    // «Este curso é para mim?» (1/12/2026, pedido do responsável): respostas guardadas só neste aparelho
    // (localStorage), comparadas com os requisitos curtos de cada curso (c.pm, de scripts/requisitos.py, lidos do
    // texto oficial). Marca o cartão; não esconde nada, a não ser que a pessoa peça.
    var NIVEIS_ESCOLA = ["Não sei ler e escrever", "Sei ler e escrever", "Terminei o 5º ano", "Terminei o 7º ano",
      "Terminei o ensino fundamental (9º ano)", "Terminei o 1º ano do ensino médio", "Terminei o 2º ano do ensino médio",
      "Terminei o ensino médio", "Terminei a faculdade"];
    var EXIGE_ESCOLA = ["", "saber ler e escrever", "ter o 5º ano completo", "ter o 7º ano completo", "ter o ensino fundamental completo",
      "ter o 1º ano do ensino médio completo", "ter o 2º ano do ensino médio completo", "ter o ensino médio completo", "ter faculdade completa"];
    var CHAVE_PERFIL = "perfil-v1", perfil = {};
    // 9/12/2026 (pedido do responsável): a caixa saiu da busca porque confundia (a pessoa não sabia que tinha de abrir e,
    // depois de fechar, esquecia que tinha respondido e não entendia por que os cursos sumiam). Sem a caixa, as respostas
    // guardadas não são lidas: nenhum curso fica marcado nem escondido. O resto fica para uma futura busca por perfil.
    if (el("perfil")) { try { perfil = JSON.parse(localStorage.getItem(CHAVE_PERFIL) || "{}") || {}; } catch (e) { perfil = {}; } }
    function perfilAtivo() { return ["idade", "escola", "renda", "cad", "campo"].some(function (k) { return perfil[k] !== undefined && perfil[k] !== ""; }); }
    function fracaoSM(v) { return v === 0.5 ? "meio salário mínimo" : String(v).replace(".", ",") + (v === 1 ? " salário mínimo" : v === 1.5 ? " salário mínimo" : " salários mínimos"); }
    function avaliar(c) {
      var pm = c.pm || {}, faltas = [], confira = [], testados = 0, faltaEscola = false, faltaCad = false, jovem = false, outras = false;
      var idade = parseInt(perfil.idade, 10);
      if (!isNaN(idade)) {
        if (pm.i) { testados++; if (idade < pm.i) { faltas.push("ter pelo menos " + pm.i + " anos"); outras = true; jovem = idade >= 14 && idade < 18; } }
        if (pm.x) { testados++; if (idade > pm.x) { faltas.push("ter até " + pm.x + " anos"); outras = true; } }
      }
      if (perfil.escola !== undefined && perfil.escola !== "") {
        var esc = parseInt(perfil.escola, 10);
        if (pm.ec) confira.push("a escolaridade");
        else if (pm.e !== undefined) { testados++; if (esc < pm.e) { faltas.push(EXIGE_ESCOLA[pm.e]); faltaEscola = true; } }
      }
      if (perfil.renda) {
        var r = parseFloat(perfil.renda);
        if (pm.rc) confira.push("a renda");
        else if (pm.r) { testados++; if (r > pm.r) { faltas.push("renda da família de até " + fracaoSM(pm.r) + " por pessoa"); outras = true; } }
      }
      if (pm.cad && perfil.cad) {
        testados++;
        if (perfil.cad === "nao") { faltas.push("estar no CadÚnico"); faltaCad = true; }
        else if (perfil.cad === "naosei") confira.push("o CadÚnico");
      }
      if (pm.rur && perfil.campo) { testados++; if (perfil.campo === "nao") { faltas.push("trabalhar no campo (produtor ou trabalhador rural, ou da família)"); outras = true; } }
      if (faltas.length) return { estado: "falta", faltas: faltas, confira: confira, escola: faltaEscola, cad: faltaCad, jovem: jovem, outras: outras };
      if (confira.length) return { estado: "confira", confira: confira };
      if (testados) return { estado: "cumpre" };
      return null;
    }
    // quando falta escolaridade, o próximo passo é terminar a escola (pedido do responsável, 7/12/2026): link para os
    // cursos de EJA abertos no estado do curso (ou no estado escolhido); sem nenhum, para o guia da EJA
    function caminhoEja(c) {
      var uf = c.modalidade !== "online" && /^BR-/.test(c.local || "") ? c.local : (/^BR-/.test(onde.value) ? onde.value : "");
      var op = uf ? [].filter.call(onde.options, function (x) { return x.value === uf; })[0] : null;
      var nome = op ? op.textContent.replace(/^Brasil\s*[–-]\s*/, "").trim() : "";
      var temEja = uf && todos.some(function (x) { return x.local === uf && x.modalidade !== "online" && (x.necessidades || []).indexOf("escola") >= 0; });
      return temEja
        ? ' <a href="cursos.html?quero=escola&amp;onde=' + uf + '">Para terminar a escola de graça, veja a EJA ' + esc(noLugar(nome)) + "</a>."
        : ' <a href="guia-eja-como-voltar-a-estudar.html">Para terminar a escola de graça, veja como funciona a EJA</a>.';
    }
    // o próximo passo para cada coisa que falta (pedido do responsável, 7/12/2026): no máximo dois, por esta ordem
    function proximosPassos(c, a) {
      var passos = [];
      if (a.escola) passos.push(caminhoEja(c));
      if (a.cad) passos.push(' <a href="https://www.gov.br/pt-br/servicos/inscrever-se-no-cadastro-unico-para-programas-sociais-do-governo-federal">Para entrar no CadÚnico, veja como fazer o cadastro</a>.');
      if (a.jovem) passos.push(' <a href="guia-jovem-aprendiz.html">Para jovens a partir dos 14 anos, veja também como funciona o Jovem Aprendiz</a>.');
      if (a.outras && !perfil.esconder) passos.push(' <button type="button" class="perfil-so-combina botao secundario pequeno">Ver só os cursos em que você cumpre os requisitos</button>');
      return passos.slice(0, 2).join("");
    }
    function perfilHtml(c) {
      if (!perfilAtivo()) return "";
      var a = avaliar(c);
      if (!a) return "";
      if (a.estado === "falta") return '<p class="perfil-marca falta">Pelo que a página informa, para este curso falta: ' + esc(a.faltas.join("; ")) + "." + proximosPassos(c, a) + "</p>";
      if (a.estado === "confira") return '<p class="perfil-marca confira">Confira na página do curso ' + esc(a.confira.join(" e ")) + " exigida" + (a.confira.length > 1 ? "s" : "") + ".</p>";
      return '<p class="perfil-marca cumpre">Você cumpre os requisitos que a página informa.</p>';
    }
    (function montarPerfil() {
      var caixa = el("perfil");
      if (!caixa) return;
      var campos = { idade: el("perfil-idade"), escola: el("perfil-escola"), renda: el("perfil-renda"), cad: el("perfil-cad"), campo: el("perfil-campo") };
      campos.escola.innerHTML = '<option value="">Prefiro não dizer</option>' + NIVEIS_ESCOLA.map(function (n, i) { return '<option value="' + i + '">' + esc(n) + "</option>"; }).join("");
      Object.keys(campos).forEach(function (k) { if (perfil[k] !== undefined) campos[k].value = perfil[k]; });
      el("perfil-esconder").checked = !!perfil.esconder;
      if (perfilAtivo()) caixa.open = false;
      function gravar() {
        Object.keys(campos).forEach(function (k) { perfil[k] = campos[k].value; });
        perfil.esconder = el("perfil-esconder").checked;
        try { localStorage.setItem(CHAVE_PERFIL, JSON.stringify(perfil)); } catch (e) {}
        if (typeof filtrar === "function") { manterPagina = false; filtrar(); }
      }
      caixa.addEventListener("change", gravar);
      el("perfil-idade").addEventListener("input", function () { clearTimeout(gravar.t); gravar.t = setTimeout(gravar, 500); });
      el("perfil-apagar").addEventListener("click", function () {
        perfil = {};
        try { localStorage.removeItem(CHAVE_PERFIL); } catch (e) {}
        Object.keys(campos).forEach(function (k) { campos[k].value = ""; });
        el("perfil-esconder").checked = false;
        manterPagina = false; filtrar();
      });
    })();

    function antesHtml(c) {
      var g = (c.antes || []).map(function (id) { return guiasPorId[id]; }).filter(Boolean);
      if (!g.length) return "";
      return '<p class="antes">Antes, você vai precisar de: ' + g.map(function (x) {
        return '<a href="antes.html#' + esc(x.id) + '">' + esc(x.titulo.replace(/^Tirar o |^Fazer o |^Criar a /, "")) + "</a>";
      }).join(", ") + ".</p>";
    }

    function cursoHtml(c, i) {
      var turmas = turmasAtuais(c);
      // com uma cidade escolhida, o cartão mostra só as turmas dessa cidade; num curso de cidade vizinha («até 50 km»),
      // só as turmas das cidades a até 50 km, da mais perto para a mais longe (1/12/2026: antes aparecia primeiro uma
      // turma de outra região, ao lado de «Em São Vicente do Sul, a 26 km»)
      if (cidade.value && turmas.length) {
        var noPerto = pertoDe.get(c);
        var alvo = noPerto ? noPerto.cidades : [{ cidade: cidade.value, km: 0 }];
        var kmDe = {};
        alvo.forEach(function (x) { kmDe[normCidade(x.cidade)] = x.km; });
        var dali = turmas.filter(function (t) { return kmDe.hasOwnProperty(normCidade(t.cidade || (t.local && t.local.municipio) || "")); });
        if (dali.length) turmas = dali.sort(function (a, b) {
          return kmDe[normCidade(a.cidade || (a.local && a.local.municipio) || "")] - kmDe[normCidade(b.cidade || (b.local && b.local.municipio) || "")];
        });
      }
      // com um filtro de turno ligado, o cartão mostra só as turmas desse turno (25/11/2026)
      var turnosPedidos = barreiras.map(function (b) { return { manha: "Manhã", tarde: "Tarde", noite: "Noite" }[b]; }).filter(Boolean);
      if (turnosPedidos.length) {
        var doTurno = turmas.filter(function (t) { return turnosPedidos.indexOf(turnoDaTurma(t)) >= 0; });
        if (doTurno.length) turmas = doTurno;
      }
      var temTurmas = (c.turmas || []).length > 0;
      var factos = [];
      // marcas que filtram a lista quando se clica: data-filtro="tipo:valor" (onde, facilita ou marca)
      function marca(cls, txt, filtro) { return '<span class="' + cls + '" data-filtro="' + esc(filtro) + '">' + esc(txt) + "</span>"; }
      if (c.modalidade === "online") factos.push(onlineNacional(c) ? marca("local", "On-line", "onde:online") : marca("local", "On-line (" + (c.regiao || c.local) + ")", "onde:" + c.local));
      else {
        var partes = [c.cidade, c.regiao].filter(Boolean).filter(function (v, i, a) { return a.indexOf(v) === i; });
        var sitio = partes.join(", ") || nomesLocal[c.local] || "";
        var txtLocal = (c.modalidade === "misto" ? "Presencial e on-line" : "Presencial") + (sitio ? ": " + sitio : "");
        factos.push(c.local ? marca("local", txtLocal, "onde:" + c.local) : txtLocal);
      }
      var formato = formatoCurto(c);
      if (formato) {
        var hf = horasDe(c);
        factos.unshift('<span class="publico">' + esc(formato + (hf !== null ? " · " + String(hf).replace(".", ",") + " h" : "")) + "</span>");
      }
      if (c.certificado === "gratuito") factos.push(marca("bom", "Certificado gratuito", "marca:cert-gratuito"));
      // «Dá certificado» (28/12/2026): a página confirma o certificado, mas não diz se tem custo; não entra no filtro
      // «Certificado gratuito»
      else if (c.certificado === "sim") factos.push('<span class="bom">Dá certificado</span>');
      // nos formatos curtos o cartão diz sempre se há certificado (regra I11)
      else if (formato) factos.push('<span class="atencao">' + (c.certificado === "sem certificado" ? "Sem certificado" : "Certificado não informado") + "</span>");
      // regra do projeto: gratuidade só com frase da página que diga que não há custo; sem ela, avisa-se
      if (c.gratuidade_comprovada === false) factos.push(marca("atencao", "Gratuidade por confirmar", "marca:grat-confirmar"));
      // com cidade escolhida, «Últimos dias» olha o prazo das turmas que o cartão mostra (19/12/2026)
      var prazoCartao = cidade.value && temTurmas && turmas.length ? prazoDasTurmas(turmas) : prazoProximo(c);
      var nPrazo = diasAte(prazoCartao), breve = nPrazo !== null && nPrazo >= 0 && nPrazo <= DIAS_ALERTA;
      if (novosDesde && (c.primeiro_visto || "").slice(0, 10) > novosDesde) factos.unshift('<span class="novo">Novo desde a sua última visita</span>');
      else if (recente(c)) factos.unshift(marca("novo", "Novo!", "facilita:recente"));
      if (breve) factos.unshift(marca("urgente", quandoTermina(prazoCartao), "facilita:fecha_breve"));
      var turmasJa = turmas.filter(function (t) { return !turmaAbreEmBreve(t); });
      var turmasBreve = turmas.filter(turmaAbreEmBreve);
      if (temTurmas && !turmasJa.length && turmasBreve.length) {
        var abreEm = turmasBreve.map(function (t) { return t.abertura; }).sort()[0];
        factos.push('<span class="atencao">Inscrições abrem em ' + esc(dataBonita(abreEm)) + "</span>");
        if (turmasBreve.length > 1) factos.push(turmasBreve.length + " turmas a abrir");
      } else if (temTurmas) {
        // 26/12/2026 (auditoria): turmas cheias, só com lista de espera, não são «inscrições abertas» (igual a so_lista_espera)
        var espera = turmasJa.every(function (t) { return /lista de espera/i.test(t.info || ""); });
        factos.push(espera ? '<span class="atencao">' + (turmasJa.length === 1 ? "1 turma com lista de espera" : turmasJa.length + " turmas com lista de espera") + "</span>"
                           : '<span class="bom">' + (turmasJa.length === 1 ? "1 turma com inscrições abertas" : turmasJa.length + " turmas com inscrições abertas") + "</span>");
        if (turmasBreve.length) factos.push(turmasBreve.length === 1 ? "e 1 a abrir em breve" : "e " + turmasBreve.length + " a abrir em breve");
      } else {
        if (porAbrir(c)) factos.push('<span class="atencao">Inscrições abrem em ' + esc(dataBonita(c.abertura)) + (c.inscricoes_ate ? " e vão até " + esc(dataBonita(c.inscricoes_ate)) : "") + "</span>");
        else if (/lista de espera/i.test(c.titulo || "")) factos.push('<span class="atencao">Inscrição em lista de espera' + (c.inscricoes_ate ? " até " + esc(dataBonita(c.inscricoes_ate)) : "") + "</span>");
        else if (c.inscricoes_ate && !breve) factos.push('<span class="atencao">Inscrições até ' + esc(dataBonita(c.inscricoes_ate)) + "</span>");
        else if (c.data_por_confirmar) factos.push('<span class="atencao">Confirme a data na página oficial</span>');
        if (c.situacao === "Por confirmar") factos.push('<span class="atencao">Inscrições por confirmar</span>');
        if (c.inicio) factos.push("Aulas começam em " + esc(dataBonita(c.inicio)));
        if (c.matricula) factos.push("Se for aprovado: matrícula " + esc(c.matricula));
        (c.turnos || []).forEach(function (t) { if (TURNO[t]) factos.push(t === "Noite" ? marca("local", TURNO[t], "facilita:noite") : TURNO[t]); });
      }
      // com turmas: o turno vem das turmas que o cartão mostra (19/12/2026: «Bombeiro Civil» em Campinas à noite não tinha a
      // etiqueta «À noite», que antes só saía do turno informado para o curso inteiro)
      if (temTurmas) {
        var turnosVistos = turmas.map(turnoDaTurma);
        ["Manhã", "Tarde", "Noite"].forEach(function (t) {
          if (turnosVistos.indexOf(t) >= 0) factos.push(t === "Noite" ? marca("local", TURNO[t], "facilita:noite") : TURNO[t]);
        });
      }
      (c.etiquetas || []).forEach(function (e) { factos.push(marca("publico", e.texto, "marca:pub:" + e.texto)); });
      (c.acessibilidade || []).forEach(function (e) { factos.push(marca("acessivel", e.texto, "marca:acc:" + e.texto)); });
      // ajuda de custo (6/12/2026): a etiqueta diz só o tipo de ajuda; a frase da fonte vai em «condicoes», por baixo
      if (c.ajuda && c.ajuda_rotulo) factos.push(marca("bom", c.ajuda_rotulo, "facilita:ajuda"));
      if (c.duracao) factos.push(esc(c.duracao));
      var factosHtml = factos.map(function (f) {
        var mf = f.match(/^<span class="(\w+)" data-filtro="([^"]*)">(.*)<\/span>$/);
        // ícone de notebook (e não de alfinete) para o curso on-line de um estado (ícones, 19/12/2026)
        if (mf) return '<li class="' + mf[1] + ' filtravel"><button type="button" class="filtro' + (/^On-line/.test(mf[3]) ? " online-uf" : "") + '" data-filtro="' + mf[2] +
          '" title="Mostrar só os cursos assim">' + mf[3] + "</button></li>";
        var m = f.match(/^<span class="(\w+)">(.*)<\/span>$/);
        return m ? '<li class="' + m[1] + '">' + m[2] + "</li>" : "<li>" + (f.indexOf("<") >= 0 ? f : esc(f)) + "</li>";
      }).join("");
      var condicoes = [];
      (c.etiquetas || []).forEach(function (e) { condicoes.push("Sobre as vagas, a fonte diz: “" + esc(e.frase.replace(/[.\s]+$/, "")) + "”"); });
      var frasesAcess = (c.acessibilidade || []).map(function (e) { return e.frase; }).filter(function (f, i, a) { return a.indexOf(f) === i; });
      frasesAcess.forEach(function (f) { condicoes.push("Sobre acessibilidade, a fonte diz: “" + esc(f.replace(/[.\s]+$/, "")) + "”"); });
      if (c.ajuda && c.ajuda_rotulo) condicoes.push("Sobre a ajuda, a fonte diz: “" + esc(String(c.ajuda).replace(/\s*;;\s*/g, "; ").replace(/[.;\s]+$/, "")) + "”");
      if (c.gratuidade_comprovada === false) condicoes.push(GRATUIDADE_AVISO);
      // perfil do curso, não exigência (23/12/2026; base.separar_indicado e cartao_curso.py)
      if (c.indicado_para) condicoes.push("Indicado para, segundo a instituição: “" + esc(c.indicado_para.replace(/^(Perfil profissional\s+)?Este curso é (indicado )?para\s+/i, "").replace(/[.\s]+$/, "")) + "”");
      // com turmas, os documentos são os de cada turma
      var levarCurso = c.documentos && !temTurmas ? levarHtml(c.documentos) : "";
      // Atenção (6/12/2026): as páginas fixas de cada curso usam uma cópia deste cartão em scripts/cartao_curso.py;
      // uma mudança aqui (texto, ordem, classes) tem de ser feita também lá.
      // O título nunca é uma ligação (igual em todos os cursos): para ir ao site oficial usam-se os botões,
      // que dizem para onde levam.
      return '<li class="curso" id="' + idCartao(c, i) + '"><h2>' + esc(c.titulo) + "</h2>" + ouvirHtml() +
        (c.entidade ? '<p class="entidade">' + esc(c.entidade) + "</p>" : "") +
        descricaoHtml(c, true) +
        // como se distribuem as vagas (regra de 24/11/2026: sorteio e ordem de inscrição entram, com aviso claro)
        (c.aviso ? '<p class="vagas-aviso">' + esc(c.aviso) + '</p>' : "") +  // coluna «Aviso no site» (T14)
        (c.vagas === "sorteio" ? '<p class="vagas-aviso">Vagas por sorteio: inscrever-se não garante a vaga.</p>'
         : c.vagas === "matricula" ? '<p class="vagas-aviso">Vagas por ordem de chegada no dia da matrícula: a inscrição não garante a vaga.</p>'
         : c.vagas === "ordem" ? '<p class="vagas-aviso">Vagas por ordem de inscrição: inscreva-se cedo.</p>' : "") +
        // cartão geral: quantas turmas reúne, com a data da contagem (28/11/2026)
        (c.turmas_abertas ? '<p class="turmas-geral">Inclui ' + c.turmas_abertas.toLocaleString("pt-BR") +
          " " + esc(c.turmas_unidade || "turmas") + " com inscrições abertas (contadas a " + esc(dataBonita(c.turmas_contadas_em)) + "). Escolha a sua na página oficial.</p>" : "") +
        (pertoDe.has(c) ? '<p class="perto-marca">Em ' + esc(pertoDe.get(c).cidade) + ", a " + Math.round(pertoDe.get(c).km) + " km de " + esc(cidade.value) +
          " (em linha reta). O curso não é em " + esc(cidade.value) + ".</p>" : "") +
        '<ul class="factos">' + factosHtml + "</ul>" + perfilHtml(c) +
        (condicoes.length ? '<p class="condicao">' + condicoes.join(". ") + "</p>" : "") +
        (temTurmas ? "" : requisitosHtml(requisitosDe(c, null))) + levarCurso + antesHtml(c) +
        (temTurmas ? [[turmas.filter(function (t) { return !t.por_abrir; }), "Turmas com inscrições abertas"],
                      [turmas.filter(function (t) { return t.por_abrir; }), "Turmas com inscrições a abrir"]]
          .filter(function (g) { return g[0].length; })  // turmas só por abrir não são «com inscrições abertas» (8/12/2026)
          .map(function (g) { return '<div class="onde turmas"><p class="onde-titulo">' + g[1] + '</p><ul>' +
            g[0].map(function (t) { return turmaHtml(t, true, c.titulo, c); }).join("") + "</ul></div>"; }).join("") :
        ondeHtml(c)) +
        (!temTurmas && c.como_me_inscrever && c.como_me_inscrever.length ? '<details class="passos"><summary>Como se inscrever</summary><ol>' +
          c.como_me_inscrever.map(function (p) { return "<li>" + esc(p) + "</li>"; }).join("") + "</ol></details>" : "") +
        // botão do curso por baixo das turmas: só se levar a outra página que não a de uma das turmas
        // (antes repetia o mesmo edital ou a mesma lista; pedido do responsável, 23/11/2026)
        (temTurmas ? (turmas.some(function (t) { return semAncora(t.link) === semAncora(c.url); }) ? "" :
                     '<p class="link-oficial"><a href="' + esc(c.url) + '" rel="noopener">' +
                     ((c.destino || {}).tipo === "lista" ? "Ver todos os cursos na página oficial" : (c.destino || {}).tipo === "pdf" ? "Ver o edital (PDF)" : "Ver outras turmas na página oficial") + "</a></p>")
                   : (function () {
                       var b = destinoBotao(c.destino, false, "", (c.antes || []).indexOf("govbr") >= 0);
                       // curso «por abrir»: a inscrição ainda não abriu, o botão só serve para ver a página oficial
                       if (porAbrir(c)) b = { rotulo: "Ver a página oficial",
                                              nota: "A inscrição ainda não abriu. Volte a partir de " + esc(dataBonita(c.abertura)) + "." };
                       return guiaHtml(b.nota) +
                         '<a class="botao acao" href="' + esc(c.url) + '" rel="noopener">' + esc(b.rotulo) + "</a>";
                     })()) +
        (!temTurmas ? lembrarHtml(c.titulo, c.inscricoes_ate, c.url, c.modalidade === "online" ? "On-line" : c.cidade, porAbrir(c) ? c.abertura : "") : "") +
        caminhoHtml(c) +
        '<p class="verificado">' + (c.verificado_em ? 'Verificado em <time datetime="' + esc(c.verificado_em.slice(0, 10)) + '">' + esc(c.verificado_em.slice(8, 10) + "/" + c.verificado_em.slice(5, 7) + "/" + c.verificado_em.slice(0, 4)) + "</time>. " : "") +
        "Confirme sempre na página oficial antes de ir." + avisarErroHtml(c, true) + "</p></li>";
    }

    // Cursos do mesmo edital (26/11/2026, pedido do responsável): vários cursos presenciais sem turmas, com o mesmo
    // link, a mesma entidade, o mesmo prazo e os mesmos requisitos, aparecem num só cartão com a lista de cursos e
    // cidades (antes eram cartões quase iguais, um por curso, ex.: os 9 cursos do Proeja do Ifap).
    function normalTxt(t) {
      return String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
    }
    function chaveGrupo(c) {
      if ((c.turmas || []).length || c.modalidade === "online" || !c.url) return "";
      return [semAncora(c.url), c.entidade || "", c.inscricoes_ate || "", c.abertura || "", c.vagas || "",
              String(c.gratuidade_comprovada), c.matricula || "", JSON.stringify(requisitosDe(c, null)),
              JSON.stringify(c.como_me_inscrever || [])].join("\u0001");
    }
    function agrupar(res) {
      var porChave = {}, itens = [];
      res.forEach(function (c) {
        var k = chaveGrupo(c);
        if (k && porChave[k]) { porChave[k].push(c); return; }
        var g = [c];
        if (k) porChave[k] = g;
        itens.push(g);
      });
      return itens;
    }
    function grupoHtml(cs) {
      var c = cs[0];
      var comuns = function (f) { var v = f(c); return cs.every(function (x) { return f(x) === v; }) ? v : ""; };
      var factos = [];
      function marca(cls, txt, filtro) { return '<li class="' + cls + ' filtravel"><button type="button" class="filtro" data-filtro="' +
        esc(filtro) + '" title="Mostrar só os cursos assim">' + esc(txt) + "</button></li>"; }
      if (cs.some(function (x) { return novosDesde && (x.primeiro_visto || "").slice(0, 10) > novosDesde; })) factos.push('<li class="novo">Novo desde a sua última visita</li>');
      else if (cs.some(recente)) factos.push(marca("novo", "Novo!", "facilita:recente"));
      var breve = terminaEmBreve(c);
      if (breve) factos.unshift(marca("urgente", quandoTermina(prazoProximo(c)), "facilita:fecha_breve"));
      factos.push(marca("local", "Presencial: " + ([comuns(function (x) { return x.cidade || ""; }), c.regiao].filter(Boolean).join(", ") || String(nomesLocal[c.local] || "").replace(/^Brasil\s*[–-]\s*/, "")), "onde:" + c.local));
      if (c.gratuidade_comprovada === false) factos.push(marca("atencao", "Gratuidade por confirmar", "marca:grat-confirmar"));
      if (porAbrir(c)) factos.push('<li class="atencao">Inscrições abrem em ' + esc(dataBonita(c.abertura)) + (c.inscricoes_ate ? " e vão até " + esc(dataBonita(c.inscricoes_ate)) : "") + "</li>");
      else if (c.inscricoes_ate && !breve) factos.push('<li class="atencao">Inscrições até ' + esc(dataBonita(c.inscricoes_ate)) + "</li>");
      if (c.situacao === "Por confirmar") factos.push('<li class="atencao">Inscrições por confirmar</li>');
      if (c.matricula) factos.push("<li>Se for aprovado: matrícula " + esc(c.matricula) + "</li>");
      var turnoComum = comuns(function (x) { return (x.turnos || []).join(","); });
      turnoComum.split(",").filter(Boolean).forEach(function (t) { if (TURNO[t]) factos.push(t === "Noite" ? marca("local", TURNO[t], "facilita:noite") : "<li>" + esc(TURNO[t]) + "</li>"); });
      var condicoes = [];
      (c.etiquetas || []).forEach(function (e) { condicoes.push("Sobre as vagas, a fonte diz: “" + esc(e.frase.replace(/[.\s]+$/, "")) + "”"); });
      if (c.gratuidade_comprovada === false) condicoes.push(GRATUIDADE_AVISO);
      // perfil do curso, não exigência (23/12/2026; base.separar_indicado e cartao_curso.py)
      if (c.indicado_para) condicoes.push("Indicado para, segundo a instituição: “" + esc(c.indicado_para.replace(/^(Perfil profissional\s+)?Este curso é (indicado )?para\s+/i, "").replace(/[.\s]+$/, "")) + "”");
      var cidadeComum = comuns(function (x) { return x.cidade || ""; });
      // título (29/11/2026, a pedido do responsável): diz o que é o curso. O nome-base tira do título as partes que
      // repetem a entidade ou o programa («SENAI Betim», «Programa Autonomia e Renda Petrobras») e o turno entre
      // parênteses; o mesmo curso em várias turmas ou cidades é 1 curso, não «N cursos».
      var entN = normalTxt(c.entidade || "");
      function nomeBase1(x) {
        var cid = normalTxt(x.cidade || "");
        // divide por « – » fora de parênteses («(EJA – Proeja)» fica inteiro)
        var t = String(x.titulo || ""), cortes = [], prof = 0, ini = 0;
        for (var q = 0; q < t.length; q++) {
          if (t[q] === "(") prof++;
          else if (t[q] === ")") prof = Math.max(0, prof - 1);
          else if (prof === 0 && /\s/.test(t[q]) && /[–—-]/.test(t[q + 1] || "") && /\s/.test(t[q + 2] || "")) {
            cortes.push(t.slice(ini, q)); ini = q + 3; q += 2;
          }
        }
        cortes.push(t.slice(ini));
        var partes = [], noLocal = false;
        cortes.map(function (p) {
          return p.replace(/\s*\((?:manh[ãa]|tarde|noite|integral|diurno|noturno|vespertino|matutino)[^)]*\)\s*/gi, " ").trim();
        }).forEach(function (p, k) {
          // fora: partes que repetem a entidade ou o programa, e a parte do local («IFMT Campus Cáceres – Professor
          // Olegário Baldo»: a partir de «Campus», tudo é o nome do campus)
          if (k > 0 && (/\bcampus\b/i.test(p) || (cid && normalTxt(p).indexOf(cid) >= 0))) noLocal = true;
          if (p && (k === 0 || (!noLocal && entN.indexOf(normalTxt(p)) < 0))) partes.push(p);
        });
        // o dia da semana é a turma, não o curso («Inglês para iniciantes (A1), às quartas-feiras»)
        return partes.map(function (p) {
          return p.replace(/,?\s+(?:às|aos|nas|nos)\s+(?:segunda|terça|quarta|quinta|sexta|sábado|domingo)s?(?:-feiras?)?\b.*$/i, "").trim();
        });
      }
      // partes finais iguais em todos os cursos do grupo («– Programa Municipal de Qualificação (PMQER)…») saem do título
      var segs = cs.map(nomeBase1);
      while (segs.every(function (g) { return g.length > 1 && g[g.length - 1] === segs[0][segs[0].length - 1]; })) {
        segs = segs.map(function (g) { return g.slice(0, -1); });
      }
      var baseDe = new Map();
      cs.forEach(function (x, k) { baseDe.set(x, segs[k].join(" – ")); });
      function nomeBase(t) { var x = cs.find(function (y) { return y.titulo === t; }); return x ? baseDe.get(x) : t; }
      var bases = [], cidades = [];
      cs.forEach(function (x) {
        var b = baseDe.get(x);
        if (bases.indexOf(b) < 0) bases.push(b);
        String(x.cidade || "").split(/\s*,\s*/).filter(Boolean).forEach(function (cd) { if (cidades.indexOf(cd) < 0) cidades.push(cd); });
      });
      var ondeT = cidades.length > 1 ? "em " + cidades.length + " cidades" : cidadeComum ? esc(cidadeComum) : "";
      var turmasT = cs.length > bases.length && cidades.length <= 1 ? cs.length + " turmas" : "";
      function eLista(xs) {
        if (xs.length < 2) return xs[0];
        // nomes com vírgula ou «e» lá dentro («Montador de Andaime, Formas e Escoramento») separam-se com « / »
        if (xs.some(function (n) { return /,|\se\s|\s[–—]\s/.test(n); })) return xs.join(" / ");
        return xs.slice(0, -1).join(", ") + " e " + xs[xs.length - 1];
      }
      var nomes = bases.map(esc), juntos = eLista(nomes), resumido = false;
      // muitos cursos com o mesmo começo e o mesmo fim («Técnico em … integrado ao ensino médio (EJA – Proeja)»):
      // «Técnico em Logística, Informática e Agropecuária, integrado ao ensino médio (EJA – Proeja)»
      if (bases.length > 1 && (bases.length > 3 || juntos.length > 110)) {
        var pal = bases.map(function (b) { return b.split(/\s+/); });
        var pre = 0, suf = 0, menor = Math.min.apply(null, pal.map(function (w) { return w.length; }));
        while (pre < menor && pal.every(function (w) { return w[pre] === pal[0][pre]; })) pre++;
        while (suf < menor - pre && pal.every(function (w) { return w[w.length - 1 - suf] === pal[0][pal[0].length - 1 - suf]; })) suf++;
        var meios = pal.map(function (w) { return w.slice(pre, w.length - suf).join(" ").replace(/^[,–\s]+|[,–\s]+$/g, ""); })
          .filter(function (m, k, todos) { return todos.indexOf(m) === k; });
        if ((pre >= 2 || suf >= 3) && meios.every(Boolean)) {
          var comeco = pal[0].slice(0, pre).join(" "), fim = pal[0].slice(pal[0].length - suf).join(" ").replace(/^[,–\s]+/, "");
          var ligar = function (lista) { return [comeco, lista].filter(Boolean).join(" ") + (fim ? (/^\(/.test(fim) ? " " : ", ") + fim : ""); };
          var curto = ligar(meios.length < 2 ? meios[0]
            : meios.some(function (m) { return /,|\se\s/.test(m); }) ? meios.join(" / ")  // «Administração / Manutenção e Suporte em Informática»
            : meios.slice(0, -1).join(", ") + " e " + meios[meios.length - 1]);
          // longo demais: não se escolhem dois nomes para o título (davam destaque a cursos ao acaso); fica o título geral
          if (curto.length <= 170) { juntos = esc(curto); resumido = true; }
        }
      }
      var titulo = bases.length === 1 || resumido || (bases.length <= 3 && juntos.length <= 110)
        ? juntos + (ondeT || turmasT ? " — " + [ondeT, turmasT].filter(Boolean).join(", ") : "")
        // muitos cursos diferentes: título geral, sem nomes (pedido do responsável, 19/12/2026: «Padeiro, Comprador e mais 78
        // cursos» parecia dar destaque a dois cursos; eram só os dois nomes mais curtos). Os nomes ficam na lista do bloco.
        : bases.length + " cursos com a mesma inscrição" + (ondeT || turmasT ? " — " + [ondeT, turmasT].filter(Boolean).join(", ") : "");
      var titulos = bases;
      var lista = cs.map(function (x) {
        // 12/12/2026 (M8 revista): a cidade só aparece por curso quando o bloco tem mais de uma
        var det = [cidades.length > 1 ? x.cidade : "", turnoComum ? "" : (x.turnos || []).map(function (t) { return TURNO[t] || t; }).join(", "), x.duracao,
                   x.inicio ? "aulas começam em " + dataCurtaG(x.inicio) : ""].filter(Boolean);
        var soUm = cs.every(function (y) { return nomeBase(y.titulo) === nomeBase(x.titulo); });
        // 12/12/2026: na lista do bloco, o nome do curso sem as partes repetidas por todos («– Programa Trajetórias 2027
        // (Senac-RS), Porto Alegre»), como no título do bloco; o título inteiro fica na página do curso
        var rotulo = baseDe.get(x) || x.titulo;
        // dois cursos do bloco com o mesmo nome curto (ex.: o mesmo técnico em dois campi da mesma cidade): título inteiro
        if (cs.filter(function (y) { return baseDe.get(y) === rotulo; }).length > 1) rotulo = x.titulo;
        if (soUm) {
          var turnoX = (x.turnos || []).map(function (t) { return TURNO[t] || t; }).join(", ");
          rotulo = [cidades.length > 1 ? x.cidade : "", turnoX].filter(Boolean).join(" · ") || x.cidade || nomeBase(x.titulo);
          det = det.filter(function (d) { return d !== x.cidade && d !== turnoX; });
        }
        return '<li id="' + idCartao(x, todos.indexOf(x)) + '"><strong>' + esc(rotulo) + "</strong>" +
          (det.length ? '<br><span class="discreto">' + esc(det.join(" · ")) + "</span>" : "") +
          (x.descricao ? '<details class="grupo-descricao"><summary>Sobre este curso</summary>' + descricaoHtml(x, false) + ondeHtml(x) + "</details>" : ondeHtml(x)) + "</li>";
      }).join("");
      var b = destinoBotao(c.destino, false, "", (c.antes || []).indexOf("govbr") >= 0);
      if (porAbrir(c)) b = { rotulo: "Ver a página oficial", nota: "A inscrição ainda não abriu. Volte a partir de " + esc(dataBonita(c.abertura)) + "." };
      var verif = cs.map(function (x) { return x.verificado_em || ""; }).filter(Boolean).sort()[0] || "";
      return '<li class="curso grupo"><h2>' + titulo + "</h2>" +
        (c.entidade ? '<p class="entidade">' + esc(c.entidade) + "</p>" : "") +
        (c.vagas === "sorteio" ? '<p class="vagas-aviso">Vagas por sorteio: inscrever-se não garante a vaga.</p>'
         : c.vagas === "matricula" ? '<p class="vagas-aviso">Vagas por ordem de chegada no dia da matrícula: a inscrição não garante a vaga.</p>'
         : c.vagas === "ordem" ? '<p class="vagas-aviso">Vagas por ordem de inscrição: inscreva-se cedo.</p>' : "") +
        '<ul class="factos">' + factos.join("") + "</ul>" +
        (condicoes.length ? '<p class="condicao">' + condicoes.join(". ") + "</p>" : "") +
        '<div class="onde grupo-cursos"><p class="onde-titulo">' + (titulos.length === 1 ? "Cidades e turmas" : "Cursos e cidades") + "</p><ul>" + lista + "</ul></div>" +
        requisitosHtml(requisitosDe(c, null)) + antesHtml(c) +
        (c.como_me_inscrever && c.como_me_inscrever.length ? '<details class="passos"><summary>Como se inscrever</summary><ol>' +
          c.como_me_inscrever.map(function (p) { return "<li>" + esc(p) + "</li>"; }).join("") + "</ol></details>" : "") +
        guiaHtml(b.nota) +
        '<a class="botao acao" href="' + esc(c.url) + '" rel="noopener">' + esc(b.rotulo) + "</a>" +
        lembrarHtml((titulos.length <= 3 ? titulos.join(", ") : mil(titulos.length) + " cursos") + " (" + (c.entidade || "") + ")", c.inscricoes_ate, c.url, comuns(function (x) { return x.cidade || ""; }), porAbrir(c) ? c.abertura : "", true) +
        '<p class="verificado">' + (verif ? 'Verificado em <time datetime="' + esc(verif.slice(0, 10)) + '">' + esc(verif.slice(8, 10) + "/" + verif.slice(5, 7) + "/" + verif.slice(0, 4)) + "</time>. " : "") +
        "Confirme sempre na página oficial antes de ir." + avisarErroHtml(c, true) + "</p></li>";
    }

    // «no Ceará», «na Bahia», «em Pernambuco», «em Portugal»
    function noLugar(nome) {
      var no = ["Acre", "Amapá", "Amazonas", "Ceará", "Distrito Federal", "Espírito Santo", "Maranhão", "Mato Grosso",
        "Mato Grosso do Sul", "Pará", "Paraná", "Piauí", "Rio de Janeiro", "Rio Grande do Norte", "Rio Grande do Sul", "Tocantins"];
      return (no.indexOf(nome) >= 0 ? "no " : ["Bahia", "Paraíba"].indexOf(nome) >= 0 ? "na " : "em ") + nome;
    }
    // «Também perto» (30/11/2026, decisão do responsável): com uma cidade escolhida e menos de 3 cursos presenciais,
    // mostra à parte até 6 cursos de outras cidades do mesmo estado a até 50 km, com a cidade e a distância e o aviso
    // de que NÃO são na cidade escolhida. A contagem e a lista principal não mudam. Coordenadas (IBGE) em
    // dados/cidades-coords.json, só carregado quando é preciso.
    function normCidade(t) { return semAcentos(t).replace(/[^a-z0-9]+/g, " ").trim(); }
    function kmEntre(a, b) {
      var r = Math.PI / 180, dLa = (b[0] - a[0]) * r, dLo = (b[1] - a[1]) * r;
      var h = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin(dLo / 2) * Math.sin(dLo / 2);
      return 6371 * 2 * Math.asin(Math.sqrt(h));
    }
    function mostrarPerto(res, busca) {
      var caixa = el("cursos-perto");
      if (!caixa) {
        caixa = document.createElement("section");
        caixa.id = "cursos-perto"; caixa.className = "perto"; caixa.hidden = true;
        lista.insertAdjacentElement("afterend", caixa);
      }
      var o = busca.onde, cid = busca.cidade;
      if (perto50 && perto50.checked) { caixa.hidden = true; caixa.innerHTML = ""; return; }  // os vizinhos já estão na lista
      var presenciais = res.filter(function (c) { return c.modalidade !== "online"; }).length;
      if (!cid || !o || o === "online" || presenciais >= 3) { caixa.hidden = true; caixa.innerHTML = ""; return; }
      carregar("dados/cidades-coords.json").then(function (coords) {
        if (cidade.value !== cid || onde.value !== o) return;  // a escolha mudou entretanto
        var centro = coords[o + "|" + normCidade(cid)];
        if (!centro) { caixa.hidden = true; return; }
        var semCidade = {};
        for (var k in busca) semCidade[k] = busca[k];
        semCidade.cidade = "";
        var ja = res.filter(function () { return true; });
        var perto = [];
        todos.forEach(function (c) {
          if (c.modalidade === "online" || c.local !== o || ja.indexOf(c) >= 0 || !passaBusca(c, semCidade)) return;
          var melhor = null;
          cidadesDe(c).forEach(function (x) {
            if (normCidade(x) === normCidade(cid)) return;
            var p = coords[o + "|" + normCidade(x)];
            if (!p) return;
            var km = kmEntre(centro, p);
            if (km <= 50 && (!melhor || km < melhor.km)) melhor = { km: km, cidade: x };
          });
          if (melhor) perto.push({ c: c, km: melhor.km, cidade: melhor.cidade });
        });
        perto.sort(function (a, b) { return a.km - b.km || (prazoProximo(a.c) || "9999").localeCompare(prazoProximo(b.c) || "9999"); });
        perto = perto.slice(0, 6);
        if (!perto.length) { caixa.hidden = true; caixa.innerHTML = ""; return; }
        caixa.innerHTML = "<h2>Também perto de " + esc(cid) + " (outras cidades, até 50 km)</h2>" +
          '<p class="nota-pagina"><strong>Estes cursos não são em ' + esc(cid) + ":</strong> é preciso ir até a cidade indicada em cada um. " +
          "A distância é em linha reta; pela estrada é maior.</p>" +
          '<ul class="lista lista-estatica">' + perto.map(function (x) {
            var p = prazoProximo(x.c);
            var href = "cursos.html?onde=" + encodeURIComponent(o) + "&cidade=" + encodeURIComponent(x.cidade);
            return '<li class="curso"><h3><a href="' + href + '">' + esc(x.c.titulo) + "</a></h3>" +
              '<p class="meta"><strong>Em ' + esc(x.cidade) + ", a " + Math.round(x.km) + " km de " + esc(cid) + "</strong></p>" +
              '<p class="meta">' + esc(x.c.entidade || "") + (p ? " · Inscrições até " + esc(p.slice(8, 10) + "/" + p.slice(5, 7) + "/" + p.slice(0, 4)) : "") + "</p></li>";
          }).join("") + "</ul>";
        caixa.hidden = false;
      }).catch(function () { caixa.hidden = true; });
    }
    // linha discreta com o link para «Informações úteis na sua cidade» quando há uma cidade escolhida (30/11/2026)
    function mostrarEstudoLivre(busca) {
      var caixa = el("estudo-livre"), ul = el("estudo-livre-lista"), mais = el("estudo-livre-mais");
      if (!caixa || !ul) return;
      var t = semAcentos((busca.texto || "").trim());
      var sel = (busca.quero.length || t) && !busca.certificado ? estudoLivre.filter(function (c) {
        if (busca.quero.length && !(c.necessidades || []).some(function (n) { return busca.quero.indexOf(n) >= 0; })) return false;
        return !t || bateBusca(semAcentos([c.titulo, c.descricao, c.entidade].join(" ")), t);
      }) : [];
      caixa.hidden = !sel.length;
      if (!sel.length) { ul.innerHTML = ""; if (mais) mais.hidden = true; return; }
      var LIMITE = 6, mostrar = estudoTodos ? sel : sel.slice(0, LIMITE);
      ul.innerHTML = mostrar.map(function (c) {
        var d = (c.descricao || "").replace(/\s+/g, " ");
        if (d.length > 220) d = d.slice(0, 220).replace(/\s+\S*$/, "") + "…";
        return '<li class="estudo"><h3><a href="' + esc(c.url) + '" data-curso="' + esc(c.id) + '">' + esc(c.titulo) + "</a></h3>" +
          '<p class="meta">' + esc(c.entidade) + " · aulas on-line, sem inscrição e sem certificado</p>" +
          (d ? '<p class="descricao">' + (c.descricao_origem === "Resumo" ? "<em>Em resumo:</em> " : "") + esc(d) + "</p>" : "") +
          (c.aviso ? '<p class="discreto">' + esc(c.aviso) + "</p>" : "") + "</li>";
      }).join("");
      if (mais) {
        mais.hidden = sel.length <= LIMITE;
        mais.textContent = estudoTodos ? "Mostrar menos" : "Ver todas (" + sel.length + ")";
        mais.onclick = function () { estudoTodos = !estudoTodos; mostrarEstudoLivre(busca); };
      }
    }
    function mostrarInfoCidade(busca) {
      var p = el("cursos-info");
      if (!p) {
        p = document.createElement("p");
        p.id = "cursos-info"; p.className = "info-cidade"; p.hidden = true;
        lista.insertAdjacentElement("beforebegin", p);
      }
      if (!busca.cidade || !/^BR-/.test(busca.onde || "")) { p.hidden = true; p.innerHTML = ""; return; }
      p.innerHTML = '<a href="informacoes.html?onde=' + encodeURIComponent(busca.onde) + "&cidade=" + encodeURIComponent(busca.cidade) + '">' +
        "Onde fazer o CadÚnico em " + esc(busca.cidade) + " e as ocupações com mais contratações na região</a>";
      p.hidden = false;
    }
    // turmas que contam para a cidade escolhida (se nenhuma for dela, todas: cursos de «todo o estado» ou vizinhos)
    function turmasDaCidade(c) {
      var ts = turmasAtuais(c);
      if (!cidade.value) return ts;
      var d = ts.filter(function (t) { return normCidade(t.cidade || (t.local && t.local.municipio) || "") === normCidade(cidade.value); });
      return d.length ? d : ts;
    }
    // o curso só aparece por causa de turmas que ainda vão abrir (2/12/2026)
    function soAbreEmBreve(c) { var ts = turmasDaCidade(c); return ts.length > 0 && ts.every(turmaAbreEmBreve); }
    function aberturaNaCidade(c) { return turmasDaCidade(c).map(function (t) { return t.abertura || ""; }).sort()[0] || ""; }
    function copiaBusca(b) { var c = {}; for (var k in b) c[k] = b[k]; return c; }

    // Painel sem resultado: «Nenhum curso com essas opções.» e até 3 atalhos que tiram um filtro de cada vez, só os que
    // dão cursos, do que dá mais para o que dá menos (25/12/2026). Os atalhos usam o mesmo «tirar» dos filtros escolhidos.
    function mostrarSemResultado(busca, ativos, o) {
      var rodape = botaoVerLista && botaoVerLista.parentNode;
      if (!rodape) return;
      var caixa = el("cursos-sem-resultado");
      if (!caixa) { caixa = document.createElement("div"); caixa.id = "cursos-sem-resultado"; caixa.className = "sem-resultado"; rodape.insertBefore(caixa, botaoVerLista); }
      if (!busca) { caixa.hidden = true; caixa.innerHTML = ""; return; }
      var tentativas = [];
      ativos.forEach(function (a) {
        var partes = a[0].split(":"), tipo = partes.shift(), valor = partes.join(":"), b = copiaBusca(busca), txt = "";
        if (tipo === "quero") { b.quero = busca.quero.filter(function (x) { return x !== valor; }); txt = "Sem «" + a[1] + "»"; }
        else if (tipo === "facilita") { b.facilita = busca.facilita.filter(function (x) { return x !== valor; }); txt = "Sem «" + a[1] + "»"; }
        else if (tipo === "duracao") { b.duracao = ""; txt = "Com qualquer duração"; }
        else if (tipo === "certificado") { b.certificado = false; txt = "Sem exigir certificado gratuito"; }
        else if (tipo === "cidade") { b.cidade = ""; txt = "Em todo o estado, não só em " + a[1]; }
        else if (tipo === "texto") { b.texto = ""; b.soTitulo = false; txt = "Sem a palavra " + a[1]; }
        else if (tipo === "onde") { b.onde = ""; b.cidade = ""; txt = "Em todo o Brasil"; }
        else return;
        tentativas.push([a[0], txt, b]);
      });
      if (o && !ativos.some(function (a) { return a[0] === "onde"; })) {
        var bb = copiaBusca(busca); bb.onde = ""; bb.cidade = "";
        tentativas.push(["onde", "Em todo o Brasil", bb]);
      }
      var opcoes = tentativas.map(function (t) {
        var base = t[2].cidade ? todosComFuturos : todos;
        // na mesma unidade do botão «Ver N resultados» (os cursos da mesma inscrição contam 1)
        return { tirar: t[0], txt: t[1], n: agrupar(base.filter(function (c) { return passaBusca(c, t[2]); })).length };
      }).filter(function (x) { return x.n > 0; }).sort(function (a, b) { return b.n - a.n; }).slice(0, 3);
      caixa.hidden = false;
      caixa.innerHTML = '<p class="sem-resultado-titulo">Nenhum curso tem todas essas opções juntas.</p>' + (opcoes.length
        ? '<p class="discreto">Toque para tirar um filtro:</p><ul class="sem-resultado-lista">' + opcoes.map(function (x) {
            return '<li><button type="button" class="filtro-ativo" data-tirar="' + esc(x.tirar) + '">' + esc(x.txt) + ": " +
              (x.n === 1 ? "1 resultado" : mil(x.n) + " resultados") + "</button></li>";
          }).join("") + "</ul>"
        : '<p class="discreto">Tire uma das opções acima para ver mais cursos.</p>');
    }

    function filtrar() {
      // a palavra buscada aparece na caixa do topo (vinda de um link «?texto=», de «Você quis dizer» ou da caixa);
      // numa lista que veio de uma frase, a caixa mostra a frase inteira, como antes
      var topoTexto = el("frase-topo-texto");
      if (FRASE_ATIVA && !deFrase && topoTexto && document.activeElement !== topoTexto) topoTexto.value = texto.value;
      if (!dadosProntos) { carregarCursos(); return; }
      var o = onde.value;
      var buscaAtual = { quero: escolhidas, onde: o, facilita: barreiras, marca: marcaEscolhida, cidade: cidade.value,
                         certificado: !!(certificado && certificado.checked), duracao: duracao ? duracao.value : "",
                         texto: texto.value, soTitulo: textoSoTitulo !== null && texto.value === textoSoTitulo };
      comPorAbrir = !!cidade.value;
      var base = comPorAbrir ? todosComFuturos : todos;
      var buscaFeita = buscaAtual;
      var res = base.filter(function (c) { return passaBusca(c, buscaFeita); });
      // nenhum curso: tentar o masculino das palavras terminadas em «a» (formaMasculina)
      if (!res.length && texto.value.trim() && !buscaAtual.soTitulo) {
        var forma = formaMasculina(texto.value, base);
        if (forma !== texto.value) {
          var comForma = copiaBusca(buscaAtual); comForma.texto = forma;
          var resForma = base.filter(function (c) { return passaBusca(c, comForma); });
          if (resForma.length) { buscaFeita = comForma; res = resForma; }
        }
      }
      // ainda nenhum curso: a palavra pode estar pela metade («admi», «auriculo»); com 4 letras ou mais, vale o começo
      // de qualquer palavra (19/12/2026, camada 3b da M26)
      if (!res.length && texto.value.trim() && !buscaAtual.soTitulo) {
        prefixoLivre = true;
        try { res = base.filter(function (c) { return passaBusca(c, buscaFeita); }); } finally { prefixoLivre = false; }
      }
      // com uma palavra buscada, os cursos que a têm no título vêm primeiro (7/12/2026)
      var termosLidos = buscaAtual.soTitulo ? "" : semAcentos(buscaFeita.texto);
      var escondidosPerfil = 0;
      if (perfilAtivo()) {
        var falha = function (c) { var a = avaliar(c); return !!(a && a.estado === "falta"); };
        if (perfil.esconder) { var antes = res.length; res = res.filter(function (c) { return !falha(c); }); escondidosPerfil = antes - res.length; }
      }
      // ordem: presenciais primeiro; dentro de cada grupo, o prazo de inscrição mais próximo primeiro; os cursos sem
      // prazo (ex.: on-line sob demanda) no fim, do mais recente na planilha para o mais antigo (22/11/2026)
      var noTitulo = new Map();
      if (termosLidos.trim()) res.forEach(function (c) {
        var t = semAcentos(c.titulo || "");
        noTitulo.set(c, bateBusca(t, termosLidos) ? 2 : termosLidos.split(/[^a-z0-9]+/).some(function (w) { return w.length >= 3 && bateBusca(t, w); }) ? 1 : 0);
      });
      res.sort(function (a, b) {
        if (noTitulo.size) { var ra = noTitulo.get(a) || 0, rb = noTitulo.get(b) || 0; if (ra !== rb) return rb - ra; }
        var pa = a.modalidade === "online" ? 1 : 0, pb = b.modalidade === "online" ? 1 : 0;
        if (pa !== pb) return pa - pb;
        var fa = soAbreEmBreve(a) ? 1 : 0, fb = soAbreEmBreve(b) ? 1 : 0;  // os que ainda vão abrir vêm depois dos abertos
        if (fa !== fb) return fa - fb;
        if (fa) return aberturaNaCidade(a).localeCompare(aberturaNaCidade(b));
        var xa = prazoProximo(a), xb = prazoProximo(b);
        if (xa && xb && xa !== xb) return xa.localeCompare(xb);
        if (!!xa !== !!xb) return xa ? -1 : 1;
        return (b.primeiro_visto || "").localeCompare(a.primeiro_visto || "");
      });
      // com as respostas do «para mim», os cursos em que falta um requisito vão para o fim (a ordem dos outros fica)
      if (perfilAtivo() && !perfil.esconder) {
        var ok = [], nao = [];
        res.forEach(function (c) { var a = avaliar(c); (a && a.estado === "falta" ? nao : ok).push(c); });
        res = ok.concat(nao);
      }
      pertoDe = new Map();
      var nCidade = res.length, nVizinhos = 0;
      if (perto50Rotulo) perto50Rotulo.hidden = !(cidade.value && /^BR-/.test(o));
      if (perto50 && perto50.checked && cidade.value && /^BR-/.test(o)) {
        if (!coordsCidades) {
          carregar("dados/cidades-coords.json").then(function (d) { coordsCidades = d; manterPagina = true; filtrar(); }).catch(function () {});
        } else {
          var centro = coordsCidades[o + "|" + normCidade(cidade.value)];
          // cidade sem curso presencial (vinda de uma frase): o centro sai da lista de todos os municípios
          if (!centro && cidadeDaFrase) {
            if (!municipiosCoords) {
              carregar("dados/municipios.json").then(function (d) { municipiosCoords = d; manterPagina = true; filtrar(); }).catch(function () {});
            } else {
              var doUf = municipiosCoords[o.slice(3)] || {};
              Object.keys(doUf).some(function (n) { if (normCidade(n) === normCidade(cidade.value)) { centro = doUf[n]; return true; } return false; });
            }
          }
          if (centro) {
            var semCidade = {};
            for (var kk in buscaAtual) semCidade[kk] = buscaAtual[kk];
            semCidade.cidade = "";
            var vizinhos = [];
            todos.forEach(function (c) {
              if (c.modalidade === "online" || c.local !== o || res.indexOf(c) >= 0 || !passaBusca(c, semCidade)) return;
              if (perfilAtivo() && perfil.esconder) { var av = avaliar(c); if (av && av.estado === "falta") return; }
              var melhor = null, perto = [];
              cidadesDe(c).forEach(function (x) {
                if (normCidade(x) === normCidade(cidade.value)) return;
                var pc = coordsCidades[o + "|" + normCidade(x)];
                if (!pc) return;
                var km = kmEntre(centro, pc);
                if (km <= 50) { perto.push({ cidade: x, km: km }); if (!melhor || km < melhor.km) melhor = { km: km, cidade: x }; }
              });
              // os filtros de turma valem para as turmas das cidades perto (19/12/2026)
              if (melhor && buscaAtual.facilita && buscaAtual.facilita.length) {
                var naPerto = {};
                for (var kp in semCidade) naPerto[kp] = semCidade[kp];
                naPerto.cidadesTurmas = perto.map(function (x) { return x.cidade; });
                if (!passaBusca(c, naPerto)) melhor = null;
              }
              if (melhor) { melhor.cidades = perto; pertoDe.set(c, melhor); vizinhos.push(c); }
            });
            vizinhos.sort(function (a, b) {
              return pertoDe.get(a).km - pertoDe.get(b).km || (prazoProximo(a) || "9999").localeCompare(prazoProximo(b) || "9999");
            });
            nVizinhos = vizinhos.length;
            res = res.concat(vizinhos);
          }
        }
      }
      var notaPerfil = el("perfil-nota");
      if (!notaPerfil) { notaPerfil = document.createElement("p"); notaPerfil.id = "perfil-nota"; notaPerfil.className = "discreto"; lista.insertAdjacentElement("beforebegin", notaPerfil); }
      notaPerfil.textContent = escondidosPerfil ? escondidosPerfil + (escondidosPerfil === 1 ? " curso escondido" : " cursos escondidos") +
        " porque falta um requisito, pelas suas respostas em «Este curso é para mim?»." : "";
      notaPerfil.hidden = !escondidosPerfil;
      var presenciais = res.filter(function (c) { return c.modalidade !== "online"; }).length;
      // quantos quadros a lista mostra: cursos da mesma inscrição vão juntos num só (M8); a paginação conta quadros
      // («resultados») e o título conta cursos, por isso o título diz os dois quando são diferentes (18/12/2026, pedido do
      // responsável: «90 cursos presenciais» e «Mostrando 1–10 de 67 resultados» pareciam não bater)
      var nQuadros = agrupar(res).length;
      var emQuadros = nQuadros !== res.length ? " em " + (nQuadros === 1 ? "1 resultado" : mil(nQuadros) + " resultados") : "";
      var resumo = res.length === 1 ? "1 curso" : mil(res.length) + " cursos";
      if (o && o !== "online" && res.length) resumo += res.length === 1 ? " presencial" : " presenciais";
      resumo += emQuadros;
      // cartões gerais reúnem muitas turmas: a contagem diz também o total de turmas abertas (pedido do responsável, 28/11/2026)
      if (res.some(function (c) { return c.turmas_abertas; })) {
        var nOpcoes = res.reduce(function (s, c) { return s + ofertasAbertas(c); }, 0);
        // o número que se lê primeiro é o das turmas; os resultados vêm a seguir (pedido do responsável, 28/11/2026; «cartões» passou a «resultados», porque «cartão» lembra cartão de banco)
        resumo = nOpcoes.toLocaleString("pt-BR") + " oportunidades com inscrições abertas" +
          (o && o !== "online" ? " presenciais" : "") + " (em " + (nQuadros === 1 ? "1 resultado" : nQuadros.toLocaleString("pt-BR") + " resultados") + ")";
      }
      // sem cidade escolhida (estado ou Brasil): os cursos cuja inscrição ainda não abriu vêm ditos à parte, como já
      // acontecia com a cidade (revisão de 26/12/2026, aprovado pelo responsável: «2 cursos presenciais» no Acre, um
      // deles a abrir em 04/01). Só a frase da contagem muda; a lista e a ordem ficam iguais.
      if (!cidade.value && res.length) {
        var nFut = res.filter(function (c) { return !(c.turmas || []).length && porAbrir(c); }).length;
        if (nFut && nFut < res.length && resumo.indexOf("oportunidades") < 0) {
          var nAb = res.length - nFut;
          resumo = (nAb === 1 ? "1 curso" : mil(nAb) + " cursos") + (o && o !== "online" ? (nAb === 1 ? " presencial" : " presenciais") : "") +
            " com inscrições abertas e " + (nFut === 1 ? "1 com inscrições a abrir" : mil(nFut) + " com inscrições a abrir") +
            " nos próximos " + DIAS_POR_ABRIR + " dias" + (emQuadros ? " (" + emQuadros.replace(/^ em /, "") + ")" : "");
        } else if (nFut && nFut < res.length) {
          resumo += " e " + (nFut === 1 ? "1 curso com inscrições a abrir" : mil(nFut) + " cursos com inscrições a abrir") + " nos próximos " + DIAS_POR_ABRIR + " dias";
        } else if (nFut) {
          resumo = (nFut === 1 ? "1 curso com inscrições a abrir" : mil(nFut) + " cursos com inscrições a abrir") + " nos próximos " + DIAS_POR_ABRIR + " dias";
        }
      }
      var nBreve = res.filter(function (c) { return soAbreEmBreve(c) || (!(c.turmas || []).length && porAbrir(c)); }).length;
      if (cidade.value && nBreve && !nVizinhos) {
        var nAgora = res.length - nBreve;
        resumo = (nAgora === 1 ? "1 curso com inscrições abertas" : mil(nAgora) + " cursos com inscrições abertas") + " em " + cidade.value +
          " e " + (nBreve === 1 ? "1 com inscrições a abrir" : mil(nBreve) + " com inscrições a abrir") + " nos próximos " + DIAS_POR_ABRIR + " dias";
      }
      if (nVizinhos && !res.some(function (c) { return c.turmas_abertas; })) {
        resumo = (nCidade === 1 ? "1 curso" : mil(nCidade) + " cursos") + " em " + cidade.value + " e " +
          (nVizinhos === 1 ? "1 em outra cidade" : mil(nVizinhos) + " em outras cidades") + " até 50 km";
      }
      contagem.textContent = res.length ? resumo : "";
      var notaGrupos = el("cursos-nota-grupos");
      if (!notaGrupos) { notaGrupos = document.createElement("p"); notaGrupos.id = "cursos-nota-grupos"; notaGrupos.className = "discreto"; contagem.insertAdjacentElement("afterend", notaGrupos); }
      notaGrupos.textContent = "Alguns resultados reúnem vários cursos com a mesma inscrição.";
      notaGrupos.hidden = !(res.length && nQuadros !== res.length);
      var botaoVer = el("cursos-ver-lista");
      // sem resultado, o botão do painel não manda fechar: «Mudar as opções» volta ao topo dos filtros, e o painel diz
      // que filtro tirar para achar cursos (pedido do responsável, 25/12/2026)
      if (botaoVer) {
        botaoVer.textContent = res.length ? "Ver " + (nQuadros === 1 ? "1 resultado" : nQuadros.toLocaleString("pt-BR") + " resultados") : "Sem resultados: mudar as opções";
        botaoVer.setAttribute("data-vazio", res.length ? "" : "1");
      }
      medirBusca(texto.value, res.length);
      // filtros ativos, visíveis no topo da lista (na coluna da esquerda podem ficar fora da vista), cada um com ✕
      var ativos = [];
      escolhidas.forEach(function (id) {
        var n = (site.necessidades || []).filter(function (x) { return x.id === id; })[0];
        ativos.push(["quero:" + id, n ? n.rotulo : id]);
      });
      barreiras.forEach(function (id) {
        var bt = ulBarreiras.querySelector('[data-barreira="' + id + '"]');
        ativos.push(["facilita:" + id, bt ? bt.textContent : id]);
      });
      if (duracao && duracao.value) ativos.push(["duracao", duracao.options[duracao.selectedIndex].text]);
      if (certificado && certificado.checked) ativos.push(["certificado", "Certificado gratuito"]);
      if (deFrase && o) ativos.unshift(["onde", o === "online" ? "On-line" : /^regiao-/.test(o) ? nomeOpcao(onde) : "Estado: " + nomeOpcao(onde)]);
      if (cidade.value) ativos.push(["cidade", cidade.value]);
      if (cidade.value && perto50 && perto50.checked && /^BR-/.test(o)) ativos.push(["perto50", "E cidades até 50 km"]);
      if (periodo) ativos.push(["periodo", periodo.ini === periodo.fim ? "Inscrições em " + dataBonita(periodo.ini)
                                                                       : "Inscrições de " + dataBonita(periodo.ini) + " a " + dataBonita(periodo.fim)]);
      if (texto.value.trim()) ativos.push(["texto", "“" + texto.value.trim() + "”"]);
      var caixaAtivos = el("cursos-ativos");
      if (caixaAtivos) {
        var semPresencial = false;
        caixaAtivos.hidden = !ativos.length && !semPresencial;
        caixaAtivos.innerHTML = (ativos.length ? '<span class="filtros-ativos-titulo">' + (deFrase ? "Entendemos assim:" : "Filtros escolhidos:") + '</span> ' +
          ativos.map(function (a) {
            return '<button type="button" class="filtro-ativo" data-tirar="' + esc(a[0]) + '" aria-label="Tirar o filtro ' +
              esc(a[1]) + '">' + esc(a[1]) + ' <span aria-hidden="true">✕</span></button>';
          }).join(" ") + (ativos.length > 1 ? ' <button type="button" class="filtro-limpar" data-tirar="tudo">Limpar todos</button>' : "") : "") +
          (deFrase ? '<p class="discreto">Algo errado? Toque no ✕ para tirar um filtro, ou mude nos filtros' +
            (deFraseNao ? ". Não viraram filtro: «" + esc(deFraseNao) + "»" : "") + ".</p>" : "") +
          (semPresencial ? '<p class="discreto">Não há cursos presenciais ' + esc(noLugar(onde.options[onde.selectedIndex].text.replace(/^Brasil\s*[–-]\s*/, ""))) +
            (ativos.length ? " com estas escolhas" : " no momento") + ". Os cursos abaixo são on-line e servem em qualquer lugar.</p>" : "");
      }
      notaBarreiras.hidden = !barreiras.length && !(certificado && certificado.checked) && !(duracao && duracao.value);
      mostrarSemResultado(res.length ? null : buscaAtual, ativos, o);  // depois de montar «ativos»
      // «Terminam em breve»: no topo, os cursos desta escolha cujas inscrições acabam nos próximos 3 dias
      var breves = res.filter(terminaEmBreve).sort(function (a, b) { return prazoProximo(a).localeCompare(prazoProximo(b)); });
      var caixaBreve = el("cursos-breve");
      if (caixaBreve) {
        // só aparece quando há algum filtro escolhido; na entrada (sem estado nem filtros) fica escondido
        var algumFiltro = !!o || ativos.length > 0 || !!marcaEscolhida;
        caixaBreve.hidden = !algumFiltro || !breves.length || barreiras.indexOf("fecha_breve") >= 0;
        el("cursos-breve-lista").innerHTML = breves.map(function (c) {
          var sitio = c.modalidade === "online" ? "On-line" : cidadesDe(c).filter(function (v, i, a) { return a.indexOf(v) === i; }).slice(0, 3).join(", ") || c.cidade || "";
          return '<li><a href="#' + idCartao(c, todos.indexOf(c)) + '">' + esc(c.titulo) + "</a> " +
            '<span class="discreto">' + (sitio ? esc(sitio) + ". " : "") + esc(quandoTermina(prazoProximo(c)).replace(/^Últimos? dias?: i/, "I")) + "</span></li>";
        }).join("");
      }
      // Medição: combinação de filtros que não deu nenhum curso (uma vez por combinação, 1,5 s depois da última mudança)
      medirListaVazia(res.length, buscaAtual);
      // qualquer mudança de filtro volta à página 1; só os botões da paginação (e os links #curso-…) mantêm a página
      ultimoRes = res;
      var itens = agrupar(res);
      var totalPaginas = Math.max(1, Math.ceil(itens.length / POR_PAGINA));
      if (!manterPagina) pagina = 1;
      manterPagina = false;
      if (pagina > totalPaginas) pagina = totalPaginas;
      var daPagina = itens.slice((pagina - 1) * POR_PAGINA, pagina * POR_PAGINA);
      desenharPaginas(itens.length, totalPaginas);
      // o aviso só aparece com a lista (5/12/2026): na entrada, a caixa dos passos aparecia por cima dele depois de
      // carregar e o PageSpeed contava o salto (CLS 0,142 no computador)
      if (el("cursos-aviso")) el("cursos-aviso").hidden = false;
      var sugestao = "";
      if (!res.length && texto.value.trim()) {
        var tentativa = sugerirBusca(texto.value, comPorAbrir ? todosComFuturos : todos);
        if (tentativa) {
          var comSugestao = {};
          Object.keys(buscaAtual).forEach(function (k) { comSugestao[k] = buscaAtual[k]; });
          comSugestao.texto = tentativa;
          if ((comPorAbrir ? todosComFuturos : todos).some(function (c) { return passaBusca(c, comSugestao); })) sugestao = tentativa;
        }
      }
      medirSugestao(texto.value, sugestao);
      // sem resultado: dizer onde há cursos com as mesmas palavras (outros lugares, on-line, menos palavras) (7/12/2026)
      var alternativas = [];
      var palavrasBusca = semAcentos(buscaFeita.texto).split(/[^a-z0-9]+/).filter(Boolean);
      if (!res.length && !sugestao && palavrasBusca.length && !buscaAtual.soTitulo) {
        var soPalavras = buscaFeita.texto.trim();
        var conta = function (mudar) {
          var b2 = copiaBusca(buscaFeita); b2.texto = soPalavras;
          for (var k in mudar) b2[k] = mudar[k];
          return todos.filter(function (c) { return passaBusca(c, b2); }).length;
        };
        if (buscaFeita.cidade) {
          var nUf = buscaFeita.onde && buscaFeita.onde !== "online" ? conta({ cidade: "" }) : 0;
          if (nUf) alternativas.push({ n: nUf, txt: (nUf === 1 ? "1 em outras cidades " : nUf + " em outras cidades ") + noLugar(nomeOpcao(onde).replace(/^Brasil\s*[–-]\s*/, "")), alvo: { texto: soPalavras, cidade: "" } });
          else { var nBr = conta({ cidade: "", onde: "" }); if (nBr) alternativas.push({ n: nBr, txt: (nBr === 1 ? "1 em outro lugar" : nBr + " em outros lugares"), alvo: { texto: soPalavras, cidade: "", onde: "" } }); }
        } else if (buscaFeita.onde && buscaFeita.onde !== "online") {
          var nOutros = conta({ onde: "" });
          if (nOutros) alternativas.push({ n: nOutros, txt: (nOutros === 1 ? "1 em outro estado ou on-line" : nOutros + " em outros estados ou on-line"), alvo: { texto: soPalavras, onde: "" } });
        }
        if (buscaFeita.onde !== "online") {
          var nOn = conta({ cidade: "", onde: "online" });
          if (nOn) alternativas.push({ n: nOn, txt: (nOn === 1 ? "1 on-line" : nOn + " on-line"), alvo: { texto: soPalavras, cidade: "", onde: "online" } });
        }
        if (palavrasBusca.length > 1) {
          var melhorParte = null;
          palavrasBusca.forEach(function (_, i) {
            var parte = palavrasBusca.filter(function (__, j) { return j !== i; }).join(" ");
            var b3 = copiaBusca(buscaFeita); b3.texto = parte;
            var n = base.filter(function (c) { return passaBusca(c, b3); }).length;
            if (n && (!melhorParte || n > melhorParte.n)) melhorParte = { n: n, parte: parte };
          });
          if (melhorParte) alternativas.push({ n: melhorParte.n, txt: (melhorParte.n === 1 ? "1" : melhorParte.n) + " com “" + melhorParte.parte + "”", alvo: { texto: melhorParte.parte } });
        }
      }
      var linhaAlternativas = alternativas.length ? '<li class="vazio">Nenhum curso com ' + (palavrasBusca.length > 1 ? "todas as palavras de " : "") + '“' + esc(texto.value.trim()) +
        '”' + (cidade.value ? " em " + esc(cidade.value) : "") + ". Há " + alternativas.map(function (a) {
          return '<a href="#" class="alternativa-link" data-alvo="' + esc(JSON.stringify(a.alvo)) + '">' + esc(a.txt) + "</a>";
        }).join(alternativas.length > 2 ? ", " : " e ").replace(/, ([^,]*)$/, " e $1") + ".</li>" : "";
      var linhaSugestao = sugestao ? '<li class="vazio sugestao-busca">Nenhum curso com “' + esc(texto.value.trim()) +
        '”. Você quis dizer: <a href="?texto=' + encodeURIComponent(sugestao) + '" class="sugestao-link" data-sugestao="' +
        esc(sugestao) + '">' + esc(sugestao) + '</a>?</li>' : "";
      lista.innerHTML = res.length ? daPagina.map(function (g) { return g.length > 1 ? grupoHtml(g) : cursoHtml(g[0], todos.indexOf(g[0])); }).join("") :
        linhaSugestao || linhaAlternativas || (o && o !== "online"
          ? '<li class="vazio">Não há cursos presenciais ' + esc(noLugar(onde.options[onde.selectedIndex].text.replace(/^Brasil\s*[–-]\s*/, ""))) +
            (cidade.value ? " em " + esc(cidade.value) : "") + (ativos.length ? " com estas escolhas" : "") +
            ' no momento. Os cursos on-line servem em qualquer lugar. <button type="button" class="filtro botao secundario pequeno" data-filtro="onde:online">Ver os cursos on-line</button></li>'
          : '<li class="vazio">Não há cursos com essas opções no momento. Tente escolher menos opções ou "Todo o Brasil" em "Onde você está?". A lista é atualizada todo dia.</li>');

      mostrarPerto(res, buscaAtual);
      mostrarInfoCidade(buscaAtual);
      mostrarEstudoLivre(buscaAtual);

      // «ler mais» só nas descrições que não cabem nas 2 linhas
      lista.querySelectorAll(".descricao.curta").forEach(function (p) {
        if (p.scrollHeight <= p.clientHeight + 2) { p.classList.remove("curta"); return; }
        var b = document.createElement("button");
        b.type = "button"; b.className = "ler-mais"; b.textContent = "ler mais"; b.setAttribute("aria-expanded", "false");
        b.addEventListener("click", function () {
          var aberta = p.classList.toggle("curta") === false;
          b.textContent = aberta ? "ler menos" : "ler mais"; b.setAttribute("aria-expanded", aberta ? "true" : "false");
        });
        p.insertAdjacentElement("afterend", b);
      });
      var q = new URLSearchParams();
      if (escolhidas.length) q.set("quero", escolhidas.join(","));
      if (o) q.set("onde", o);
      if (barreiras.length) q.set("facilita", barreiras.join(","));
      if (marcaEscolhida) q.set("marca", marcaEscolhida);
      if (certificado && certificado.checked) q.set("certificado", "gratuito");
      if (duracao && duracao.value) q.set("duracao", duracao.value);
      var aviso = el("cursos-marca");
      if (aviso) {
        aviso.hidden = !marcaEscolhida && !marcaSumiu;
        aviso.innerHTML = marcaEscolhida ? "Mostrando só os cursos com: <strong>" + esc(textoMarca(marcaEscolhida)) + "</strong> " +
          '<button type="button" class="botao secundario pequeno" id="cursos-marca-limpar">Mostrar todos os cursos</button>' :
          marcaSumiu ? "Nenhum curso tem mais a marca <strong>" + esc(marcaSumiu) + "</strong>, por isso mostramos todos os cursos." : "";
      }
      if (cidade.value) q.set("cidade", cidade.value);
      if (cidade.value && perto50 && perto50.checked) q.set("perto", "50");
      if (texto.value.trim()) q.set("texto", texto.value.trim().slice(0, 60));
      if (texto.value.trim() && textoSoTitulo !== null && texto.value === textoSoTitulo) q.set("em", "titulo");
      if (pagina > 1) q.set("pagina", pagina);
      desenharBuscasSalvas(q.toString());
      // último lugar buscado, só neste aparelho (só o estado e a cidade: nada de temas nem facilidades, porque o celular
      // pode ser da família); a entrada oferece «Ver os cursos de novo» (pedido do responsável, 9/12/2026)
      if (/^BR-[A-Z]{2}$/.test(o)) { try { localStorage.setItem("ultimo-lugar", JSON.stringify({ onde: o, cidade: cidade.value || "" })); } catch (e) {} }
      history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q.toString() : ""));
    }

    function desenharPaginas(n, total) {
      if (total <= 1) { navsPaginas.forEach(function (nav) { nav.hidden = true; nav.innerHTML = ""; }); return; }
      var ini = (pagina - 1) * POR_PAGINA + 1, fim = Math.min(n, pagina * POR_PAGINA);
      var botao = function (i, rotulo, aria) {
        return '<li><button type="button" class="botao secundario pequeno" data-pagina="' + i + '"' +
          (aria ? ' aria-label="' + aria + '"' : "") + ">" + rotulo + "</button></li>";
      };
      var html = '<p class="paginacao-texto">Mostrando ' + mil(ini) + "–" + mil(fim) + " de " + mil(n) + (n === ultimoRes.length ? " cursos" : " resultados") + " (página " + pagina +
        " de " + mil(total) + ")</p><ul>" + (pagina > 1 ? botao(pagina - 1, "‹ Anterior", "Página anterior") : "");
      var anterior = 0;
      for (var i = 1; i <= total; i++) {
        if (i !== 1 && i !== total && Math.abs(i - pagina) > 1) continue;
        if (i - anterior > 1) html += '<li class="reticencias" aria-hidden="true">…</li>';
        html += i === pagina ? '<li><span class="pagina-atual" aria-current="page">' + i + "</span></li>" : botao(i, String(i), "Página " + i);
        anterior = i;
      }
      html += (pagina < total ? botao(pagina + 1, "Próxima ›", "Próxima página") : "") + "</ul>";
      navsPaginas.forEach(function (nav) { nav.hidden = false; nav.innerHTML = html; });
    }
    navsPaginas.forEach(function (nav) { nav.addEventListener("click", function (ev) {
      var b = ev.target.closest("button[data-pagina]");
      if (!b) return;
      pagina = parseInt(b.getAttribute("data-pagina"), 10) || 1;
      manterPagina = true;
      filtrar();
      medir("mudar_pagina", { numero_pagina: pagina });  // "pagina" é o nome da página do site (medir)
      contagem.scrollIntoView({ behavior: "smooth", block: "start" });
    }); });
    // links para um cartão (#curso-…, da página inicial ou de «Terminam em breve»): abrir a página onde ele está
    function irParaCurso(id) {
      var i = -1;
      agrupar(ultimoRes).some(function (g, j) {
        if (g.some(function (c) { return idCartao(c, todos.indexOf(c)) === id; })) { i = j; return true; } return false; });
      if (i < 0) return false;
      var p = Math.floor(i / POR_PAGINA) + 1;
      if (p !== pagina) { pagina = p; manterPagina = true; filtrar(); }
      var alvo = document.getElementById(id);
      // realce suave nas cores do site, que some em 3 s (11/12/2026: a moldura laranja fixa destoava)
      if (alvo) { alvo.scrollIntoView(); alvo.classList.add("destacado"); setTimeout(function () { alvo.classList.remove("destacado"); }, 3000); }
      return true;
    }
    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#curso-"]');
      if (a && irParaCurso(a.getAttribute("href").slice(1))) ev.preventDefault();
    });

    function textoMarca(m) {
      return m === "cert-gratuito" ? "Certificado gratuito" : m === "grat-confirmar" ? "Gratuidade por confirmar" : m.replace(/^(pub|acc):/, "");
    }
    var ulBarreiras = el("cursos-barreiras");
    [].forEach.call(ulBarreiras.querySelectorAll("button"), function (b) {
      b.setAttribute("aria-pressed", barreiras.indexOf(b.getAttribute("data-barreira")) >= 0);
    });
    ulBarreiras.addEventListener("click", function (ev) {
      var b = ev.target.closest("button.opcao");
      if (!b) return;
      var id = b.getAttribute("data-barreira"), i = barreiras.indexOf(id);
      if (i >= 0) barreiras.splice(i, 1); else barreiras.push(id);
      b.setAttribute("aria-pressed", i < 0);
      filtrar();
    });
    cidade.addEventListener("change", filtrar);
    if (perto50) perto50.addEventListener("change", function () {
      manterPagina = false; filtrar();
      if (perto50.checked) medir("filtro", { filtro: "perto50", valor: cidade.value, estado: nomeOpcao(onde) });
    });
    // Medição: o que as pessoas procuram (e não encontram) e que filtros usam
    var ultimaBusca = "";
    function medirBusca(valor, n) {
      adiar("busca", function () {
        var termo = termoSeguro(valor);
        if (termo.length < 2 || termo === ultimaBusca) return;
        ultimaBusca = termo;
        var dados = { termo: termo, resultados: n, estado: onde.value || "todos" };
        medir("busca", dados);
        if (!n) medir("busca_sem_resultado", { termo: termo, estado: onde.value || "todos" });
      }, 1500);
    }
    // a sugestão «Você quis dizer…?»: quando aparece e quando é usada (7/12/2026)
    var ultimaSugestao = "";
    function medirSugestao(valor, sugestao) {
      cancelarAdiado("sugestao");
      if (!sugestao) return;
      adiar("sugestao", function () {
        var termo = termoSeguro(valor);
        if (termo.length < 2 || termo === ultimaSugestao) return;
        ultimaSugestao = termo;
        medir("sugestao_busca", { termo: termo, sugestao: sugestao.slice(0, 40) });
      }, 1500);
    }
    lista.addEventListener("click", function (ev) {
      var b = ev.target.closest("button.perfil-so-combina");
      if (!b) return;
      var caixa = el("perfil-esconder");
      if (!caixa) return;
      medir("perfil_so_combina", {});
      caixa.checked = true;
      caixa.dispatchEvent(new Event("change", { bubbles: true }));
    });
    lista.addEventListener("click", function (ev) {
      var a = ev.target.closest("a.alternativa-link");
      if (!a) return;
      ev.preventDefault();
      var alvo = {};
      try { alvo = JSON.parse(a.getAttribute("data-alvo")); } catch (e) { return; }
      medir("busca_alternativa", { termo: termoSeguro(texto.value), escolha: a.textContent.slice(0, 40) });
      if ("onde" in alvo) { onde.value = alvo.onde; preencherCidades(""); }
      if ("cidade" in alvo) cidade.value = alvo.cidade;
      if ("texto" in alvo) texto.value = alvo.texto;
      filtrar();
    });
    lista.addEventListener("click", function (ev) {
      var a = ev.target.closest("a.sugestao-link");
      if (!a) return;
      ev.preventDefault();
      medir("sugestao_busca_clique", { termo: termoSeguro(texto.value), sugestao: a.getAttribute("data-sugestao").slice(0, 40) });
      texto.value = a.getAttribute("data-sugestao");
      filtrar();
    });
    var ultimaVazia = "";
    function medirListaVazia(n, b) {
      cancelarAdiado("vazia");
      if (n) return;
      adiar("vazia", function () {
        var filtros = [];
        if (b.quero && b.quero.length) filtros.push("tema");
        if (b.facilita && b.facilita.length) filtros.push("facilita");
        if (b.marca) filtros.push("marca");
        if (b.cidade) filtros.push("cidade");
        if (b.certificado) filtros.push("certificado");
        if (b.duracao) filtros.push("duracao");
        if (b.texto) filtros.push("texto");
        if (perto50 && perto50.checked) filtros.push("perto50");
        var chave = (b.onde || "todos") + "|" + filtros.join(",") + "|" + (b.cidade || "");
        if (chave === ultimaVazia) return;
        ultimaVazia = chave;
        medir("lista_vazia", { estado: nomeOpcao(onde), municipio: b.cidade || "", filtros: filtros.join(", ") || "nenhum" });
      }, 1500);
    }
    function nomeOpcao(sel) { var o = sel.options[sel.selectedIndex]; return o ? o.textContent.trim() : sel.value; }
    onde.addEventListener("change", function () { medir("filtro", { filtro: "estado", valor: nomeOpcao(onde) }); });
    cidade.addEventListener("change", function () { if (cidade.value) medir("filtro", { filtro: "cidade", valor: cidade.value, estado: nomeOpcao(onde) }); });
    if (duracao) duracao.addEventListener("change", function () { if (duracao.value) medir("filtro", { filtro: "duracao", valor: duracao.value }); });
    if (certificado) certificado.addEventListener("change", function () { if (certificado.checked) medir("filtro", { filtro: "certificado", valor: "gratuito" }); });
    ulBarreiras.addEventListener("click", function (ev) {
      var b = ev.target.closest("button.opcao");
      if (b && b.getAttribute("aria-pressed") === "true") medir("filtro", { filtro: "facilita", valor: b.getAttribute("data-barreira") });
    });
    var caixaAtivosEv = el("cursos-ativos");
    function tirarPeloBotao(ev) {
      var b = ev.target.closest("button[data-tirar]");
      if (!b) return;
      var partes = b.getAttribute("data-tirar").split(":"), tipo = partes.shift(), valor = partes.join(":");
      medir("tirar_filtro", { filtro: tipo === "quero" ? "tema" : tipo });
      var tirarQuero = function (id) {
        var i = escolhidas.indexOf(id);
        if (i >= 0) escolhidas.splice(i, 1);
        var bt = el("cursos-opcoes").querySelector('[data-id="' + id + '"]');
        if (bt) bt.setAttribute("aria-pressed", "false");
      };
      var tirarFacilita = function (id) {
        var i = barreiras.indexOf(id);
        if (i >= 0) barreiras.splice(i, 1);
        var bt = ulBarreiras.querySelector('[data-barreira="' + id + '"]');
        if (bt) bt.setAttribute("aria-pressed", "false");
      };
      if (tipo === "quero") tirarQuero(valor);
      else if (tipo === "facilita") tirarFacilita(valor);
      else if (tipo === "duracao" && duracao) duracao.value = "";
      else if (tipo === "certificado" && certificado) certificado.checked = false;
      else if (tipo === "onde") { onde.value = ""; preencherCidades(""); }
      else if (tipo === "cidade") cidade.value = "";
      else if (tipo === "perto50" && perto50) perto50.checked = false;
      else if (tipo === "periodo") { periodo = null; calendarioRedesenhar(); }
      else if (tipo === "texto") texto.value = "";
      else if (tipo === "tudo") {
        escolhidas.slice().forEach(tirarQuero);
        barreiras.slice().forEach(tirarFacilita);
        if (duracao) duracao.value = "";
        if (certificado) certificado.checked = false;
        cidade.value = "";
        texto.value = "";
        periodo = null; calendarioRedesenhar();
      }
      filtrar();
    }
    if (caixaAtivosEv) caixaAtivosEv.addEventListener("click", tirarPeloBotao);
    // os atalhos do painel sem resultado tiram o filtro do mesmo jeito (o painel fica aberto, com a nova contagem)
    if (botaoVerLista) botaoVerLista.parentNode.addEventListener("click", function (ev) {
      if (ev.target.closest("#cursos-sem-resultado")) tirarPeloBotao(ev);
    });
    // clicar numa marca do curso (ex.: On-line, Certificado gratuito, Para mulheres) filtra a lista por ela
    lista.addEventListener("click", function (ev) {
      var f = ev.target.closest("button.filtro");
      if (!f) return;
      var partes = f.getAttribute("data-filtro").split(":"), tipo = partes.shift(), valor = partes.join(":");
      // botão «Ver os cursos on-line» de um estado sem cursos presenciais (medir antes de mudar o filtro)
      if (f.classList.contains("botao") && valor === "online") medir("ver_online_sem_presencial", { estado: nomeOpcao(onde) });
      else medir("filtro", { filtro: "marca", valor: tipo === "marca" ? textoMarca(valor) : tipo === "onde" ? (valor === "online" ? "On-line" : "Presencial: " + valor) : valor.slice(0, 80) });
      if (tipo === "onde") { onde.value = valor; preencherCidades(""); }
      else if (tipo === "facilita") {
        if (barreiras.indexOf(valor) < 0) barreiras.push(valor);
        [].forEach.call(ulBarreiras.querySelectorAll("button"), function (b) {
          b.setAttribute("aria-pressed", barreiras.indexOf(b.getAttribute("data-barreira")) >= 0);
        });
      } else if (tipo === "marca" && valor === "cert-gratuito" && certificado) { certificado.checked = true; }
      else if (tipo === "marca") { marcaEscolhida = valor; marcaSumiu = ""; }
      filtrar();
      contagem.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    document.addEventListener("click", function (ev) {
      if (ev.target.id !== "cursos-marca-limpar") return;
      marcaEscolhida = ""; marcaSumiu = ""; filtrar();
    });
    // a caixa «Mudar a busca» fica sempre aberta ao chegar, em qualquer tela (1/12/2026); no celular, a pessoa pode fechá-la.
    // ao imprimir a lista, os detalhes das turmas saem abertos
    window.addEventListener("beforeprint", function () {
      document.querySelectorAll(".turma-detalhes").forEach(function (d) { d.open = true; });
    });
    var caixaFiltros = el("cursos-filtros-caixa");
    if (caixaFiltros && window.matchMedia) {
      var largo = window.matchMedia("(min-width: 64rem)");
      // pedido do responsável (1/12/2026): a caixa vem sempre aberta, também no celular e com escolha no link
      caixaFiltros.open = true;
      var ajustar = function () {
        if (!largo.matches) return;
        caixaFiltros.open = true; caixaFiltros.classList.remove("flutuante"); document.body.classList.remove("tem-orelha");
      };
      if (largo.addEventListener) largo.addEventListener("change", ajustar); else if (largo.addListener) largo.addListener(ajustar);
    }
    botoesOpcoes(el("cursos-opcoes"), site.necessidades, escolhidas, filtrar);
    // Medição (4/12/2026, pedido do responsável): que temas as pessoas escolhem
    el("cursos-opcoes").addEventListener("click", function (ev) {
      var b = ev.target.closest("button.opcao");
      if (b && b.getAttribute("aria-pressed") === "true") medir("filtro", { filtro: "tema", valor: b.textContent.trim().slice(0, 80), estado: nomeOpcao(onde) });
    });
    // ao entrar na busca sem filtros no link, o padrão é «Todo o Brasil» (pedido do responsável, 22/11/2026)
    preencherOnde(onde, site.locais, params.has("onde") ? params.get("onde") : "");
    onde.addEventListener("change", function () { preencherCidades(cidade.value); filtrar(); });
    texto.addEventListener("input", filtrar);
    // mexer num filtro desliga o «Entendemos assim» (a frase já não descreve a busca)
    var formFiltros = el("cursos-filtros");
    if (formFiltros) ["change", "click", "input"].forEach(function (t) {
      formFiltros.addEventListener(t, function (ev) {
        if (!deFrase || (t === "click" && !ev.target.closest("button"))) return;
        deFrase = false; deFraseNao = "";
      }, true);
    });
    if (certificado) certificado.addEventListener("change", filtrar);
    if (duracao) duracao.addEventListener("change", filtrar);

    // cidades do território escolhido em "Onde você está?": a capital primeiro, depois as outras por ordem alfabética
    function preencherCidades(escolhida) {
      var o = onde.value, cidades = {};
      // cursos on-line não têm cidade: o campo Cidade some e deixa de filtrar
      cidade.closest(".campo").hidden = o === "online";
      if (o === "online" || /^regiao-/.test(o)) escolhida = "";
      var antesPA = comPorAbrir; comPorAbrir = true;  // a lista de cidades inclui as que só têm turmas a abrir em breve
      var cursosBase = todosComFuturos.length ? todosComFuturos : todos;
      cursosBase.forEach(function (c) {
        if (c.modalidade === "online") return;
        cidadesDe(c).forEach(function (x) { if (c.local) (estadosDaCidade[x] = estadosDaCidade[x] || {})[c.local] = 1; });
      });
      // Cidade só depois do estado (8/12/2026, pedido do responsável): com «Todo o Brasil» a lista tinha umas 840
      // cidades e juntava as de mesmo nome em estados diferentes. Sem estado, a caixa fica desativada e diz
      // «Escolha antes o estado». Um link ou busca guardada com cidade e sem estado escolhe o estado sozinho
      // quando a cidade só existe num estado; senão a cidade fica de fora.
      // cidade escrita sem acento ou em minúsculas (busca por frase): acha a forma da lista («sao paulo» → «São Paulo»)
      if (escolhida && !estadosDaCidade[escolhida]) {
        var alvoN = semAcentos(escolhida).replace(/[^a-z0-9]+/g, " ").trim();
        Object.keys(estadosDaCidade).some(function (x) {
          if (semAcentos(x).replace(/[^a-z0-9]+/g, " ").trim() === alvoN) { escolhida = x; return true; }
          return false;
        });
      }
      if (!o && escolhida) {
        var ufs = Object.keys(estadosDaCidade[escolhida] || {});
        if (ufs.length === 1 && [].some.call(onde.options, function (op) { return op.value === ufs[0]; })) { onde.value = o = ufs[0]; }
        else escolhida = "";
      }
      cursosBase.forEach(function (c) {
        if (c.modalidade === "online" || (o && o !== "online" && c.local !== o)) return;
        cidadesDe(c).forEach(function (x) { cidades[x] = 1; });
      });
      comPorAbrir = antesPA;
      var semCidade = !o || /^regiao-/.test(o);
      cidade.disabled = semCidade;
      cidade.innerHTML = '<option value="">' + (!semCidade ? "Todas as cidades" : o ? "Escolha um estado para ver as cidades" : "Escolha antes o estado") + "</option>";
      if (semCidade) return;
      // cidade vinda de uma frase sem curso presencial hoje (ex.: Porto Alegre): entra na lista, para valer o «até 50 km»
      // e a sugestão de outros lugares quando não há nada nela (busca por frase, 9/12/2026)
      if (cidadeDaFrase && escolhida === cidadeDaFrase && o === params.get("onde") && !cidades[escolhida]) cidades[escolhida] = 1;
      ordenarCidades(Object.keys(cidades)).forEach(function (x) {
        var op = document.createElement("option"); op.value = x; op.textContent = x;
        if (escolhida === x) op.selected = true;
        cidade.appendChild(op);
      });
    }

    // Entrada da busca (1/12/2026, pedido do responsável): quem abre a busca sem nada escolhido vê os passos e os
    // números (dados/resumo-busca.json, poucos KB); a lista completa só é baixada quando escolhe alguma coisa.
    // Quem chega com uma escolha no link (Google, páginas de cidade, WhatsApp, buscas guardadas) vai direto à lista.
    var dadosProntos = false, aCarregar = false, entrada = el("cursos-entrada");
    var semEscolha = !location.search.replace(/^\?/, "").replace(/(^|&)frase=[01]/, "") && !/^#curso-/.test(hashInicial || "");
    // «Este curso é para mim?» só aparece com a lista (1/12/2026, pedido do responsável): na entrada, a pessoa ainda não viu cursos
    var caixaPerfil = el("perfil");
    // Celular (pedido do responsável, 1/12/2026): com a lista à vista, os filtros saem do caminho e viram uma «orelha»
    // fixa no rodapé da tela («Mudar a busca»); um toque abre a folha de filtros por cima da lista, e «Ver … resultados»
    // fecha-a e leva ao início da lista. Na entrada (sem nada escolhido) os filtros continuam abertos no lugar.
    function flutuarFiltros() {
      if (!caixaFiltros || !window.matchMedia || window.matchMedia("(min-width: 64rem)").matches) return;
      caixaFiltros.classList.add("flutuante"); document.body.classList.add("tem-orelha");
      caixaFiltros.open = false;
    }
    var verLista = el("cursos-ver-lista");
    if (verLista) verLista.addEventListener("click", function () {
      if (verLista.getAttribute("data-vazio") === "1") {  // «Mudar as opções»: volta ao topo dos filtros, painel aberto
        caixaFiltros.scrollTo ? caixaFiltros.scrollTo({ top: 0, behavior: "smooth" }) : (caixaFiltros.scrollTop = 0);
        return;
      }
      caixaFiltros.open = false;
      contagem.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && caixaFiltros && caixaFiltros.classList.contains("flutuante") && caixaFiltros.open) caixaFiltros.open = false;
    });
    // Na entrada não aparece lista nenhuma, então a caixa «Onde você está?» não pode prometer «Todo o Brasil»:
    // mostra «Escolha o estado», como o quadro dos passos, e volta a «Todo o Brasil» quando a lista aparece (8/12/2026)
    function rotuloOnde(texto) { if (onde.options[0] && !onde.options[0].value) onde.options[0].textContent = texto; }
    // caixa da frase no topo dos resultados (pedido do responsável, 9/12/2026: depois da busca, a caixa sumia)
    var fraseTopo = el("frase-topo");
    if (fraseTopo && FRASE_ATIVA) {
      if (deFrase) { try { el("frase-topo-texto").value = sessionStorage.getItem("ultimaFrase") || ""; } catch (e) {} }
      fraseTopo.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var v = el("frase-topo-texto").value.trim();
        if (!v) { if (texto.value) { texto.value = ""; filtrar(); } return; }
        // uma ou duas palavras sem lugar, horário, idade… refinam a lista e mantêm os filtros escolhidos (como fazia a
        // caixa «Buscar por palavra», que saiu da coluna dos filtros a 13/12/2026); o resto é uma frase, como antes
        // (3 palavras ou mais vão para a IA, que não muda)
        carregar("dados/municipios.json").catch(function () { return null; }).then(function (coords) {
          var r = lerFrase(v, site.locais, coords);
          var lugarOuMais = r.onde || r.cidade || r.perto || r.facilita.length || r.certificado ||
            /\b(em|perto|proximo|moro|sou de)\b/.test(semAcentos(v));
          if (v.split(/\s+/).length <= 2 && !lugarOuMais) {
            medir("entrada_busca", { escolha: "palavra", onde: "topo" });
            texto.value = v.slice(0, 60); textoSoTitulo = null;
            filtrar();
            return;
          }
          medir("entrada_busca", { escolha: "frase", onde: "topo" });
          irParaFrase(v, site.locais);
        });
      });
    }
    // no celular, os filtros vêm abertos e são longos: a caixa da frase (entrada e topo dos resultados) sobe para
    // antes deles, senão ninguém a vê (o responsável não achou a caixa no celular, 9/12/2026)
    if (FRASE_ATIVA && window.matchMedia && !window.matchMedia("(min-width: 64rem)").matches) {
      var ladoFiltros = document.querySelector(".cursos-lado");
      if (ladoFiltros) [entrada, fraseTopo].forEach(function (e) { if (e) ladoFiltros.parentNode.insertBefore(e, ladoFiltros); });
    }
    // os filtros só aparecem agora, já abaixo da caixa da busca (ver «cursos-esperando» em cursos.html, 16/12/2026)
    document.documentElement.classList.remove("cursos-esperando");
    function mostrarFraseTopo(sim) { if (fraseTopo && FRASE_ATIVA) fraseTopo.hidden = !sim; }
    var entradaMais = null; // celular: números, data, «Ver todos» e prazos, depois dos filtros (16/12/2026)
    function sairDaEntrada() { mostrarFraseTopo(true); if (entrada) entrada.hidden = true; if (entradaMais) entradaMais.hidden = true; if (caixaFiltros) caixaFiltros.classList.remove("na-entrada"); if (caixaPerfil) caixaPerfil.hidden = false; rotuloOnde(TODO_BRASIL); flutuarFiltros(); }
    // a caixa vem visível no HTML (16/12/2026); com uma escolha no endereço, fica escondida (o cursos.html já a esconde
    // antes do primeiro desenho com a marca «cursos-com-escolha»)
    if (!semEscolha && entrada) entrada.hidden = true;
    if (semEscolha && entrada) {
      entrada.hidden = false;
      mostrarFraseTopo(false);
      rotuloOnde("Escolha o estado");
      if (caixaPerfil) caixaPerfil.hidden = true;
      // no celular, a caixa de filtros já vem aberta na entrada (pedido do responsável, 1/12/2026: evita um clique)
      if (caixaFiltros) { caixaFiltros.open = true; caixaFiltros.classList.remove("flutuante"); document.body.classList.remove("tem-orelha"); }
      // celular (16/12/2026, pedido do responsável): na entrada o botão «Mudar a busca» não faz falta (os filtros já vêm
      // abertos) e fica só para leitores de tela; volta, flutuante, depois da primeira busca (sairDaEntrada)
      if (caixaFiltros) caixaFiltros.classList.add("na-entrada");
      var selEntrada = el("entrada-onde");
      var estadosEntrada = (site.locais || []).filter(function (l) { return /^BR-/.test(l.id); })
        .map(function (l) { return { id: l.id, nome: String(l.rotulo || l.id).replace(/^Brasil\s*[–-]\s*/, "") }; })
        .sort(function (a, b) { return a.nome.localeCompare(b.nome, "pt"); });
      // «Inscrições que terminam em breve» personalizadas (11/12/2026, pedido do responsável): com o estado da pessoa
      // (último lugar buscado neste aparelho ou estado aproximado pelo endereço de internet), os do estado primeiro e depois
      // os on-line; sem estado, só os on-line. Até 5; o bloco some se não houver nenhum.
      var ufPessoa = "", listaTerminam = null;
      // exemplo da frase pela capital do estado da pessoa (16/12/2026, pedido do responsável); frases prontas e conferidas
      // na montagem do site (exemplos_frase em construir_site.py), aqui só se escolhe qual mostrar
      var exemplosFrase = null;
      var mostrarExemplo = function () {
        if (!exemplosFrase) return;
        var ex = (ufPessoa && exemplosFrase[ufPessoa]) || exemplosFrase.geral;
        if (typeof ex !== "string" || !ex) return;
        Array.prototype.forEach.call(document.querySelectorAll(".frase-exemplo"), function (s) { if (s.textContent !== ex) s.textContent = ex; });
      };
      var desenharTerminam = function () {
        mostrarExemplo();
        var caixaT = el("entrada-terminam");
        if (!caixaT || listaTerminam === null) return;
        var doEstado = ufPessoa ? listaTerminam.filter(function (t) { return t[3] === ufPessoa; }) : [];
        var online = listaTerminam.filter(function (t) { return t[3] === "online"; });
        var mostrar = doEstado.concat(online).slice(0, 5);
        var nome = ufPessoa ? (estadosEntrada.filter(function (x) { return x.id === ufPessoa; })[0] || {}).nome : "";
        el("entrada-terminam-titulo").textContent = doEstado.length && nome ? "Inscrições que terminam em breve " + noLugar(nome) + (online.length ? " e on-line" : "")
          : "Inscrições on-line que terminam em breve";
        caixaT.hidden = !mostrar.length;
        el("entrada-terminam-lista").innerHTML = mostrar.map(function (t) {
          return '<li><a href="cursos.html' + (t[3] ? "?onde=" + encodeURIComponent(t[3]) : "") + "#" + esc(t[4]) + '">' + esc(t[0]) + "</a>" +
            '<span class="meta">' + (t[1] ? esc(t[1]) + ". " : "") + "Inscrições até " + esc(dataBonita(t[2])) + "</span></li>";
        }).join("");
      };
      var desenharEntrada = function (r) {
        if (r) marcarAtualizacao(r.atualizado);
        // depois da meia-noite, os números do dia de hoje (r.dias, calculados na montagem para os próximos dias): assim
        // batem com a busca e a página Números, que contam no navegador (14/12/2026, pedido do responsável)
        if (r && r.dias && r.dias[hojeIso()]) { var doDia = r.dias[hojeIso()]; r = Object.assign({}, r, doDia); }
        var pe = (r && r.por_estado) || {};
        selEntrada.innerHTML = '<option value="">Escolha o estado</option>' + estadosEntrada.map(function (e) {
          var n = pe[e.id];
          return '<option value="' + esc(e.id) + '">' + esc(e.nome) + (n ? " (" + n.toLocaleString("pt-BR") + (n === 1 ? " curso presencial)" : " cursos presenciais)") : "") + "</option>";
        }).join("");
        if (r && r.cursos) {
          // nas mesmas unidades da página Números: oportunidades (turmas abertas), em N cursos e oficinas (9/12/2026)
          el("entrada-numeros").innerHTML = r.oportunidades ? "<strong>" + r.oportunidades.toLocaleString("pt-BR") + " oportunidades gratuitas</strong> com inscrições abertas, em " +
            r.cursos.toLocaleString("pt-BR") + " cursos e oficinas: " + r.oportunidades_presenciais.toLocaleString("pt-BR") + " presenciais, em " +
            r.cidades.toLocaleString("pt-BR") + " cidades, e " + r.oportunidades_online.toLocaleString("pt-BR") + " on-line" +
            (r.online_brasil && r.online_brasil < r.oportunidades_online ? ", " + r.online_brasil.toLocaleString("pt-BR") + " deles para todo o Brasil" : "") + ". " +
            r.oportunidades_certificado.toLocaleString("pt-BR") + " oportunidades dão certificado gratuito."
            : "<strong>" + r.cursos.toLocaleString("pt-BR") + " cursos e oficinas gratuitos</strong> com inscrições abertas: " +
            r.presenciais.toLocaleString("pt-BR") + " presenciais, com turmas em " + r.cidades.toLocaleString("pt-BR") + " cidades, e " +
            r.online.toLocaleString("pt-BR") + " on-line. " + r.certificado_gratuito.toLocaleString("pt-BR") + " deles dão certificado gratuito.";
        }
        // «Inscrições que terminam em breve» (antes na página inicial antiga; 1/12/2026): [título, lugar, prazo, onde, âncora]
        exemplosFrase = (r && r.exemplos) || null;
        listaTerminam = ((r && r.terminam) || []).filter(function (t) { var n = diasAte(t[2]); return n !== null && n >= 0; });
        desenharTerminam();
      };
      // atalho de lugar na entrada (9/12/2026): o último lugar buscado neste aparelho; se não houver, o estado aproximado
      // pelo endereço de internet (o servidor da busca devolve só a sigla, sem guardar nada). Sempre uma sugestão, nunca um filtro.
      var caixaLugar = el("entrada-lugar");
      if (caixaLugar) {
        var doLugar = function (n) { return noLugar(n).replace(/^no /, "do ").replace(/^na /, "da ").replace(/^em /, "de "); };
        var nomeUF = function (id) { var e = estadosEntrada.filter(function (x) { return x.id === id; })[0]; return e ? e.nome : ""; };
        var mostrarLugar = function (html, escolha, uf) {
          caixaLugar.innerHTML = html; caixaLugar.hidden = false;
          var a = caixaLugar.querySelector("a");
          if (a) a.addEventListener("click", function (ev) { medirLink(ev, a, "entrada_busca", { escolha: escolha, estado: uf }); });
          var esq = el("entrada-esquecer");
          if (esq) esq.addEventListener("click", function () {
            try { localStorage.removeItem("ultimo-lugar"); } catch (e) {}
            caixaLugar.hidden = true; caixaLugar.innerHTML = "";
            ufPessoa = ""; desenharTerminam();
          });
        };
        var ultimo = null;
        try { ultimo = JSON.parse(localStorage.getItem("ultimo-lugar") || "null"); } catch (e) { ultimo = null; }
        if (ultimo && typeof ultimo.onde === "string" && nomeUF(ultimo.onde)) {
          ufPessoa = ultimo.onde; desenharTerminam();
          var cid = typeof ultimo.cidade === "string" ? ultimo.cidade.slice(0, 60) : "";
          var lugar = cid ? "em " + cid + " (" + ultimo.onde.slice(3) + ")" : noLugar(nomeUF(ultimo.onde));
          mostrarLugar("Da última vez, você buscou " + esc(lugar.slice(0, 3)) + "<strong>" + esc(lugar.slice(3)) + "</strong>. " +
            '<a class="botao secundario pequeno" href="cursos.html?onde=' + encodeURIComponent(ultimo.onde) + (cid ? "&cidade=" + encodeURIComponent(cid) : "") + '">' +
            "Ver os cursos " + esc(cid ? "de " + cid : doLugar(nomeUF(ultimo.onde))) + "</a> " +
            '<button type="button" class="filtro-limpar" id="entrada-esquecer">Esquecer este lugar</button>', "ultimo_lugar", ultimo.onde);
        } else if (BUSCA_IA_URL && window.fetch) {
          var controleLugar = window.AbortController ? new AbortController() : null;
          var prazoLugar = setTimeout(function () { if (controleLugar) controleLugar.abort(); }, 3000);
          fetch(BUSCA_IA_URL + "/onde", { signal: controleLugar ? controleLugar.signal : undefined })
            .then(function (resp) { clearTimeout(prazoLugar); return resp.ok ? resp.json() : null; })
            .then(function (d) {
              var uf = d && /^[A-Z]{2}$/.test(d.uf || "") ? "BR-" + d.uf : "";
              if (uf && nomeUF(uf)) { ufPessoa = uf; desenharTerminam(); }
              if (!uf || !nomeUF(uf) || entrada.hidden) return;
              var no = noLugar(nomeUF(uf));
              mostrarLugar("Parece que você está " + esc(no.slice(0, 3)) + "<strong>" + esc(no.slice(3)) + "</strong>. " +
                '<a class="botao secundario pequeno" href="cursos.html?onde=' + encodeURIComponent(uf) + '">Ver os cursos ' + esc(doLugar(nomeUF(uf))) + "</a>" +
                '<span class="discreto"> Não é aqui? Escolha nos filtros.</span>', "sugestao_local", uf);
            })
            .catch(function () { clearTimeout(prazoLugar); });
        }
      }
      // buscas salvas neste aparelho: na entrada só os links (os cursos novos de cada uma aparecem ao abrir a busca)
      var caixaB = el("entrada-buscas");
      var desenharBuscasEntrada = function () { var h = buscasSalvasHtml(null, ""); caixaB.innerHTML = h; caixaB.hidden = !h; };
      if (caixaB) {
        desenharBuscasEntrada();
        caixaB.addEventListener("click", function (ev) {
          var i = ev.target.getAttribute("data-remover-busca");
          if (i !== null) { var l = lerBuscas(); l.splice(+i, 1); gravarBuscas(l); desenharBuscasEntrada(); }
        });
      }
      desenharEntrada(null);
      carregar("dados/resumo-busca.json").then(desenharEntrada).catch(function () {});
      selEntrada.addEventListener("change", function () {
        if (!selEntrada.value) return;
        onde.value = selEntrada.value;
        medir("entrada_busca", { escolha: "estado", estado: selEntrada.value });
        sairDaEntrada(); carregarCursos();
      });
      el("entrada-online").addEventListener("click", function () {
        onde.value = "online"; medir("entrada_busca", { escolha: "online" }); sairDaEntrada(); carregarCursos();
      });
      el("entrada-tudo").addEventListener("click", function () { medir("entrada_busca", { escolha: "tudo" }); sairDaEntrada(); carregarCursos(); });
      var formFrase = el("entrada-frase");
      // ?frase=0: a entrada antiga (passos numerados, sem a caixa da frase); o HTML vem já com a da frase (16/12/2026)
      if (formFrase && !FRASE_ATIVA) {
        formFrase.hidden = true;
        if (el("entrada-guia")) el("entrada-guia").hidden = true;
        var passosAntigos = entrada.querySelector(".entrada-passos");
        if (passosAntigos) passosAntigos.hidden = false;
      }
      if (formFrase && FRASE_ATIVA) {
        formFrase.hidden = false;
        // com a frase, a entrada fica: frase que orienta, caixa da frase, números do dia, «Ver todos» e os prazos;
        // os passos numerados saem (o estado e os temas continuam nos filtros) — pedido do responsável, 9/12/2026
        if (el("entrada-guia")) el("entrada-guia").hidden = false;
        var passos = entrada.querySelector(".entrada-passos");
        if (passos) passos.hidden = true;
        var numerosEntrada = el("entrada-numeros");
        if (numerosEntrada) { numerosEntrada.classList.add("entrada-numeros-baixo"); var depoisDe = el("entrada-lugar") || formFrase; depoisDe.parentNode.insertBefore(numerosEntrada, depoisDe.nextSibling); }
        // celular (16/12/2026, pedido do responsável): no quadro ficam só a frase e o atalho do lugar; os filtros («Mudar a
        // busca») vêm logo a seguir, e os números do dia, a data, «Ver todos os cursos do país» e os prazos descem para
        // depois deles. Tudo antes de a página ser desenhada (os filtros ainda esperam, ver «cursos-esperando»).
        if (window.matchMedia && !window.matchMedia("(min-width: 64rem)").matches) {
          var ladoMais = document.querySelector(".cursos-lado");
          if (ladoMais) {
            entradaMais = document.createElement("section");
            entradaMais.className = "entrada-busca entrada-mais";
            entradaMais.id = "entrada-mais";
            entradaMais.setAttribute("aria-label", "Números do dia e inscrições que terminam em breve");
            [numerosEntrada, entrada.querySelector(".entrada-data"), el("entrada-tudo") && el("entrada-tudo").parentNode, el("entrada-buscas"), el("entrada-terminam")]
              .forEach(function (n) { if (n) entradaMais.appendChild(n); });
            ladoMais.parentNode.insertBefore(entradaMais, ladoMais.nextSibling);
          }
        }
        formFrase.addEventListener("submit", function (ev) {
          ev.preventDefault();
          medir("entrada_busca", { escolha: "frase" });
          irParaFrase(el("entrada-frase-texto").value, site.locais);
        });
      }
      lista.innerHTML = "";
    } else {
      carregarCursos();
    }

    function carregarCursos() {
    if (dadosProntos || aCarregar) return;
    aCarregar = true;
    sairDaEntrada();
    lista.innerHTML = '<li class="discreto">Carregando os cursos…</li>';
    Promise.all([carregar("dados/cursos-web.json"), carregar("dados/guias.json").catch(function () { return { guias: [] }; })]).then(function (r) {
      dadosProntos = true;
      marcarAtualizacao(r[0].atualizado);
      todos = semFuturos(r[0].cursos);
      todosComFuturos = r[0].cursos || [];
      estudoLivre = r[0].estudo_livre || [];
      // link com uma marca que nenhum curso tem mais (ex.: todas as gratuidades já confirmadas): mostrar todos e dizer porquê
      if (marcaEscolhida && !todos.some(function (c) { return marcasDe(c).indexOf(marcaEscolhida) >= 0; })) {
        marcaSumiu = textoMarca(marcaEscolhida); marcaEscolhida = "";
      }
      (r[1].guias || []).forEach(function (g) { guiasPorId[g.id] = g; });
      var salvas = lerBuscas();
      salvas.forEach(function (b) {
        if (buscaAoAbrir && chaveBusca(b.q) === buscaAoAbrir) {
          // Medição (19/12/2026, pedido do responsável): a pessoa voltou a uma busca salva? Quantos cursos novos achou e
          // quantos dias depois da visita anterior. Sem dados pessoais: só números e o estado da busca.
          var dias = b.visto ? Math.round((new Date(hojeIso()) - new Date(b.visto.slice(0, 10))) / 86400000) : -1;
          medir("abrir_busca_salva", { cursos_novos: novosNaBusca(todos, b), dias_desde: dias,
                                       estado: new URLSearchParams(b.q).get("onde") || "todos" });
          novosDesde = b.visto || ""; b.visto = hojeIso();
        }
      });
      if (novosDesde !== null) gravarBuscas(salvas);
      esconderSemCursos(el("cursos-opcoes"), "data-id", escolhidas, necessidadeTemCurso(todos));
      esconderSemCursos(ulBarreiras, "data-barreira", barreiras, function (id) {
        return todos.some(function (c) { return passaBarreira(c, id); });
      });
      preencherCidades(params.get("cidade") || "");
      filtrar();
      // vindo da página inicial (#curso-…): ir ao cartão desse curso
      if (hashInicial && /^#curso-/.test(hashInicial)) irParaCurso(hashInicial.slice(1));
    }).catch(function () {
      lista.innerHTML = '<li class="vazio">Não foi possível carregar os cursos. Atualize a página daqui a pouco.</li>';
      aCarregar = false;
    });
    }
  }

  // ------------------------------------------------------------ Notícias
  function noticias(site) {
    var tema = el("noticias-tema");
    var caixa = el("noticias-lista");
    var dados = { dias: [] };
    var html = '<option value="">Todos os temas</option>';
    Object.keys(site.temas).forEach(function (k) {
      html += '<option value="' + esc(k) + '">' + esc(site.temas[k]) + "</option>";
    });
    tema.innerHTML = html;

    function mostrar() {
      var t = tema.value;
      var partes = [];
      dados.dias.forEach(function (dia) {
        var itens = dia.itens.filter(function (n) { return !t || n.tema === t; });
        if (!itens.length) return;
        partes.push('<h2 class="dia">' + esc(dataBonita(dia.data)) + '</h2><ul class="lista">' +
          itens.map(function (n) { return noticiaHtml(n, false); }).join("") + "</ul>");
      });
      caixa.innerHTML = partes.length ? partes.join("") :
        '<p class="vazio">Ainda não há notícias com esse tema. Escolha "Todos os temas".</p>';
    }
    tema.addEventListener("change", mostrar);
    carregar("dados/noticias.json").then(function (d) { dados = d; mostrar(); })
      .catch(function () { caixa.innerHTML = '<p class="vazio">As primeiras notícias aparecem aqui em breve.</p>'; });
  }

  // ------------------------------------------------------------ Antes de se inscrever (era «Antes de começar» até 9/12/2026)
  function antes() {
    var caixa = el("guias-lista"), indice = el("guias-indice");
    carregar("dados/guias.json").then(function (d) {
      var g = d.guias || [];
      if (!g.length) { caixa.innerHTML = '<p class="vazio">Os guias aparecem aqui em breve.</p>'; return; }
      indice.innerHTML = g.map(function (x) { return '<li><a href="#' + esc(x.id) + '">' + esc(x.titulo) + "</a></li>"; }).join("");
      caixa.innerHTML = g.map(function (x) {
        var info = [];
        if (x.custo) info.push("<li><strong>Quanto custa:</strong> " + esc(x.custo) + "</li>");
        if (x.tempo) info.push("<li><strong>Quanto tempo leva:</strong> " + esc(x.tempo) + "</li>");
        if (x.onde) info.push("<li><strong>Onde fazer:</strong> " + esc(x.onde) + "</li>");
        return '<section class="guia" id="' + esc(x.id) + '"><h2>' + esc(x.titulo) + "</h2>" +
          (x.para_que ? "<p>" + esc(x.para_que) + "</p>" : "") +
          "<ol>" + x.passos.map(function (p) { return "<li>" + esc(p) + "</li>"; }).join("") + "</ol>" +
          (info.length ? '<ul class="guia-info">' + info.join("") + "</ul>" : "") +
          // link da fonte como botão grande (pedido do responsável, 1/12/2026)
          (x.fonte ? '<p class="guia-fonte"><a class="botao" href="' + esc(x.fonte) + '" rel="noopener">Abrir a página oficial</a></p>' : "") +
          (x.verificado_em ? '<p class="verificado">Conferido em ' + esc(dataBonita(x.verificado_em)) + " na página oficial.</p>" : "") +
          "</section>";
      }).join("");
      if (location.hash) { var alvo = document.querySelector(location.hash); if (alvo) alvo.scrollIntoView(); }
    }).catch(function () { caixa.innerHTML = '<p class="vazio">Os guias aparecem aqui em breve.</p>'; });
  }

  // ------------------------------------------------------------ Para quem encaminha
  function encaminhar(site) {
    var params = new URLSearchParams(location.search);
    var estado = el("kit-estado"), cidade = el("kit-cidade"), comOnline = el("kit-online"), lista = el("kit-lista");
    var soCertificado = el("kit-certificado");
    var acoes = el("kit-acoes"), copiado = el("kit-copiado"), palavra = el("kit-palavra"), avisoPaginas = el("kit-paginas");
    var todos = [], guias = {}, atualizado = "";
    var TURNO = { "Manhã": "de manhã", "Tarde": "à tarde", "Noite": "à noite" };
    var base = (site.url_site || (location.origin + location.pathname.replace(/[^/]*$/, ""))).replace(/\/?$/, "/");

    function cidadesBrutas(c) {
      if ((c.turmas || []).length) return turmasAtuais(c).map(function (t) { return t.cidade; }).filter(Boolean);
      return [c.cidade].concat((c.onde_inscrever || []).map(function (u) { return u.municipio; })).filter(Boolean);
    }
    function cidadesDe(c) { return separarCidades(cidadesBrutas(c)); }
    function turmasDaCidade(c) {
      return turmasAtuais(c).filter(function (t) { return t.cidade === cidade.value; });
    }
    function dataCurta(iso) { var p = (iso || "").slice(0, 10).split("-"); return p.length === 3 ? p[2] + "/" + p[1] : ""; }
    // palavra-chave (pedido do responsável, 8/12/2026: listas com centenas de cursos): a mesma regra de «achar» da
    // busca principal (M26, camada 1: palavra inteira, sem acentos, plural e siglas NR); só filtra, não reordena
    function palavraLida() { return palavra.value.trim().slice(0, 60); }
    function selecionados() {
      var cid = cidade.value, termo = semAcentos(palavraLida());
      if (!cid) return [];
      return todos.filter(function (c) {
        if (c.situacao !== "Aberto" || c.em_revisao) return false;
        if (!bateBusca(semAcentos([c.titulo, c.descricao, c.entidade].join(" ")), termo)) return false;
        // «Com certificado gratuito» (19/12/2026): a mesma regra do filtro da busca principal (passaBusca)
        if (soCertificado.checked && c.certificado !== "gratuito") return false;
        if (c.modalidade === "online") return comOnline.checked;
        return cidadesDe(c).indexOf(cid) >= 0 || (valeNoEstado(cidadesBrutas(c)) && !!(ufDaCidade[cid] || {})[c.local]);
      }).sort(function (a, b) { return (a.modalidade === "online") - (b.modalidade === "online"); });
    }
    function unidadesDaCidade(c) {
      var u = (c.onde_inscrever || []).filter(function (x) { return x.municipio === cidade.value; });
      return u.length ? u : (c.onde_inscrever || []);
    }
    // o turno está guardado por curso; se o curso tem várias unidades e vários turnos, não se sabe qual é o desta cidade
    function varia(c) { return (c.onde_inscrever || []).length > 1 && (c.turnos || []).length > 1; }
    function turnoSeguro(c) {
      return varia(c) ? "" : (c.turnos || []).map(function (t) { return TURNO[t]; }).filter(Boolean).join(" ou ");
    }
    function quemPode(c) {
      var l = [];
      if (c.idade_minima && c.idade_maxima) l.push("de " + c.idade_minima + " a " + c.idade_maxima + " anos");
      else if (c.idade_minima) l.push(c.idade_minima + " anos ou mais");
      else if (c.idade_maxima) l.push("até " + c.idade_maxima + " anos");
      if (c.escolaridade && c.escolaridade !== "Nenhuma") l.push(c.escolaridade.toLowerCase());
      if (c.renda) { var rs = simples(c.renda); l.push(rs.charAt(0).toLowerCase() + rs.slice(1)); }
      return l.join("; ");
    }
    function fichaHtml(c, i) {
      var linhas = [];
      var tc = turmasDaCidade(c);
      if (tc.length) {
        return '<li class="ficha" data-i="' + i + '"><h2>' + esc(c.titulo) + '</h2>' +
          (c.entidade ? '<p class="entidade">' + esc(c.entidade) + "</p>" : "") +
          descricaoHtml(c) +
          '<ul class="turmas-ficha">' + tc.map(function (t) { return turmaHtml(t, false).replace("<li>", "<li>Turma: "); }).join("") + "</ul>" +
          '<p class="ficha-rodape">Inscrição: ' + tc.map(function (t) { var n = notaSimples(t.destino, true); return esc(t.link) + (n ? " (" + esc(n) + ")" : ""); }).join("<br>") + "<br>" +
          "Confirme na unidade antes de ir. Lista de " + esc(atualizado) + ".</p>" +
          '<button type="button" class="botao secundario so-ecra" data-ficha="' + i + '">Imprimir só esta ficha</button></li>';
      }
      unidadesDaCidade(c).forEach(function (u) {
        var m = [u.morada, u.bairro, u.municipio].filter(Boolean).join(", ");
        linhas.push("<li><strong>Onde:</strong> " + esc(u.nome) + (m ? ", " + esc(m) : "") + (u.horario ? ". " + esc(u.horario) : "") +
          (u.telefone ? ". Telefone " + esc(u.telefone) : "") + "</li>");
      });
      if (c.modalidade === "online") linhas.push("<li><strong>Onde:</strong> pela internet</li>");
      var quando = [c.inicio ? "aulas começam em " + dataCurta(c.inicio) : "", turnoSeguro(c)].filter(Boolean).join(", ");
      if (quando) linhas.push("<li><strong>Quando:</strong> " + esc(quando) + "</li>");
      else if (varia(c)) linhas.push("<li><strong>Quando:</strong> o horário muda de unidade para unidade: confirme na unidade</li>");
      if (c.inscricoes_ate) linhas.push("<li><strong>Inscrições até:</strong> " + esc(dataCurta(c.inscricoes_ate)) + "</li>");
      var qp = quemPode(c); if (qp) linhas.push("<li><strong>Quem pode:</strong> " + esc(qp) + "</li>");
      if (c.exclusivo_para) linhas.push("<li><strong>Atenção:</strong> " + esc(c.exclusivo_para) + "</li>");
      if (c.gratuidade_comprovada === false) linhas.push("<li><strong>Atenção:</strong> " + GRATUIDADE_AVISO + "</li>");
      (c.etiquetas || []).forEach(function (e) { linhas.push("<li><strong>Vagas:</strong> " + esc(e.texto) + "</li>"); });
      if ((c.acessibilidade || []).length) linhas.push("<li><strong>Acessibilidade:</strong> " + esc(c.acessibilidade.map(function (e) { return e.texto; }).join(", ")) + "</li>");
      var levar = [c.documentos].concat(unidadesDaCidade(c).map(function (u) { return u.o_que_levar; })).filter(Boolean);
      if (levar.length) linhas.push("<li><strong>Levar:</strong> " + esc(levar[0].replace(/\.$/, "")) + "</li>");
      var g = (c.antes || []).map(function (id) { return guias[id]; }).filter(Boolean);
      if (g.length) linhas.push("<li><strong>Antes:</strong> " + g.map(function (x) { return esc(x.titulo); }).join(", ") + " (veja " + esc(base) + "antes.html)</li>");
      return '<li class="ficha" data-i="' + i + '"><h2>' + esc(c.titulo) + '</h2>' +
        (c.entidade ? '<p class="entidade">' + esc(c.entidade) + "</p>" : "") +
        descricaoHtml(c) + "<ul>" + linhas.join("") + "</ul>" +
        '<p class="ficha-rodape">Mais informações: ' + esc(c.url) + (notaSimples(c.destino, false) ? " (" + esc(notaSimples(c.destino, false)) + ")" : "") + "<br>" +
        (c.modalidade === "online" ? "Confirme na página do curso antes de começar." : "Confirme na unidade antes de ir.") +
        " Lista de " + esc(atualizado) + ".</p>" +
        '<button type="button" class="botao secundario so-ecra" data-ficha="' + i + '">Imprimir só esta ficha</button></li>';
    }
    function mostrar() {
      var sel = selecionados();
      acoes.hidden = !sel.length;
      if (!cidade.value) { lista.innerHTML = ""; return; }
      var pl = palavraLida();
      lista.innerHTML = sel.length ?
        '<p class="kit-titulo">Cursos e oficinas gratuitos com inscrições abertas: ' + esc(cidade.value) + (comOnline.checked ? " e on-line" : "") +
        (soCertificado.checked ? ", com certificado gratuito" : "") +
        (pl ? ", com a palavra «" + esc(pl) + "»" : "") +
        ". Lista de " + esc(atualizado) + ".</p><ul class=\"fichas\">" + sel.map(function (c) { return fichaHtml(c, todos.indexOf(c)); }).join("") + "</ul>" :
        (pl ? '<p class="vazio">Nenhum curso com a palavra «' + esc(pl) + '» para ' + esc(cidade.value) + '. Tente outra palavra ou deixe o campo vazio para ver todos.</p>' :
        soCertificado.checked ? '<p class="vazio">Neste momento não há cursos confirmados com certificado gratuito para ' + esc(cidade.value) + '. Desmarque "Com certificado gratuito" ou marque "Incluir cursos on-line".</p>' :
        '<p class="vazio">Neste momento não há cursos confirmados para ' + esc(cidade.value) + '. Marque "Incluir cursos on-line" ou volte daqui a alguns dias.</p>');
      avisarPaginas(sel.length);
      var q = new URLSearchParams(); if (estado.value) q.set("estado", estado.value); q.set("cidade", cidade.value); if (comOnline.checked) q.set("online", "sim");
      if (soCertificado.checked) q.set("certificado", "gratuito");
      if (pl) q.set("texto", pl);
      history.replaceState(null, "", location.pathname + "?" + q.toString());
    }
    // aviso ao lado de «Imprimir ou salvar em PDF» quando a lista passa de 3 folhas (pedido do responsável, 8/12/2026).
    // Estimativa pela altura das fichas na tela, corrigida para a largura de uma folha A4 com margens (≈ 718 px de largura);
    // os botões «Imprimir só esta ficha» não saem na impressão e não contam.
    function avisarPaginas(n) {
      var fichas = lista.querySelector(".fichas");
      if (!n || !fichas) { avisoPaginas.hidden = true; return; }
      var botoes = 0;
      fichas.querySelectorAll(".so-ecra").forEach(function (b) { botoes += b.offsetHeight; });
      var alto = Math.max(0, fichas.offsetHeight - botoes) * Math.max(0.6, Math.min(2, fichas.offsetWidth / 718));
      var folhas = Math.ceil(alto / 950);  // 950 e não 1047: calibrado com PDFs reais (8/12/2026), que dão um pouco mais de folhas
      if (folhas > 3) {
        avisoPaginas.textContent = "Esta lista tem " + mil(n) + (n === 1 ? " curso" : " cursos") + " e dá cerca de " + folhas +
          " páginas. Para imprimir menos, escreva uma palavra-chave acima (ex.: costura, informática).";
        avisoPaginas.hidden = false;
      } else avisoPaginas.hidden = true;
    }
    function textoWhatsapp() {
      var sel = selecionados();
      var l = ["📚 *Cursos e oficinas gratuitos em " + cidade.value + "*" + (soCertificado.checked ? " com certificado gratuito" : "") + (palavraLida() ? " com a palavra «" + palavraLida() + "»" : "") + " (lista de " + atualizado + ")", ""];
      sel.forEach(function (c) {
        l.push("✅ *" + c.titulo + "*");
        var tc = turmasDaCidade(c);
        if (tc.length) {
          tc.forEach(function (t) {
            l.push([t.unidade, t.inicio ? "de " + dataCurta(t.inicio) + (t.fim ? " a " + dataCurta(t.fim) : "") : "", t.horario]
              .filter(Boolean).join(" · "));
            if (t.prazo) l.push("Inscrições até " + dataCurta(t.prazo));
            l.push(t.link);
            if (notaSimples(t.destino, true)) l.push(notaSimples(t.destino, true));
          });
          l.push("");
          return;
        }
        var u = unidadesDaCidade(c)[0];
        var det = [c.modalidade === "online" ? "On-line" : (u ? u.nome + (u.morada ? ", " + u.morada : "") : c.cidade),
                   c.inicio ? "aulas começam em " + dataCurta(c.inicio) : "",
                   turnoSeguro(c)].filter(Boolean).join(" · ");
        l.push(det);
        if (c.documentos) l.push("Levar: " + c.documentos.replace(/\.$/, ""));
        l.push(c.url);
        if (notaSimples(c.destino, false)) l.push(notaSimples(c.destino, false));
        l.push("");
      });
      l.push("Veja todos e se pode se inscrever: " + base + "cursos.html?cidade=" + encodeURIComponent(cidade.value) +
        (soCertificado.checked ? "&certificado=gratuito" : "") +
        (palavraLida() ? "&texto=" + encodeURIComponent(palavraLida()) : "") + "&de=zap");
      l.push("Confirme na unidade ou na página do curso antes de ir.");
      return l.join("\n");
    }
    function copiar(t, msg) {
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { copiado.textContent = msg; })
        .catch(function () { window.prompt("Copie o texto:", t); });
    }
    // Google Analytics: um evento por clique nos botões, com o município e o estado (como na busca principal; 25/11/2026)
    var ufDaCidade = {}, nomeLocal = {};
    (site.locais || []).forEach(function (l) { nomeLocal[l.id] = String(l.rotulo || "").replace(/^Brasil\s*[–-]\s*/, ""); });
    function estadoDe(cid) {
      if (estado.value) return nomeLocal[estado.value] || estado.value;
      return Object.keys(ufDaCidade[cid] || {}).map(function (id) { return nomeLocal[id] || id; }).join(" / ");
    }
    // municípios só do estado escolhido (pedido do responsável, 25/11/2026)
    var todasCidades = [];
    function preencherCidades(valor) {
      var doEstado = estado.value ? todasCidades.filter(function (x) { return (ufDaCidade[x] || {})[estado.value]; }) : [];
      cidade.innerHTML = '<option value="">' + (estado.value ? "Escolha a cidade" : "Escolha antes o estado") + "</option>" +
        doEstado.map(function (x) { return '<option value="' + esc(x) + '"' + (x === valor ? " selected" : "") + ">" + esc(x) + "</option>"; }).join("");
      cidade.disabled = !estado.value;
    }
    estado.addEventListener("change", function () {
      preencherCidades(""); mostrar();
      if (estado.value) history.replaceState(null, "", location.pathname + "?estado=" + encodeURIComponent(estado.value));
      else history.replaceState(null, "", location.pathname);
    });
    function medirBotao(botao, extra) {
      var d = { botao: botao, municipio: cidade.value || "(nenhum)", estado: estadoDe(cidade.value) || "(nenhum)",
                com_online: comOnline.checked ? "sim" : "nao", certificado: soCertificado.checked ? "gratuito" : "todos" };
      Object.keys(extra || {}).forEach(function (k) { d[k] = extra[k]; });
      medir("encaminhar_botao", d);
      // meta «Indicar cursos» no Analytics (pedido do responsável, 10/12/2026): os 4 botões desta página contam
      medir("indicar_cursos", { botao: botao, municipio: d.municipio, estado: d.estado });
    }
    el("kit-imprimir").addEventListener("click", function () { medirBotao("imprimir_lista"); window.print(); });
    el("kit-whatsapp").addEventListener("click", function () { medirBotao("copiar_texto_whatsapp"); copiar(textoWhatsapp(), "Texto copiado. Cole no WhatsApp."); });
    el("kit-link").addEventListener("click", function () {
      medirBotao("copiar_link_lista");
      copiar(location.href + (location.search ? "&" : "?") + "de=link", "Link copiado.");  // «de=link»: conta quem abre o link partilhado
    });
    lista.addEventListener("click", function (ev) {
      var b = ev.target.closest("button[data-ficha]"); if (!b) return;
      var f = b.closest(".ficha"), hf = f.querySelector("h2, h3");
      medirBotao("imprimir_ficha", { curso: hf ? hf.textContent.trim().slice(0, 100) : "" }); f.classList.add("imprimir-esta"); document.body.classList.add("so-uma-ficha");
      window.print();
      setTimeout(function () { f.classList.remove("imprimir-esta"); document.body.classList.remove("so-uma-ficha"); }, 500);
    });
    cidade.addEventListener("change", mostrar);
    comOnline.addEventListener("change", mostrar);
    soCertificado.addEventListener("change", function () { mostrar(); medirLista(soCertificado.checked ? "com_certificado" : "sem_certificado"); });
    // Medição da página (4/12/2026, prioridade do responsável): que municípios pedem listas, quantos cursos têm, onde não há nada
    function medirLista(motivo) {
      if (!cidade.value) return;
      var sel = selecionados(), pres = sel.filter(function (c) { return c.modalidade !== "online"; }).length;
      var d = { municipio: cidade.value, cidade: cidade.value, estado: estadoDe(cidade.value), com_online: comOnline.checked ? "sim" : "nao",
                certificado: soCertificado.checked ? "gratuito" : "todos", cursos: sel.length, presenciais: pres, motivo: motivo, palavra: palavraLida() || "(nenhuma)" };
      medir("montar_lista", d);
      if (!sel.length) medir("encaminhar_lista_vazia", d);
      else if (!pres) medir("encaminhar_sem_presencial", d);
    }
    cidade.addEventListener("change", function () { medirLista("municipio"); });
    comOnline.addEventListener("change", function () { medirLista(comOnline.checked ? "com_online" : "sem_online"); });
    var esperaPalavra = null;
    palavra.addEventListener("input", function () { clearTimeout(esperaPalavra); esperaPalavra = setTimeout(mostrar, 300); });
    palavra.addEventListener("change", function () { mostrar(); medirLista("palavra"); });
    estado.addEventListener("change", function () { if (estado.value) medir("encaminhar_estado", { estado: nomeLocal[estado.value] || estado.value }); });
    lista.addEventListener("click", function (ev) {
      var a = ev.target.closest(".ficha a[href]"); if (!a) return;
      var f = a.closest(".ficha"), hf = f && f.querySelector("h2, h3"), dest = "";
      try { dest = new URL(a.href, location.href).hostname; } catch (e) {}
      medirBotao("abrir_link_ficha", { curso: hf ? hf.textContent.trim().slice(0, 100) : "", destino: dest });
    });
    // on-line desmarcado por padrão (pedido do responsável, 19/12/2026): só entra com «online=sim» no endereço
    comOnline.checked = params.get("online") === "sim";
    soCertificado.checked = params.get("certificado") === "gratuito";
    palavra.value = (params.get("texto") || "").slice(0, 60);

    Promise.all([carregar("dados/cursos-web.json"), carregar("dados/guias.json").catch(function () { return { guias: [] }; })]).then(function (r) {
      todos = semFuturos(r[0].cursos); atualizado = r[0].atualizado ? dataCurta(r[0].atualizado.slice(0, 10)) + "/" + r[0].atualizado.slice(0, 4) : "";
      (r[1].guias || []).forEach(function (g) { guias[g.id] = g; });
      var cids = {};
      todos.forEach(function (c) {
        if (c.modalidade !== "online" && c.situacao === "Aberto" && !c.em_revisao) cidadesDe(c).forEach(function (x) {
          cids[x] = 1; if (c.local) (ufDaCidade[x] = ufDaCidade[x] || {})[c.local] = 1;
        });
      });
      todasCidades = ordenarCidades(Object.keys(cids));
      var comCidades = {};
      todasCidades.forEach(function (x) { Object.keys(ufDaCidade[x] || {}).forEach(function (id) { comCidades[id] = 1; }); });
      Object.keys(comCidades).sort(function (a, b) { return (nomeLocal[a] || a).localeCompare(nomeLocal[b] || b, "pt-BR"); }).forEach(function (id) {
        var op = document.createElement("option"); op.value = id; op.textContent = nomeLocal[id] || id; estado.appendChild(op);
      });
      // links antigos só com ?cidade=: o estado vem dos cursos daquele município
      var pe = params.get("estado"), pc = params.get("cidade");
      if (!pe && pc && ufDaCidade[pc]) pe = Object.keys(ufDaCidade[pc])[0];
      if (pe && comCidades[pe]) estado.value = pe;
      preencherCidades(pc || "");
      mostrar();
    }).catch(function () { lista.innerHTML = '<p class="vazio">Não foi possível carregar os cursos. Atualize a página daqui a pouco.</p>'; });
  }

  // Google Analytics sem aviso de cookies (12/12/2026, decisão do responsável, depois de o contador próprio mostrar que
  // 4 de 6 visitas ignoravam o aviso): mede-se por legítimo interesse (LGPD art. 7.º, IX; guia de cookies da ANPD, 2022),
  // só para contar visitas e ver o que interessa, sem sinais do Google e sem uso para anúncios (allow_google_signals e
  // allow_ad_personalization_signals desligados abaixo e na propriedade). Quem não quiser ser medido usa o botão da página
  // Sobre (data-medicao), que grava «nao» neste navegador; quem tinha recusado no aviso antigo continua de fora.
  // Antes (22/11 a 12/12/2026) o GA só carregava depois de «Aceitar» no aviso. Sem ID configurado não se carrega nada.
  (function () {
    var id = document.body.getAttribute("data-ga") || "";
    var mudar = document.querySelectorAll("[data-medicao]");
    if (!/^G-[A-Z0-9]+$/.test(id)) { mudar.forEach(function (b) { b.hidden = true; }); return; }
    // Visitas internas (4/12/2026, pedido do responsável): abrir o site uma vez com «?interno=1» marca este navegador
    // e ele deixa de contar no Analytics (o responsável e as tarefas que correm no Chrome dele); «?interno=0» desfaz.
    try {
      var marcaInterna = new URLSearchParams(location.search).get("interno");
      if (marcaInterna === "1") localStorage.setItem("visita-interna", "1");
      if (marcaInterna === "0") localStorage.removeItem("visita-interna");
      if (marcaInterna !== null) {
        var qi = new URLSearchParams(location.search); qi.delete("interno");
        history.replaceState(null, "", location.pathname + (qi.toString() ? "?" + qi.toString() : "") + location.hash);
      }
      if (localStorage.getItem("visita-interna") === "1") {
        window["ga-disable-" + id] = true; window.__gaLigado = false;
        mudar.forEach(function (b) { b.hidden = true; });
        return;
      }
    } catch (e) {}
    var CHAVE = "cookies-analytics";
    function ler() { try { return localStorage.getItem(CHAVE); } catch (e) { return null; } }
    function gravar(v) { try { localStorage.setItem(CHAVE, v); } catch (e) {} }
    var ligado = false;
    function ligar() {
      window["ga-disable-" + id] = false; window.__gaLigado = true;
      if (ligado) return; ligado = true;
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      window.gtag("js", new Date());
      window.gtag("config", id, { allow_google_signals: false, allow_ad_personalization_signals: false });
      var s = document.createElement("script"); s.async = true;
      s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id);
      document.head.appendChild(s);
    }
    function desligar() {
      window["ga-disable-" + id] = true; window.__gaLigado = false;
      document.cookie.split(";").forEach(function (c) {
        var n = c.split("=")[0].trim();
        if (/^_ga/.test(n)) {
          document.cookie = n + "=; Max-Age=0; path=/";
          document.cookie = n + "=; Max-Age=0; path=/; domain=" + location.hostname;
          document.cookie = n + "=; Max-Age=0; path=/; domain=." + location.hostname;
        }
      });
    }
    function rotular() {
      var fora = ler() === "nao";
      mudar.forEach(function (b) {
        b.textContent = fora ? "Voltar a ser medido pelo Google Analytics" : "Não quero ser medido pelo Google Analytics";
      });
      var nota = document.getElementById("medicao-estado");
      if (nota) nota.textContent = fora ? "Neste navegador, você não está sendo medido pelo Google Analytics."
                                        : "Neste navegador, o Google Analytics está medindo as visitas.";
    }
    document.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-medicao]");
      if (b) {
        if (ler() === "nao") { gravar("sim"); ligar(); contarSite("cookies-sim"); }
        else { gravar("nao"); desligar(); contarSite("cookies-nao"); }
        rotular();
        return;
      }
      // Quem aceitou: cliques que interessam (inscrição, lembretes, gov.br, fichas, canais)
      if (!window.__gaLigado) return;
      var curso = ev.target.closest(".curso, .ficha"), h = curso && curso.querySelector("h2, h3");
      var nomeCurso = h ? h.textContent.trim().slice(0, 100) : "";
      var a = ev.target.closest("a"), bt = ev.target.closest("button");
      if (a && a.classList.contains("lembrar")) { medirLink(ev, a, "lembrete_prazo", { curso: nomeCurso }); return; }  // no iPhone abre /agenda/… na mesma aba
      if (a && /(^|\/)antes\.html#govbr$/.test(a.getAttribute("href") || "")) { medirLink(ev, a, "ver_passo_govbr", { curso: nomeCurso }); return; }
      if (a && /whatsapp\.com/i.test(a.href)) { medirLink(ev, a, "abrir_canal_whatsapp", {}); return; }
      // link do cartão da busca para a página da área (28/12/2026)
      if (a && a.closest(".caminho-area")) { medirLink(ev, a, "ver_caminho_area", { curso: nomeCurso, area: a.textContent.replace(/^Ver o caminho em /, "").slice(0, 80) }); return; }
      if (a && a.closest(".aviso") && /envie o curso/i.test(a.textContent)) { medirLink(ev, a, "abrir_formulario_parceiros", {}); return; }
      if (a && a.closest(".guia")) { var g = a.closest(".guia"); medirLink(ev, a, "abrir_fonte_guia", { guia: g.id }); return; }
      // cada caminho até o destino com o seu evento (pedido do responsável, 18/12/2026; todos viram eventos principais):
      // abrir_inscricao (botões do curso e das turmas), abrir_edital (qualquer link para o edital), abrir_pagina_oficial
      // (link simples para a lista ou as outras turmas), abrir_estudo_livre (grupo «Para estudar por conta própria»),
      // contato_unidade (telefone, WhatsApp e mapa em «Onde se inscrever»)
      var destA = ""; if (a) { try { destA = new URL(a.href, location.href).hostname; } catch (e) {} }
      if (a && (a.classList.contains("tel") || a.classList.contains("mapa")) && curso) {
        medirLink(ev, a, "contato_unidade", { curso: nomeCurso, tipo: a.classList.contains("mapa") ? "mapa" : /wa\.me/.test(a.href) ? "whatsapp" : "telefone" }); return;
      }
      if (a && a.closest(".estudo")) {
        medirLink(ev, a, "abrir_estudo_livre", { curso: a.textContent.trim().slice(0, 100), destino: destA }); return;
      }
      if (a && curso && /edital/i.test(a.textContent) && (a.classList.contains("botao") || a.closest(".link-oficial"))) {
        medirLink(ev, a, "abrir_edital", { curso: nomeCurso, destino: destA }); return;
      }
      if (a && a.closest(".link-oficial") && curso) {
        medirLink(ev, a, "abrir_pagina_oficial", { curso: nomeCurso, destino: destA }); return;
      }
      if (a && a.classList.contains("botao") && curso) {
        medirLink(ev, a, "abrir_inscricao", { curso: nomeCurso, destino: destA }); return;
      }
      // qualquer outro link para fora do site (28/12/2026, pedido do responsável: cliques para fora bem especificados).
      // Antes só entravam no «click» automático do GA, que não diz que link era nem deixa separar por destino.
      if (a && destA && destA !== location.hostname && /^https?:/i.test(a.href)) {
        medirLink(ev, a, "abrir_outro_link", { destino: destA, texto: a.textContent.trim().slice(0, 60), curso: nomeCurso }); return;
      }
      // os botões da página «Para quem encaminha» (imprimir, WhatsApp, link, ficha) são medidos em encaminhar(),
      // no evento «encaminhar_botao», com o município e o estado
    });
    // Medição (4/12/2026): que partes do curso as pessoas abrem («Como se inscrever», detalhes da turma, «Sobre este curso»…)
    document.addEventListener("toggle", function (ev) {
      var d = ev.target;
      if (!window.__gaLigado || !d || d.tagName !== "DETAILS" || !d.open || d.id === "cursos-filtros-caixa") return;  // a caixa de filtros abre sozinha
      var tipo = d.classList.contains("passos") ? "como_se_inscrever" : d.classList.contains("turma-detalhes") ? "detalhes_turma"
        : d.classList.contains("grupo-descricao") ? "sobre_o_curso" : (d.className || d.id || "outro").split(" ")[0];
      var c = d.closest(".curso, .ficha"), h = c && c.querySelector("h2, h3");
      medir("abrir_detalhes", { tipo: tipo, curso: h ? h.textContent.trim().slice(0, 100) : "" });
    }, true);
    // Medição (4/12/2026): visitas que chegam por uma lista partilhada na página «Para quem encaminha»
    // marcas dos feeds RSS (19/12/2026): «rss_sp_tecnologia», com sublinhado e até 24 caracteres; as outras ficam como antes
    var marcaBruta = new URLSearchParams(location.search).get("de") || "";
    var origemPartilha = /^rss_/.test(marcaBruta) ? marcaBruta.replace(/[^a-z0-9_]/g, "").slice(0, 24)
      : marcaBruta.replace(/[^a-z]/g, "").slice(0, 10), chegadaMedida = false;
    function medirChegada() {
      if (!origemPartilha || chegadaMedida || !window.__gaLigado) return;
      chegadaMedida = true;
      var q = new URLSearchParams(location.search);
      medir("chegada_partilhada", { origem: origemPartilha, municipio: q.get("cidade") || "", pagina_destino: location.pathname.split("/").pop() || "index.html" });
      q.delete("de");  // tira a marca do endereço, para não contar outra vez se a pessoa recarregar ou passar o link adiante
      history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q.toString() : "") + location.hash);
    }
    // visita: «sim» = medida pelo GA, «nao» = pediu para não ser medida (visitas internas já saíram acima)
    var fora = ler() === "nao";
    contarSite("visita", fora ? "nao" : "sim");
    rotular();
    if (!fora) { ligar(); setTimeout(medirChegada, 300); }
  })();

  // «Informações úteis na sua cidade» (30/11/2026): onde fazer o CadÚnico e as ocupações com mais admissões
  // perto da cidade (Novo Caged, cidade e cidades a até 50 km). Dados por estado em dados/cidade/BR-XX.json.
  var MESES_NOME = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
  function mesExtenso(aaaamm) { return aaaamm ? MESES_NOME[parseInt(aaaamm.slice(4, 6), 10) - 1] + " de " + aaaamm.slice(0, 4) : ""; }
  function informacoes(site) {
    var selE = el("info-estado"), selC = el("info-cidade"), saida = el("info-resultado");
    if (!selE) return;
    var params = new URLSearchParams(location.search);
    var estados = (site.locais || []).filter(function (l) { return /^BR-/.test(l.id); })
      .map(function (l) { return { id: l.id, nome: String(l.rotulo || l.id).replace(/^Brasil\s*[–-]\s*/, "") }; })
      .sort(function (a, b) { return a.nome.localeCompare(b.nome, "pt"); });
    selE.innerHTML = '<option value="">Escolha o estado</option>' + estados.map(function (e) {
      return '<option value="' + esc(e.id) + '">' + esc(e.nome) + "</option>"; }).join("");
    var dados = null;
    function nomeEstado(id) { var e = estados.filter(function (x) { return x.id === id; })[0]; return e ? e.nome : id; }
    function escolherEstado(uf, cidadeInicial) {
      saida.innerHTML = ""; dados = null;
      if (!uf) { selC.disabled = true; selC.innerHTML = '<option value="">Escolha primeiro o estado</option>'; return; }
      selC.disabled = true; selC.innerHTML = "<option>Carregando…</option>";
      carregar("dados/cidade/" + uf + ".json").then(function (d) {
        if (selE.value !== uf) return;
        dados = d;
        var nomes = Object.keys(d.cidades || {}).sort(function (a, b) { return a.localeCompare(b, "pt"); });
        selC.innerHTML = '<option value="">Escolha a cidade</option>' + nomes.map(function (n) {
          return '<option value="' + esc(n) + '">' + esc(n) + "</option>"; }).join("");
        selC.disabled = false;
        if (cidadeInicial) {
          var alvo = nomes.filter(function (n) { return semAcentos(n) === semAcentos(cidadeInicial); })[0];
          if (alvo) { selC.value = alvo; mostrar(); }
        }
      }).catch(function () { selC.innerHTML = '<option value="">Não foi possível carregar as cidades</option>'; });
    }
    function mostrar() {
      var uf = selE.value, cid = selC.value;
      try { history.replaceState(null, "", "informacoes.html" + (uf ? "?onde=" + encodeURIComponent(uf) + (cid ? "&cidade=" + encodeURIComponent(cid) : "") : "")); } catch (e) {}
      if (!dados || !cid) { saida.innerHTML = ""; return; }
      var info = dados.cidades[cid] || {}, e = esc(cid);
      var cursosUrl = "cursos.html?onde=" + encodeURIComponent(uf) + "&cidade=" + encodeURIComponent(cid);
      var h = '<section class="info-bloco"><h2>Onde fazer o CadÚnico em ' + e + "</h2>" +
        "<p>Muitos cursos gratuitos pedem o Cadastro Único (CadÚnico). Para se cadastrar, procure o CRAS (Centro de Referência de Assistência Social) de " + e +
        " ou o setor do Cadastro Único da prefeitura. O cadastro é de graça: desconfie de quem cobra para «fazer por você».</p>" +
        '<p><a href="https://www.gov.br/pt-br/servicos/inscrever-se-no-cadastro-unico-para-programas-sociais-do-governo-federal">Cadastro Único na página oficial do gov.br: o que é, quem pode se cadastrar e como fazer</a></p></section>';
      h += '<section class="info-bloco"><h2>Ocupações com mais contratações perto de ' + e + "</h2>";
      if (info.o && info.o.length) {
        var outras = Math.max(0, (info.c || 1) - 1);
        h += "<p>Admissões com carteira assinada em " + e + (outras ? " e em " + outras + (outras === 1 ? " outra cidade" : " outras cidades") + " a até " + (dados.raio_km || 50) + " km" : "") +
          ", de " + mesExtenso((dados.meses || [])[0]) + " a " + mesExtenso((dados.meses || [])[1]) + ", segundo o Novo Caged, do Ministério do Trabalho e Emprego.</p>" +
          '<ol class="info-ocupacoes">' + info.o.map(function (x) {
            var adm = x[1], saldo = x[2], sal = x[3], pct = x[4], termos = x[5] || [];
            var linhas = ["<strong>" + adm.toLocaleString("pt-BR") + "</strong> " + (adm === 1 ? "admissão" : "admissões")];
            if (sal) linhas.push("salário médio de entrada: <strong>R$ " + sal.toLocaleString("pt-BR") + "</strong>");
            var det = [];
            if (pct !== null && pct !== undefined) det.push(pct + "% dos contratados tinham até o ensino médio");
            if (saldo !== null && saldo !== undefined) det.push(saldo > 0 ? "mais contratações que demissões" : saldo < 0 ? "mais demissões que contratações" : "contratações e demissões iguais");
            return '<li><span class="info-ocupacao">' + esc(x[0]) + "</span><br>" + linhas.join(" · ") +
              (det.length ? '<br><span class="discreto">' + det.join(" · ") + "</span>" : "") +
              (termos.length ? '<br><span class="info-cursos" data-termos="' + esc(termos.join("|")) + '"></span>' : "") + "</li>";
          }).join("") + "</ol>" +
          '<p class="nota-pagina">É só uma informação sobre o trabalho com carteira assinada na região: não quer dizer que haja vagas abertas agora. ' +
          "O salário médio conta só contratos de 30 horas por semana ou mais. Os cursos ligados a cada ocupação vêm de uma busca por palavras no nome dos cursos do site: " +
          "confira na página do curso o que ele ensina.</p>";
      } else {
        h += "<p>Ainda não há dados de contratações para " + e + ".</p>";
      }
      h += "</section>";
      h += '<p><a class="botao" href="' + cursosUrl + '">Ver os cursos gratuitos em ' + e + "</a></p>";
      saida.innerHTML = h;
      ligarCursos(uf);
      medir("informacoes_cidade", { estado: uf, municipio: cid });
    }
    // «Procurar cursos»: para cada ocupação, conta com a mesma regra da página de cursos (buscaDe/passaBusca) os
    // cursos abertos que têm as palavras dessa ocupação, no estado (presenciais) e on-line; mostra só o que existe.
    function ligarCursos(uf) {
      var alvos = saida.querySelectorAll(".info-cursos");
      if (!alvos.length) return;
      carregar("dados/cursos-web.json").then(function (d) {
        var cursos = semFuturos(d.cursos);
        function contar(onde, termo) {
          var f = buscaDe(new URLSearchParams({ onde: onde, texto: termo, em: "titulo" }));
          return cursos.filter(function (c) { return passaBusca(c, f); }).length;
        }
        alvos.forEach(function (a) {
          var termos = a.getAttribute("data-termos").split("|"), melhor = null;
          termos.forEach(function (t) {
            var ne = contar(uf, t), no = contar("online", t);
            if (ne + no > 0 && (!melhor || ne + no > melhor.ne + melhor.no)) melhor = { t: t, ne: ne, no: no };
          });
          if (!melhor) { a.textContent = ""; return; }
          var partes = [];
          if (melhor.ne) partes.push('<a href="cursos.html?onde=' + encodeURIComponent(uf) + "&texto=" + encodeURIComponent(melhor.t) + '&em=titulo">' +
            melhor.ne + (melhor.ne === 1 ? " presencial" : " presenciais") + " em " + esc(nomeEstado(uf)) + "</a>");
          if (melhor.no) partes.push('<a href="cursos.html?onde=online&texto=' + encodeURIComponent(melhor.t) + '&em=titulo">' +
            melhor.no + " on-line</a>");
          a.innerHTML = "Cursos gratuitos com «" + esc(melhor.t) + "» no nome: " + partes.join(" · ");
        });
      }).catch(function () {});
    }
    selE.addEventListener("change", function () { escolherEstado(selE.value); mostrar(); });
    selC.addEventListener("change", mostrar);
    var uf0 = params.get("onde") || "";
    if (estados.some(function (x) { return x.id === uf0; })) { selE.value = uf0; escolherEstado(uf0, params.get("cidade") || ""); }
  }

  // Página de feeds RSS (19/12/2026): escolhe lugar e tema, mostra o endereço; mede copiar_feed e abrir_feed com a
  // mesma origem que vai nos links do feed («rss_sp_tecnologia»), na dimensão «Origem da partilha»
  (function () {
    var form = document.getElementById("feed-escolha");
    if (!form) return;
    var selL = document.getElementById("feed-lugar"), selT = document.getElementById("feed-tema");
    var campo = document.getElementById("feed-endereco"), abrir = document.getElementById("feed-abrir");
    var conta = document.getElementById("feed-conta"), aviso = document.getElementById("feed-copiado");
    var contas = {};
    try { contas = JSON.parse(document.getElementById("feed-contas").textContent); } catch (e) {}
    function chave() { return selL.value + (selT.value ? "_" + selT.value : ""); }
    function atualizar() {
      var url = form.getAttribute("data-base") + chave() + ".xml", n = contas[chave()];
      campo.value = url; abrir.href = url; aviso.textContent = "";
      conta.textContent = n === undefined ? "" : n === 0
        ? "Neste momento não há cursos abertos com essa escolha. O feed continua válido e mostra os cursos quando abrirem."
        : n === 1 ? "1 curso aberto hoje com essa escolha."
        : n + " cursos abertos hoje com essa escolha" + (n > 40 ? "; o feed mostra os 40 mais recentes." : ".");
    }
    selL.addEventListener("change", atualizar); selT.addEventListener("change", atualizar);
    campo.addEventListener("focus", function () { campo.select(); });
    document.getElementById("feed-copiar").addEventListener("click", function () {
      var url = campo.value, feito = function () { aviso.textContent = "Endereço copiado. Cole-o no site, no leitor ou na ferramenta da sua organização."; };
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(feito, function () { campo.select(); window.prompt("Copie o endereço:", url); });
      else { campo.select(); window.prompt("Copie o endereço:", url); }
      medir("copiar_feed", { origem: "rss_" + chave() });
    });
    abrir.addEventListener("click", function () { medir("abrir_feed", { origem: "rss_" + chave() }); });
    document.addEventListener("click", function (ev) {
      var a = ev.target.closest && ev.target.closest(".feeds-todos a[href$='.xml']");
      if (a) medir("abrir_feed", { origem: "rss_" + a.getAttribute("href").replace(/^.*\//, "").replace(/\.xml$/, "") });
    });
    atualizar();
  })();
  // botão «Copiar a chave» (Pix, página Sobre)
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-copiar]");
    if (!b) return;
    var v = b.getAttribute("data-copiar");
    var feito = function () { var t0 = b.textContent; b.textContent = "Chave copiada"; setTimeout(function () { b.textContent = t0; }, 2500); };
    if (navigator.clipboard) navigator.clipboard.writeText(v).then(feito, function () { window.prompt("Copie a chave Pix:", v); });
    else window.prompt("Copie a chave Pix:", v);
    medir("copiar_pix", {});
  });
  // na busca aberta sem nada escolhido, a lista só é baixada quando a pessoa escolhe (entrada da busca, 1/12/2026)
  var buscaSemEscolha = pagina === "cursos" && !location.search.replace(/^\?/, "").replace(/(^|&)frase=[01]/, "") && !/^#curso-/.test(location.hash || "");
  if (/^(inicio|cursos|numeros|encaminhar)$/.test(pagina || "") && !buscaSemEscolha) carregar("dados/cursos-web.json").catch(function () {});
  carregar("dados/site.json").then(function (site) {
    FORM = site.formulario || {};
    if (pagina === "numeros") { numeros(site); return; }
    if (pagina === "antes") { antes(); return; }
    if (pagina === "informacoes") { informacoes(site); return; }
    if (pagina === "encaminhar") { encaminhar(site); return; }
    if (pagina === "inicio") inicio(site);
    else if (pagina === "cursos") cursos(site);
    else if (pagina === "noticias") noticias(site);
  });
})();
