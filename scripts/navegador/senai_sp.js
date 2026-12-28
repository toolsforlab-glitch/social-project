// Extrator das turmas dos cursos livres gratuitos do SENAI-SP (Gratuidade Regimental), para correr no Chrome do
// responsável (javascript_tool) numa página de www.sp.senai.br (por exemplo /cursos/cursos-livres/0?gratuito=1).
// Porquê o Chrome: o pedido das turmas (POST /cursosturmas/) recusa o GitHub (403); no Chrome funciona, como na página.
// Deixa em window.__saida o texto para estado/navegador/senai_sp.txt (formato em scripts/senai_sp_navegador.py).
// Progresso em window.__senai = { fase, feito, erro }. Criado a 2/12/2026 (pedido do responsável: cobrir Guarulhos e as
// outras cidades de SP turma a turma, em vez do resultado geral C-97c84bf3).
window.__senai = { fase: "a começar", feito: false, erro: "" };
(async () => {
  const hoje = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10); // horário de Brasília
  const limpa = (s) => String(s || "").replace(/[|¶\r\n\t]+/g, " ").replace(/\s+/g, " ").trim();
  const iso = (s) => { const m = String(s || "").match(/(\d{2})\/(\d{2})\/(\d{4})/); return m ? `${m[3]}-${m[2]}-${m[1]}` : ""; };
  const espera = (ms) => new Promise((r) => setTimeout(r, ms));
  const doc = async (u, opts) => {
    const r = await fetch(u, opts);
    if (!r.ok) throw new Error(r.status + " " + u.slice(0, 60));
    return new DOMParser().parseFromString(await r.text(), "text/html");
  };
  try {
    const linhas = ["#LIDO|" + hoje];
    // frase de gratuidade das perguntas frequentes (conferida por código no GitHub)
    const f = await doc("/perguntas-frequentes");
    f.querySelectorAll("script,style").forEach((e) => e.remove());
    const ft = f.body.textContent.replace(/\s+/g, " ");
    const fi = ft.indexOf("cursos livres gratuitos");
    linhas.push("#GRATIS|" + limpa(ft.slice(Math.max(0, fi - 200), fi + 200)));
    // 1. lista de cursos livres com o filtro «Gratuitos» (20 por página)
    const cursos = {}, pares = [];
    const vistos = new Set();
    for (let pag = 1; pag <= 60; pag++) {
      window.__senai.fase = "lista de cursos: página " + pag + " (" + Object.keys(cursos).length + " cursos)";
      const d = await doc("/cursos/cursos-livres/0?gratuito=1&pag=" + pag);
      const ts = [...d.querySelectorAll('a[href^="javascript:openModalTurmas"]')];
      if (!ts.length) break;
      let novos = 0;
      for (const a of ts) {
        const m = a.getAttribute("href").match(/openModalTurmas\('((?:[^'\\]|\\.)*)',\s*'([^']*)',\s*(\d+),\s*(\d+),\s*'([^']*)',\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)/);
        if (!m) continue;
        const [, nome, slug, cursoId, escolaId, estrategia, x1, x2, x3, x4] = m;
        const chave = cursoId + "/" + escolaId + "/" + estrategia;
        if (vistos.has(chave)) continue;
        vistos.add(chave); novos++;
        const card = a.closest(".card");
        const ct = card ? card.textContent.replace(/\s+/g, " ") : "";
        const carga = (ct.match(/Carga horária:\s*(\d+)\s*horas?/i) || [])[1] || "";
        const area = card ? limpa((card.querySelector(".card-body, .card-header") || card).textContent).slice(0, 0) : "";
        if (!cursos[cursoId]) cursos[cursoId] = ["C", cursoId, nome.replace(/\\'/g, "'"), slug, carga, area, estrategia];
        const li = a.closest("li");
        const lt = li ? limpa(li.textContent.replace(/VER TURMAS/gi, "")) : "";
        // «Americana - Parque Residencial Nardini (19) 3471-2600 Av. Brasil, 2801»
        const mm = lt.match(/^(.*?)\s+-\s+([^()]*?)\s*\(\d{2}\)\s*[\d\s-]+\s*(.*)$/) || lt.match(/^(.*?)\s+-\s+(.*?)()$/);
        pares.push({ nome, cursoId, escolaId, estrategia, args: [x1, x2, x3, x4],
          cidade: mm ? mm[1] : lt, bairro: mm ? mm[2] : "", endereco: mm ? mm[3] : "" });
      }
      if (!novos) break;
    }
    // descrição de cada curso (28/12/2026): na lista vem cortada aos 90 caracteres; a página do curso
    // (/curso/<slug>/<id>) tem o texto inteiro, no primeiro «p.card-text». Se a página falhar, o campo vai vazio.
    const filaC = Object.values(cursos);
    let nD = 0;
    await Promise.all([0, 1, 2, 3].map(async () => {
      while (filaC.length) {
        const c = filaC.shift();
        window.__senai.fase = "descrições: " + (++nD) + " de " + Object.keys(cursos).length;
        let desc = "";
        try {
          const pg = await doc("/curso/" + c[3] + "/" + c[1]);
          const p1 = pg.querySelector("p.card-text");
          desc = p1 ? limpa(p1.textContent) : "";
          if (/\.\.\.$/.test(desc)) desc = "";  // texto cortado não serve
        } catch (e) { desc = ""; }
        c.push(desc.slice(0, 900));
        await espera(100);
      }
    }));
    Object.values(cursos).forEach((c) => linhas.push(c.map(limpa).join("|")));
    // 2. turmas de cada curso em cada escola (só presenciais; os a distância ficam de fora por agora)
    const fila = pares.filter((p) => !/dist[âa]ncia|online|ead/i.test(p.estrategia));
    let feitos = 0, nT = 0;
    const um = async (p) => {
      const corpo = new URLSearchParams({ nomeCurso: p.nome, cursoId: p.cursoId, escolaId: p.escolaId, estrategia: p.estrategia,
        bolsa: p.args[0], gratuito: p.args[1], turno: p.args[2], pos: p.args[3] });
      const d = await doc("/cursosturmas/", { method: "POST", body: corpo,
        headers: { "Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest" } });
      for (const c of d.querySelectorAll("div.card.p-1.mb-2")) {
        const txt = c.textContent.replace(/\s+/g, " ");
        const badges = [...c.querySelectorAll(".badge")].map((b) => limpa(b.textContent));
        const vagas = ((badges.find((b) => /Vagas/i.test(b)) || "").match(/\d+/) || [""])[0];
        const modo = badges.find((b) => !/Vagas/i.test(b)) || "";
        const ini = iso((txt.match(/Início\s*(\d{2}\/\d{2}\/\d{4})/) || [])[1]);
        const fim = iso((txt.match(/Fim\s*(\d{2}\/\d{2}\/\d{4})/) || [])[1]);
        if (!ini || ini <= hoje) continue;
        const cols = [...c.querySelectorAll(".row .col-6")].map((e) => limpa(e.textContent));
        const ip = cols.indexOf("Período"), ih = cols.indexOf("Horário");
        const periodo = ip >= 0 && cols[ip + 2] !== undefined ? cols[ip + 2] : "";
        const horario = ih >= 0 && cols[ih + 2] !== undefined ? cols[ih + 2] : "";
        const foot = c.querySelector(".card-footer");
        const ft2 = foot ? limpa(foot.textContent) : "";
        const bolsa = /\bBOLSA\b/.test(ft2) ? "1" : "0";
        const blocos = {};
        c.querySelectorAll("h6").forEach((h) => {
          const k = limpa(h.textContent);
          const box = h.parentElement;
          blocos[k] = limpa(box.textContent).replace(new RegExp("^" + k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")), "").trim();
        });
        const cidadeTurma = limpa((c.querySelector("p.card-text") || {}).textContent || "");
        linhas.push(["T", p.cursoId, p.escolaId, p.cidade, p.bairro, p.endereco, cidadeTurma, modo, vagas, ini, fim, periodo,
          horario, bolsa, ft2.replace(/Reserve sua Vaga/i, "").trim(), (blocos["Observações"] || "").slice(0, 900),
          (blocos["Requisitos"] || "").slice(0, 1200)].map(limpa).join("|"));
        nT++;
      }
    };
    const total = fila.length;
    await Promise.all([0, 1, 2, 3].map(async () => {
      while (fila.length) {
        const p = fila.shift();
        window.__senai.fase = "turmas: " + (++feitos) + " de " + total + " (" + nT + " turmas)";
        try { await um(p); } catch (e) { window.__senai.erro += p.cursoId + "/" + p.escolaId + " "; }
        await espera(150);
      }
    }));
    window.__saida = linhas.join("¶");
    window.__senai.fase = "pronto: " + Object.keys(cursos).length + " cursos, " + total + " pares curso/escola, " + nT +
      " turmas, " + window.__saida.length + " caracteres";
    window.__senai.feito = true;
  } catch (e) { window.__senai.erro = String(e); window.__senai.feito = true; }
})();
"a correr: ver window.__senai";
