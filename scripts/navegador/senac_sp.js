// Extrator das turmas com bolsa integral do Senac São Paulo (Programa Senac de Gratuidade), para correr no Chrome do
// responsável (javascript_tool) numa página de www.sp.senac.br (por exemplo /bolsas-de-estudo). O site recusa o GitHub
// (403); a API pública do próprio site (a mesma que a página usa) dá os cursos com bolsa, as unidades e as turmas.
// Deixa em window.__saida o texto para estado/navegador/senac_sp.txt (formato em scripts/senac_sp_navegador.py).
// Progresso em window.__senac = { fase, feito, erro }. Criado a 1/12/2026 (pedido do responsável: cobrir Guarulhos e o
// resto do estado turma a turma, em vez do resultado geral).
window.__senac = { fase: "a começar", feito: false, erro: "" };
(async () => {
  const G = "20125";
  const hoje = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10); // horário de Brasília
  const limite = new Date(Date.now() - 3 * 3600e3 + 60 * 86400e3).toISOString().slice(0, 10);
  const limpa = (s) => String(s || "").replace(/<br\s*\/?>/gi, " ").replace(/<[^>]+>/g, " ").replace(/&nbsp;/g, " ")
    .replace(/[|¶\r\n\t]+/g, " ").replace(/\s+/g, " ").trim();
  const dataTxt = (d) => (typeof d === "string" ? d.slice(0, 10)
    : d && d.year ? d.year + "-" + String(d.monthValue).padStart(2, "0") + "-" + String(d.dayOfMonth).padStart(2, "0") : "");
  const json = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(r.status + " " + u.slice(0, 60)); return r.json(); };
  try {
    const linhas = ["#LIDO|" + hoje];
    // frase de gratuidade da página «Bolsas de estudo» (conferida por código no GitHub)
    const g = new DOMParser().parseFromString(await fetch("/bolsas-de-estudo").then((r) => r.text()), "text/html");
    g.querySelectorAll("script,style").forEach((e) => e.remove());
    const gt = g.body.textContent.replace(/\s+/g, " ");
    const gi = gt.indexOf("Sem taxas de matr");
    const oi = gt.indexOf("ordem de inscri");
    linhas.push("#GRATIS|" + limpa(gt.slice(Math.max(0, gi - 100), gi + 300)));
    linhas.push("#ORDEM|" + limpa(gt.slice(Math.max(0, oi - 150), oi + 150)));
    // 1. cursos com bolsa (50 por página)
    const cursos = [];
    for (let start = 0; ; start += 50) {
      window.__senac.fase = "lista de cursos: " + start;
      const j = await json(`/o/senac-curso-services/cursos/${G}/20102?turmasBolsa=true&start=${start}&end=${start + 50}&sort=localized_title_pt_BR_sortable`);
      cursos.push(...(j.cursos || []));
      if (!j.cursos || j.cursos.length < 50 || cursos.length >= (j.total || 0)) break;
    }
    let i = 0, nT = 0;
    const um = async (c) => {
      window.__senac.fase = "cursos: " + (++i) + " de " + cursos.length + " (" + nT + " turmas)";
      const d = await json(`/o/senac-content-services/cursosInfoDetalhe/${G}/${c.articleId}?inscricaoAberta=false&bolsaAberta=true&buscarUnidadesComOferta=true`);
      const us = d.unidadesComOferta || [];
      if (!us.length) return;
      const porCat = {};
      us.forEach((u) => { porCat[u.categoryId] = u; });
      const q = new URLSearchParams({ codigoFTOferta: String(d.codigoFT || c.codigoFT), dataEfetivaOferta: dataTxt(d.dataEfetivaFT || c.dataEfetivaFT),
        categoryIds: Object.keys(porCat).join(","), start: "0", end: "200", bolsaAberta: "true", cursoArticleId: String(c.articleId),
        considerarDataBolsaFutura: "true" });
      const ofertas = await json(`/o/senac-oferta-services/ofertasPorCategoryIds/${G}?` + q);
      const turmas = [];
      for (const o of ofertas) {
        const x = new DOMParser().parseFromString(o.content || "", "text/xml");
        const v = {};
        x.querySelectorAll("dynamic-element").forEach((e) => { const dc = e.querySelector(":scope > dynamic-content"); v[e.getAttribute("name")] = dc ? dc.textContent.trim() : ""; });
        if (v.botaoBolsaOferta !== "true" || v.vagasBolsaOferta !== "true") continue;
        if (!v.dataInicioOferta || v.dataInicioOferta <= hoje) continue;
        if (!v.dataAberturaBolsaOferta || v.dataAberturaBolsaOferta > limite) continue;
        // unidadeCategoryIds vem como texto («40820») ou lista
        const cats = (Array.isArray(o.unidadeCategoryIds) ? o.unidadeCategoryIds : String(o.unidadeCategoryIds || "").split(/[,\s]+/)).map(String);
        const u = cats.map((k) => porCat[k]).find(Boolean) || {};
        turmas.push(["T", c.articleId, v.codigoOferta, u.nomeUnidade || u.nomeUsual || "", u.cidadeUnidade || "", u.bairroUnidade || "",
          [u.enderecoUnidade, u.numEnderecoUnidade].filter(Boolean).join(", "), v.dataInicioOferta, v.dataFimOferta, v.horariosAllOferta,
          v.qtdeTotalVagasPSG, v.dataAberturaBolsaOferta, v.horaAberturaBolsaOferta, v.dtLimiteMatricula,
          v.espacoExterno === "true" ? v.localEspacoExterno : ""].map(limpa).join("|"));
      }
      if (!turmas.length) return;
      nT += turmas.length;
      // «Terei certificado?» (28/12/2026): a resposta não vem na API, só no HTML da página do curso (fechada até se
      // clicar na pergunta). Lê-se o texto entre essa pergunta e a seguinte. Se a página falhar, o campo vai vazio.
      const caminho = String(d.url || c.url || "").replace(/^\/?/, "/").replace(/[?#].*$/, "");
      let cert = "";
      try {
        const pg = new DOMParser().parseFromString(await fetch(caminho).then((r) => (r.ok ? r.text() : "")), "text/html");
        pg.querySelectorAll("script,style").forEach((e) => e.remove());
        const m = pg.body.textContent.replace(/\s+/g, " ").match(/Terei certificado\?\s*(.{0,400}?)\s*(Como me matricular\?|Como vou aprender\?|Quais materiais|Escolha a unidade|$)/);
        cert = m ? m[1].trim() : "";
      } catch (e) { cert = ""; }
      linhas.push(["C", c.articleId, d.title || c.title, c.cargaHorariaTotalFT || d.cargaHorariaTotalFT || "", d.tipoCursoNome || c.tipoCursoNome || "",
        caminho, limpa(d.possoFazerEsseCurso).slice(0, 600),
        limpa(d.oqueVouAprender || d.objetivoComercial).slice(0, 400), limpa(cert).slice(0, 300)].map(limpa).join("|"));
      linhas.push(...turmas);
    };
    const fila = cursos.slice();
    await Promise.all([0, 1, 2, 3, 4, 5].map(async () => {
      while (fila.length) { const c = fila.shift(); try { await um(c); } catch (e) { window.__senac.erro += c.articleId + " "; } }
    }));
    window.__saida = linhas.join("¶");
    window.__senac.fase = "pronto: " + cursos.length + " cursos lidos, " + nT + " turmas, " + window.__saida.length + " caracteres";
    window.__senac.feito = true;
  } catch (e) { window.__senac.erro = String(e); window.__senac.feito = true; }
})();
"a correr: ver window.__senac";
