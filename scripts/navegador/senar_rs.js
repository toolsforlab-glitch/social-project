// Extrator da agenda do SENAR RS, para correr no Chrome do responsável (javascript_tool) numa página de www.senar-rs.com.br
// (por exemplo /agenda). Lê todas as turmas (POST /agenda-load-more, como o botão «Ver mais») e a página de cada turma, e
// deixa em window.__saida o texto para estado/navegador/senar_rs.txt (formato em scripts/senar_navegador.py).
// Depois: window.__parte(0), window.__parte(1), ... põem cada pedaço de 18000 caracteres num <pre> da página, para ler
// com get_page_text (as linhas vêm separadas por «¶»). Ver ROTINAS.md, «Senar RS e SP no Chrome».
window.__senar = { fase: "a começar", feito: false, erro: "" };
(async () => {
  const hoje = new Date().toISOString().slice(0, 10);
  const futura = (d) => { const m = String(d || "").match(/(\d{2})\/(\d{2})\/(\d{4})/); return !!m && (m[3] + "-" + m[2] + "-" + m[1]) > hoje; };
  // cursos que já estão na base: não se manda de novo a linha «C» (lista reescrita por senar_navegador.py)
  let conhecidos = new Set();
  try { conhecidos = new Set((await fetch("https://raw.githubusercontent.com/toolsforlab-glitch/social-project/main/estado/navegador/senar_rs_cursos.txt", { cache: "no-store" })
    .then((r) => (r.ok ? r.text() : ""))).split("\n").map((x) => x.trim()).filter(Boolean)); } catch (e) { /* primeira leitura */ }
  const limpa = (s) => String(s || "").replace(/[|¶\r\n\t]+/g, " ").replace(/[?=&]/g, " ").replace(/\s+/g, " ").trim();
  const txt = (t) => {
    const a = t.indexOf('class="agenda-title');
    let b = t.indexOf("c-thumb-4", a); if (b < 0) b = a + 20000;
    const s = t.slice(a, b).replace(/<style[\s\S]*?<\/style>/g, "").replace(/<br\s*\/?>/gi, "\n")
      .replace(/<\/(div|p|li|h\d|span|strong|b|a|td|tr)>/gi, "\n").replace(/<[^>]+>/g, "");
    const e = document.createElement("textarea"); e.innerHTML = s;
    return e.value.split("\n").map((x) => x.replace(/\s+/g, " ").trim()).filter(Boolean).slice(1)
      .join("\n").replace(/\nAgenda\n[\s\S]*$/, "");
  };
  try {
    const tok = document.querySelector('meta[name="csrf-token"]').content;
    const links = new Set();
    let skip = 0;
    for (let k = 0; k < 300; k++) {
      window.__senar.fase = "lista: " + links.size;
      const r = await fetch("/agenda-load-more", { method: "POST", headers: { "X-CSRF-TOKEN": tok, "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ skip: String(skip), cidade: "", titulo: "", datas: "" }) });
      if (!r.ok) throw new Error("agenda-load-more " + r.status);
      const j = await r.json();
      const d = document.createElement("div"); d.innerHTML = j.view;
      const ls = [...d.querySelectorAll('a[href*="agendas/"]')].map((a) => a.href);
      ls.forEach((l) => links.add(l));
      const n = d.querySelectorAll(".agendas-item").length || ls.length;
      skip += n;
      if (j.finish || !n) break;
    }
    const linhas = ["#LIDO|" + new Date().toISOString().slice(0, 10)];
    const o = await fetch("/o-senar").then((r) => r.text());
    const od = new DOMParser().parseFromString(o, "text/html"); od.querySelectorAll("script,style").forEach((e) => e.remove());
    const ot = od.body.textContent.replace(/\s+/g, " "); const oi = ot.indexOf("gratuitas");
    linhas.push("#GRATIS|" + limpa(ot.slice(Math.max(0, oi - 200), oi + 300)));
    const cursos = {};
    let i = 0;
    for (const l of links) {
      window.__senar.fase = "turmas: " + (++i) + " de " + links.size;
      const L = txt(await fetch(l).then((r) => r.text())).split("\n");
      const v = (k) => { const x = L.indexOf(k); return x >= 0 ? L[x + 1] : ""; };
      const ic = L.indexOf("Contato:"), isn = L.indexOf("São necessários"), icp = L.indexOf("Conteúdo Programático");
      const req = [];
      if (isn >= 0) for (let k = isn + 1; k < ic - 1; k++) { if (/participantes:$/.test(L[k])) { k++; continue; } req.push(L[k]); }
      const nome = L[0];
      if (!futura(v("Início:"))) continue;
      linhas.push(["T", l.replace("https://www.senar-rs.com.br/agendas/", ""), nome, v("Carga Horária:"), v("Municipio:"), v("Início:"),
        v("Término:"), v("Mínimo de participantes:"), v("Máximo de participantes:"), ic > 0 ? L[ic - 1] : "", v("Contato:"),
        v("Email:"), req.join(" ; ")].map(limpa).join("|"));
      if (icp >= 0 && !cursos[nome] && !conhecidos.has(limpa(nome))) cursos[nome] = L.slice(icp + 1).join(" ").slice(0, 400);
      await new Promise((r) => setTimeout(r, 200));
    }
    Object.entries(cursos).forEach(([n, c]) => linhas.push(["C", n, c].map(limpa).join("|")));
    window.__saida = linhas.join("¶");
    window.__senar.fase = "pronto: " + links.size + " turmas, " + window.__saida.length + " caracteres, " +
      Math.ceil(window.__saida.length / 18000) + " partes";
    window.__senar.feito = true;
  } catch (e) { window.__senar.erro = String(e); window.__senar.feito = true; }
})();
window.__parte = (n) => {
  document.body.innerHTML = '<pre id="saida"></pre>';
  document.getElementById("saida").textContent = "INICIO" + window.__saida.slice(n * 18000, (n + 1) * 18000) + "FIM";
  return "parte " + n;
};
"a correr: ver window.__senar";
