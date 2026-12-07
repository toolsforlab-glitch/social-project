// Extrator das turmas do SENAR SP, para correr no Chrome do responsável (javascript_tool) numa página de faespsenar.com.br
// (por exemplo /cursos/). Lê a lista de cursos (filter-courses.php, a mesma da página) e o separador «Próximas Turmas» de
// cada curso (single-curso/?id=N), e deixa em window.__saida o texto para estado/navegador/senar_sp.txt (formato em
// scripts/senar_navegador.py). Depois: window.__parte(0), window.__parte(1), ... como no extrator do Senar RS.
window.__senar = { fase: "a começar", feito: false, erro: "" };
(async () => {
  const hoje = new Date().toISOString().slice(0, 10);
  const futura = (d) => { const m = String(d || "").match(/(\d{2})\/(\d{2})\/(\d{4})/); return !!m && (m[3] + "-" + m[2] + "-" + m[1]) > hoje; };
  // cursos que já estão na base: não se manda de novo a linha «C» (lista reescrita por senar_navegador.py)
  let conhecidos = new Set();
  try { conhecidos = new Set((await fetch("https://raw.githubusercontent.com/toolsforlab-glitch/social-project/main/estado/navegador/senar_sp_cursos.txt", { cache: "no-store" })
    .then((r) => (r.ok ? r.text() : ""))).split("\n").map((x) => x.trim()).filter(Boolean)); } catch (e) { /* primeira leitura */ }
  const limpa = (s) => String(s || "").replace(/[|¶\r\n\t]+/g, " ").replace(/[?=&]/g, " ").replace(/\s+/g, " ").trim();
  try {
    const q = new URLSearchParams({ course_name: "", city: "", ocupational_area: "", action_line: "", technical_area: "", limit: "1000", offset: "0" });
    const lista = (await fetch("/wp-content/themes/faesp/functions/sicp/filter-courses.php?" + q).then((r) => r.json())).data;
    const linhas = ["#LIDO|" + new Date().toISOString().slice(0, 10)];
    const g = new DOMParser().parseFromString(await fetch("/cursos/").then((r) => r.text()), "text/html");
    g.querySelectorAll("script,style").forEach((e) => e.remove());
    const gt = g.body.textContent.replace(/\s+/g, " "); const gi = gt.search(/gratuit/i); // 7/12/2026: o site passou a dizer «Valores dos cursos: GRATUITOS.»
    linhas.push("#GRATIS|" + limpa(gt.slice(Math.max(0, gi - 200), gi + 200)));
    let i = 0;
    const um = async (c) => {
      const t = await fetch("/single-curso/?id=" + c.acaoatividade_id).then((r) => r.text());
      const d = new DOMParser().parseFromString(t, "text/html");
      const blk = (n) => [...d.querySelectorAll("[x-show]")].find((e) => new RegExp("item_" + n + "'").test(e.getAttribute("x-show")));
      const b3 = blk(3); const rows = b3 ? [...b3.querySelectorAll("tr")].slice(1) : [];
      window.__senar.fase = "cursos: " + (++i) + " de " + lista.length;
      const futuras = rows.filter((tr) => futura(tr.children[0] ? tr.children[0].textContent : ""));
      if (!futuras.length) return;
      const chE = [...d.querySelectorAll("*")].find((e) => e.children.length == 0 && e.textContent.trim() == "Carga Horária");
      const b1 = blk(1);
      if (!conhecidos.has(String(c.acaoatividade_id))) linhas.push(["C", c.acaoatividade_id, c.titulodocurso, chE ? chE.parentElement.textContent.replace("Carga Horária", "") : "",
        b1 ? [...b1.querySelectorAll("li")].map((x) => x.textContent.trim()).filter(Boolean).join("; ") : "",
        String(c.objetivogeral || "").slice(0, 200)].map(limpa).join("|"));
      for (const tr of futuras) {
        const td = [...tr.children].map((x) => x.textContent.replace(/\s+/g, " ").trim());
        const a = tr.querySelector("a[x-on\\:click]"); const oc = a ? a.getAttribute("x-on:click") : "";
        const gid = (oc.match(/gradeID = '(\d+)'/) || [])[1] || "";
        const dt = (td[0] || "").match(/(\d{2}\/\d{2}\/\d{4}).*?(\d{2}\/\d{2}\/\d{4})/) || [];
        linhas.push(["T", c.acaoatividade_id, gid, dt[1] || "", dt[2] || "", (td[1] || "").replace(/:00(?=\s|$)/g, "").replace(/ até /g, "-").replace("Manhã:", "manhã").replace("Tarde:", "tarde").replace("Noite:", "noite"),
          (td[2] || "").replace(/\s*Endere[çc]o:.*$/, ""), td[3] || ""].map(limpa).join("|"));
      }
    };
    const fila = lista.slice();
    await Promise.all([0, 1, 2, 3].map(async () => { while (fila.length) { const c = fila.shift(); try { await um(c); } catch (e) { window.__senar.erro += c.acaoatividade_id + " "; } } }));
    window.__saida = linhas.join("¶");
    window.__senar.fase = "pronto: " + linhas.filter((l) => l.startsWith("T|")).length + " turmas, " + window.__saida.length +
      " caracteres, " + Math.ceil(window.__saida.length / 18000) + " partes";
    window.__senar.feito = true;
  } catch (e) { window.__senar.erro = String(e); window.__senar.feito = true; }
})();
window.__parte = (n) => {
  document.body.innerHTML = '<pre id="saida"></pre>';
  document.getElementById("saida").textContent = "INICIO" + window.__saida.slice(n * 18000, (n + 1) * 18000) + "FIM";
  return "parte " + n;
};
"a correr: ver window.__senar";
