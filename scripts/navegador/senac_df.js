// Senac DF, Programa de Bolsas (bolsas de 100% do Programa Senac de Gratuidade): oferta do trimestre em PDF.
// Corre no Chrome do responsável, numa página de www.df.senac.br (o site recusa o GitHub: «AFD - WAF Block»).
// 5/12/2026: Brasília tinha 2 cursos presenciais no site (regra T27) e o Senac DF passou a abrir no Chrome com IP do Brasil.
// Lê a página /programa-de-bolsas/ (frases das regras e o link «Ver as ofertas (PDF)»), lê o PDF com o leitor do
// repositório (scripts/navegador/ler_pdf.js, regra T18, sem bibliotecas de fora) e grava as linhas do PDF tal como saem.
// A interpretação (unidades, turmas, cronograma) é feita no GitHub por senac_df_navegador.py.
// Saída em window.__saida; progresso em window.__senacdf = {feito, erro, n}.
(async () => {
  window.__senacdf = { feito: false, erro: "", n: 0 };
  const limpa = (s) => (s || "").replace(/ /g, " ").replace(/\|/g, "/").replace(/\s+/g, " ").trim();
  try {
    const html = await (await fetch("/programa-de-bolsas/", { credentials: "omit" })).text();
    const d = new DOMParser().parseFromString(html, "text/html");
    const pdfs = [...d.querySelectorAll("a")].filter((a) => /ofertas/i.test(a.textContent) && /\.pdf/i.test(a.href));
    if (!pdfs.length) throw new Error("não achei o link «Ver as ofertas (PDF)» na página do Programa de Bolsas");
    const pdf = new URL(pdfs[0].getAttribute("href"), location.origin).href;
    d.querySelectorAll("script,style,noscript,nav,header,footer").forEach((x) => x.remove());
    const frases = new Set();
    for (const el of d.querySelectorAll("p,li,h1,h2,h3,h4,span,strong,div")) {
      if (el.children.length > 3) continue;
      const s = limpa(el.textContent);
      if (s && s.length < 400 && /gratuit|bolsa|ordem de inscri|sal[áa]rio|matr[íi]cul|presencia|trimestre|cadastro reserva|Encontro|idade/i.test(s)) frases.add(s);
    }
    if (typeof window.lerPdf !== "function") {
      const js = await (await fetch("https://raw.githubusercontent.com/toolsforlab-glitch/social-project/main/scripts/navegador/ler_pdf.js")).text();
      (0, eval)(js);
    }
    await window.lerPdf(pdf);
    const texto = window.__pdfTexto;
    if (typeof texto !== "string" || texto.length < 2000) throw new Error("o PDF da oferta veio vazio ou curto");
    const saida = ["#LIDO|" + new Date().toISOString().slice(0, 10) + "|" + location.origin + "|pdf=" + pdf];
    for (const f of frases) saida.push("F|" + f);
    for (const l of texto.split("\n")) {
      const s = limpa(l);
      if (s) { saida.push("L|" + s); window.__senacdf.n++; }
    }
    window.__saida = saida.join("\n");
    window.__senacdf.feito = true;
  } catch (e) {
    window.__senacdf.erro = String(e && e.message ? e.message : e);
    window.__senacdf.feito = true;
  }
})();
