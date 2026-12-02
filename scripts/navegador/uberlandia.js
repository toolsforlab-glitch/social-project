// Prefeitura de Uberlândia: cursos mensais dos Centros Profissionalizantes (Secretaria Municipal de Desenvolvimento
// Social), publicados todo mês numa notícia («Prefeitura oferece N Cursos Profissionalizantes gratuitos em <mês>»).
// Corre no Chrome do responsável, numa página de www.uberlandia.mg.gov.br (o site recusa o GitHub com 403, sonda de
// 2/12/2026). Pedido do responsável (2/12/2026): ler todos os meses a lista de cursos de Uberlândia.
// Usa a API do WordPress do próprio site (mesma origem): procura as notícias dos últimos 75 dias com «Cursos
// Profissionalizantes» no título e copia o texto de cada uma, linha a linha.
// Saída em window.__saida; progresso em window.__uberlandia = {feito, erro, n, total}.
(async () => {
  window.__uberlandia = { feito: false, erro: "", n: 0, total: 0 };
  const limpa = (s) => (s || "").replace(/ /g, " ").replace(/\|/g, "/").replace(/\s+/g, " ").trim();
  try {
    const desde = new Date(Date.now() - 75 * 86400000).toISOString().slice(0, 19);
    const achados = new Map();
    for (const q of ["Cursos Profissionalizantes", "centros profissionalizantes"]) {
      const r = await fetch(`/wp-json/wp/v2/posts?search=${encodeURIComponent(q)}&after=${desde}&per_page=20&_fields=id,date,link,title`);
      for (const p of await r.json()) {
        const t = p.title.rendered.replace(/<[^>]+>/g, "");
        if (/cursos? profissionalizantes?/i.test(t) && /gratuit/i.test(t)) achados.set(p.id, p);
      }
    }
    const posts = [...achados.values()].sort((a, b) => (a.date < b.date ? 1 : -1));
    window.__uberlandia.total = posts.length;
    const saida = ["#LIDO|" + new Date().toISOString().slice(0, 10) + "|" + location.origin];
    for (const p of posts) {
      const c = await (await fetch(`/wp-json/wp/v2/posts/${p.id}?_fields=content,link,date,title`)).json();
      const d = new DOMParser().parseFromString(c.content.rendered, "text/html");
      d.querySelectorAll("br").forEach((b) => b.replaceWith("\n"));
      saida.push(["#POST", p.id, c.date.slice(0, 10), c.link, limpa(c.title.rendered.replace(/<[^>]+>/g, ""))].join("|"));
      for (const el of d.querySelectorAll("p, h2, h3, h4, li, td")) {
        for (const linha of el.textContent.split("\n")) {
          const l = limpa(linha);
          if (l) saida.push("L|" + l);
        }
      }
      window.__uberlandia.n++;
    }
    window.__saida = saida.join("\n");
    window.__uberlandia.feito = true;
  } catch (e) {
    window.__uberlandia.erro = String(e && e.message ? e.message : e);
    window.__uberlandia.feito = true;
  }
})();
