// Guia Curitiba (guia.curitiba.pr.gov.br): cursos e oficinas gratuitos da Prefeitura de Curitiba.
// Corre no Chrome do responsável, numa página do próprio Guia (o site recusa o GitHub com 403, sonda de 2/12/2026).
// Pedido do responsável (2/12/2026): ler o Guia todos os dias para apanhar os cursos gratuitos das Fazendas Urbanas,
// Liceus de Ofícios, Escolas de Gastronomia Social e núcleos culturais.
// 1) lista todos os eventos com o mesmo pedido que o botão «Ver mais» da página (POST /Evento/VerMais, 9 por página);
// 2) fica com os cartões marcados «Gratuito» cuja categoria é «Cursos e workshops» ou cujo título fala de curso,
//    oficina, workshop, minicurso, capacitação ou qualificação;
// 3) abre a página de cada um e copia: título, início e fim, local, endereço, «Evento Gratuito», organizador,
//    descrição, observação, sessões (data e horas) e o link de inscrição.
// Saída em window.__saida (linhas «E|…»); progresso em window.__guiacwb = {feito, erro, n, total}.
(async () => {
  window.__guiacwb = { feito: false, erro: "", n: 0, total: 0 };
  const limpa = (s) => (s || "").replace(/\u00a0/g, " ").replace(/\|/g, "/").replace(/[ \t]+/g, " ")
    .replace(/\s*\n\s*/g, "¶").replace(/¶{2,}/g, "¶").replace(/^¶|¶$/g, "").trim();
  const texto = (el) => {
    if (!el) return "";
    const c = el.cloneNode(true);
    c.querySelectorAll("br").forEach((b) => b.replaceWith("\n"));
    c.querySelectorAll("p,div,li,h1,h2,h3,h4,h5,tr").forEach((b) => b.append("\n"));
    return c.textContent;
  };
  const pausa = (ms) => new Promise((r) => setTimeout(r, ms));
  try {
    const cartoes = [];
    for (let p = 1; p <= 80; p++) {
      const b = new URLSearchParams();
      b.append("filtro[Pagina]", String(p));
      b.append("filtro[VerMais]", "true");
      b.append("filtro[Orientacao]", "0");
      const h = await (await fetch("/Evento/VerMais", {
        method: "POST", body: b,
        headers: { "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest" },
      })).text();
      const d = new DOMParser().parseFromString(h, "text/html");
      const cs = [...d.querySelectorAll(".evento-card")];
      if (!cs.length) break;
      for (const c of cs) {
        const a = c.querySelector(".evento-titulo a");
        if (!a) continue;
        const cat = ((c.querySelector(".badge") || {}).textContent || "").trim();
        const conteudo = (c.querySelector(".evento-conteudo") || c).textContent.replace(/\s+/g, " ");
        const tit = a.textContent.replace(/\s+/g, " ").trim();
        const gratis = /\bGratuito\b/.test(conteudo);
        const curso = /cursos e workshops/i.test(cat) || /curso|oficina|workshop|minicurso|capacita|qualifica/i.test(tit);
        if (gratis && curso) cartoes.push({ href: a.getAttribute("href"), cat, tit });
      }
      await pausa(150);
    }
    const vistos = new Set();
    const lista = cartoes.filter((c) => !vistos.has(c.href) && vistos.add(c.href));
    window.__guiacwb.total = lista.length;
    const saida = ["#LIDO|" + new Date().toISOString().slice(0, 10) + "|" + location.origin];
    for (const c of lista) {
      try {
        const h = await (await fetch(c.href)).text();
        const d = new DOMParser().parseFromString(h, "text/html");
        const tudo = texto(d.body).replace(/\u00a0/g, " ");
        const m = (re) => { const x = tudo.match(re); return x ? x[1].trim() : ""; };
        const titulo = (d.title || "").replace(/^Guia - Prefeitura de Curitiba - /, "").trim() || c.tit;
        const ini = m(/In[íi]cio:\s*([^\n]+)/);
        const fim = m(/Fim:\s*([^\n]+)/);
        const local = m(/Local:\s*([^\n]+)/);
        const end = m(/Endere[çc]o:\s*([^\n]+?)(?:\s*Ver no mapa)?\s*\n/);
        const gratuito = /Evento Gratuito/.test(tudo) ? "1" : "0";
        const por = m(/Por:\s*([^\n]+)/);
        const desc = texto(d.querySelector("#descricao")).replace(/^\s*Descrição\s*/, "");
        const obs = texto(d.querySelector("#observacao")).replace(/^\s*Observação\s*/, "");
        const ses = texto(d.querySelector("#sessoes")) || tudo;
        const sessoes = [...ses.matchAll(/\((\d{2}\/\d{2}\/\d{4})\)\s*(\d{2}:\d{2})\s*às\s*(\d{2}:\d{2})/g)]
          .map((x) => `${x[1]} ${x[2]}-${x[3]}`);
        const insc = [...d.querySelectorAll("#descricao a, #observacao a")]
          .map((a) => a.href).find((u) => u && !/guia\.curitiba\.pr\.gov\.br\/evento\/listar/.test(u)) || "";
        const id = (c.href.match(/\/(\d+)$/) || [])[1] || "";
        saida.push(["E", id, c.href.replace(/^\/evento\//, ""), limpa(titulo), limpa(c.cat), limpa(ini), limpa(fim),
          limpa(local), limpa(end), gratuito, limpa(por), [...new Set(sessoes)].join(";"), insc.replace(/\|/g, "%7C"),
          limpa(desc).slice(0, 1800), limpa(obs).slice(0, 900)].join("|"));
      } catch (e) {
        saida.push("#ERRO|" + c.href + "|" + (e && e.message ? e.message : e));
      }
      window.__guiacwb.n++;
      await pausa(150);
    }
    window.__saida = saida.join("\n");
    window.__guiacwb.feito = true;
  } catch (e) {
    window.__guiacwb.erro = String(e && e.message ? e.message : e);
    window.__guiacwb.feito = true;
  }
})();
