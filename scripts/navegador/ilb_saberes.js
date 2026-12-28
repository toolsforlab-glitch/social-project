// Saberes (Instituto Legislativo Brasileiro, Senado Federal): cópia da oferta com «Matrículas Abertas» dos cursos sem
// tutoria, para o caso de o site não abrir a partir do GitHub (moodle_abertos.py usa a cópia até 14 dias).
// Corre no Chrome do responsável, numa página de saberes.senado.leg.br. Pedido do responsável (28/12/2026): reler
// esta cópia todas as semanas, na tarefa semanal do Chrome.
// Faz o mesmo que _ler_ilb_direto e detalhes_ilb (moodle_abertos.py): confere as três frases da página inicial, acha
// as ofertas com «Matrículas Abertas» na categoria 134 e lê o «Sumário» de cada curso (objetivo, horas, duração).
// Saída em window.__saida (JSON, o conteúdo de estado/navegador/ilb_saberes.json); progresso em
// window.__ilb = {feito, erro, n, total}. Sem oferta aberta, grava a lista vazia (é normal entre ofertas).
(async () => {
  window.__ilb = { feito: false, erro: "", n: 0, total: 0 };
  window.__saida = "";
  const norm = (s) => (s || "").toLowerCase().replace(/\u00a0/g, " ").replace(/["'“”‘’«»]/g, "")
    .replace(/\s+([,.;:!?)])/g, "$1").replace(/\s+/g, " ").trim();
  const texto = (html) => {
    const d = new DOMParser().parseFromString(html, "text/html");
    d.querySelectorAll("script,style").forEach((e) => e.remove());
    return d.body.textContent.replace(/\u00a0/g, " ").replace(/\s+/g, " ");
  };
  const FRASES = {
    frase_gratuito: "Todos os cursos oferecidos pelo ILB, na modalidade a distância, com e sem tutoria, são sem custo para os alunos.",
    frase_publico: "Nos cursos EaD sem tutoria, podem se matricular servidores dos legislativos federal, estadual, municipal e distrital, dos órgãos conveniados e o público em geral.",
    frase_certificado: "Ao concluir o curso com média superior a 70 (setenta) pontos e decorridos 15 (quinze) dias da matrícula no curso, seu certificado é emitido automaticamente.",
  };
  try {
    const inicio = norm(texto(await (await fetch("/")).text()));
    const saida = {
      _sobre: "Cópia do que a plataforma Saberes (ILB, Senado Federal) mostra, lida no Chrome do responsável pelo extrator scripts/navegador/ilb_saberes.js (tarefa semanal do Chrome). moodle_abertos.py usa esta cópia quando a leitura direta a partir do GitHub falha.",
      lido_em: new Date().toISOString().slice(0, 10),
    };
    for (const k in FRASES) saida[k] = inicio.includes(norm(FRASES[k]));
    saida.ofertas = [];
    const pag = await (await fetch("/course/index.php?categoryid=134")).text();
    const ofertas = [...pag.matchAll(/<a href="[^"]*categoryid=(\d+)"[^>]*>([^<]*oferta[^<]*)<\/a>/gi)];
    if (!ofertas.length) throw new Error("a página dos cursos sem tutoria não mostra nenhuma oferta");
    const vistas = new Set();
    for (const [, cat, nomeBruto] of ofertas) {
      const nome = new DOMParser().parseFromString(nomeBruto, "text/html").body.textContent.replace(/\s+/g, " ").trim();
      if (!/matr[ií]culas\s+abertas/i.test(nome) || vistas.has(cat)) continue;
      vistas.add(cat);
      const lista = await (await fetch("/course/index.php?categoryid=" + cat)).text();
      const todos = [...lista.matchAll(/<a class="propertiesTextColor" href="[^"]*\/course\/view\.php\?id=(\d+)">([^<]+)<\/a>/g)];
      // cada curso aparece duas vezes na lista (28/12/2026: 72 ligações para 36 cursos); fica a primeira de cada id
      const ids = new Set();
      const achados = todos.filter(([, id]) => !ids.has(id) && ids.add(id));
      window.__ilb.total += achados.length;
      const cursos = [];
      for (const [, id, n] of achados) {
        const t = texto(await (await fetch("/course/info.php?id=" + id)).text());
        const obj = t.match(/Objetivo\s+(.*?)\s+Informações Gerais/);
        const horas = t.match(/Carga\s+horária\s*:\s*(\d+)\s*h/i);
        const prazo = t.match(/Duração\s*:\s*(mínima de \d+ dias e máxima de \d+ dias)/i);
        cursos.push({
          id, nome: new DOMParser().parseFromString(n, "text/html").body.textContent.replace(/\s+/g, " ").trim(),
          horas: horas ? String(parseInt(horas[1], 10)) : "", prazo: prazo ? prazo[1] : "",
          objetivo: obj ? obj[1].trim().replace(/^Geral\s+/, "").slice(0, 500) : "",
        });
        window.__ilb.n++;
      }
      saida.ofertas.push({ categoria: cat, nome, cursos });
    }
    window.__saida = JSON.stringify(saida, null, 1);
  } catch (e) {
    window.__ilb.erro = String(e && e.message ? e.message : e);
  }
  window.__ilb.feito = true;
})();
