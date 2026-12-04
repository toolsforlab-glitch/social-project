// Senac RJ + Governo do Estado (PROPAG): turmas dos cursos técnicos gratuitos, lidas turma a turma no Chrome.
// Corre no Chrome do responsável, numa página de www.rj.senac.br (o site recusa o GitHub). Pedido do responsável
// (4/12/2026): ler o Senac RJ turma a turma, como o Senac PR, quando o IP estiver no Brasil.
// As turmas estão num «var DATA = [...]» dentro de /curso-tecnico-gratuito/turmas (u=unidade, c=curso, ch=carga,
// i=início, f=término, t=turno, h=horário, d=dias, p=S subsequente / C concomitante). As frases da gratuidade, dos
// requisitos e da matrícula vêm da página principal /curso-tecnico-gratuito e da própria lista (pedidos da mesma origem).
// Saída em window.__saida; progresso em window.__senacrj = {feito, erro, n}.
(async () => {
  window.__senacrj = { feito: false, erro: "", n: 0 };
  const limpa = (s) => (s || "").replace(/ /g, " ").replace(/\|/g, "/").replace(/\s+/g, " ").trim();
  const frases = (html) => {
    const d = new DOMParser().parseFromString(html, "text/html");
    d.querySelectorAll("script,style,noscript,nav,header,footer").forEach((x) => x.remove());
    const out = new Set();
    for (const el of d.querySelectorAll("p,li,h1,h2,h3,h4,dt,dd,summary,span,strong,td,small,div")) {
      if (el.children.length > 3) continue;
      const s = limpa(el.textContent);
      if (s && s.length < 400 && /gratuit|mensalidade|prova|sorteio|matr[íi]cul|conclu[íi]|Subsequente|presencia|Bolsa|enquanto|vagas|Atualizado em/i.test(s)) out.add(s);
    }
    return [...out];
  };
  try {
    const lista = await (await fetch("/curso-tecnico-gratuito/turmas", { credentials: "omit" })).text();
    const m = lista.match(/var\s+DATA\s*=\s*(\[[\s\S]*?\]);/);
    if (!m) throw new Error("não achei «var DATA» na lista de turmas");
    const dados = JSON.parse(m[1]);
    const atual = (lista.match(/Atualizado em\s*(\d{2}\/\d{2}\/\d{4})/) || [])[1] || "";
    const saida = ["#LIDO|" + new Date().toISOString().slice(0, 10) + "|" + location.origin + "|atualizado=" + atual + "|turmas=" + dados.length];
    const principal = await (await fetch("/curso-tecnico-gratuito", { credentials: "omit" })).text();
    for (const f of frases(principal)) saida.push("F|principal|" + f);
    for (const f of frases(lista)) saida.push("F|turmas|" + f);
    for (const t of dados) {
      saida.push(["T", t.u, t.c, t.ch, t.i, t.f, t.t, t.h, t.d, t.p].map((x) => limpa(String(x ?? ""))).join("|"));
      window.__senacrj.n++;
    }
    window.__saida = saida.join("\n");
    window.__senacrj.feito = true;
  } catch (e) {
    window.__senacrj.erro = String(e && e.message ? e.message : e);
    window.__senacrj.feito = true;
  }
})();
