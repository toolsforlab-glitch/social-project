// SENAI DF, Gratuidade Regimental (Edital 01/2027): lista de cursos gratuitos com as ofertas por escola e turno.
// Corre no Chrome do responsável, numa página de sistemafibra.org.br (o site não responde ao GitHub).
// 12/12/2026: os 80 cursos passaram a uma linha cada (M8); este extrator mantém-nos em dia (cursos novos, ofertas que
// mudam, cursos que saem da lista). Pede a lista com o filtro «PSGR – Cursos Gratuitos» (o mesmo formulário da página)
// e grava, tal como estão escritos (da lista completa, só os cursos do PSGR): nome, tipo (qualificação ou aperfeiçoamento), descrição, requisitos e, por oferta,
// escola, turno e carga horária. A interpretação é feita no GitHub por senai_df_navegador.py.
// Saída em window.__saida; progresso em window.__senaidf = {feito, erro, n}.
(async () => {
  window.__senaidf = { feito: false, erro: "", n: 0 };
  const limpa = (s) => (s || "").replace(/ /g, " ").replace(/\|/g, "/").replace(/\s+/g, " ").trim();
  try {
    // a lista completa (GET) traz o turno certo; a lista filtrada (POST «PSGR – Cursos Gratuitos») escreve «Integral»
    // onde a completa diz «Online» (12/12/2026), por isso usa-se a filtrada só para saber que cursos são do PSGR
    const corpo = new URLSearchParams({ idLocal: "", idArea: "", categoria: "PSGR – Cursos Gratuitos" });
    const filtrada = await (await fetch("/senai/cursos_gratuidade/index.php", { method: "POST", body: corpo, credentials: "omit" })).text();
    const psgr = new Set([...filtrada.matchAll(/id="Curso(\d+)" class="curso/g)].map((m) => m[1]));
    if (psgr.size < 5) throw new Error("a lista filtrada do PSGR veio com menos de 5 cursos (o formulário mudou?)");
    const html = await (await fetch("/senai/cursos_gratuidade/indexCursos.php", { credentials: "omit" })).text();
    const d = new DOMParser().parseFromString(html, "text/html");
    const linhas = ["#LIDO|" + new Date().toISOString().slice(0, 10) + "|https://sistemafibra.org.br/senai/cursos_gratuidade/indexCursos.php"];
    // tipo de curso: os títulos de secção («Qualificação Profissional», «Aperfeiçoamento/Especialização Profissional»)
    let tipo = "";
    const tipos = {};
    for (const el of d.querySelectorAll("body *")) {
      if (!el.children.length && /^(Qualificação Profissional|Aperfeiçoamento\/Especialização Profissional|Iniciação Profissional|Técnicos)$/.test(limpa(el.textContent))) tipo = limpa(el.textContent);
      if (el.classList && el.classList.contains("curso") && /^Curso\d+$/.test(el.id)) tipos[el.id] = tipo;
    }
    for (const c of d.querySelectorAll('div.curso[id^="Curso"]')) {
      const id = c.id.replace("Curso", "");
      if (!psgr.has(id)) continue;
      const bt = d.querySelector('[data-target="#Curso' + id + '"]');
      const ps = c.querySelectorAll("#descCurso" + id + " p");
      const nome = bt ? limpa(bt.textContent.replace("▼", "")) : "";
      if (!nome) continue;
      linhas.push(["C", id, tipos[c.id] || "", nome, limpa(ps[0] && ps[0].textContent), limpa(ps[1] && ps[1].textContent)].join("|"));
      for (const tr of c.querySelectorAll("tr.Desktop")) {
        const td = tr.querySelectorAll("td");
        if (td.length < 3) continue;
        linhas.push(["T", id, limpa(td[0].textContent), limpa(td[1].textContent), limpa(td[2].textContent)].join("|"));
      }
      window.__senaidf.n++;
    }
    if (window.__senaidf.n < 5) throw new Error("a lista veio com menos de 5 cursos (o formulário mudou?)");
    window.__saida = linhas.join("\n");
    window.__senaidf.feito = true;
  } catch (e) {
    window.__senaidf.erro = String(e && e.message || e);
    window.__senaidf.feito = true;
  }
})();
