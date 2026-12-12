// Senac PR – turmas com vagas do Programa Senac de Gratuidade (PSG), lidas no Chrome numa página de www.pr.senac.br.
// (o site recusa o GitHub: 403). Corre com javascript_tool; progresso em window.__senacpr = {feito, erro, n, total};
// o texto final fica em window.__saida (grava-se com o botão do passo 3b da tarefa diária).
//
// Como o site funciona (visto a 2/12/2026): a busca de turmas é um POST a /busca/resultado_busca_turmas.asp
// (página N: ?pg_turm=N) com o formulário da busca; «prgGratuidade=1» é a caixa «Cursos Gratuitos - PSG». O resultado
// depende da unidade guardada na sessão: /cursos/?uep=0 volta a «PARANÁ» (todas as unidades). Cada turma tem página
// própria /cursos/?uep=<unidade>&tc=<turma> (abrir uma muda a unidade da sessão, por isso a lista lê-se primeiro).
//
// Linhas gravadas (campos separados por «|»):
//   #LIDO|AAAA-MM-DD
//   #GRATIS|<frase das páginas com «vaga gratuita»>
//   T|uep|tc|título|unidade|cidade|início|fim|horário|dias|carga|vagas PSG|inscrição de|inscrição até|curso 100% PSG (1/0)|
//     só presencial (1/0)|indisponível (1/0)|requisitos (separados por « ; »)
//   X|uep|tc|curso técnico (1/0)|vagas gratuitas esgotadas, só lista de espera (1/0)  (12/12/2026)
//   P|uep|tc|pede palavra-chave (1/0)|parceiro  (turma de um parceiro; com palavra-chave é fechada e não entra; 12/12/2026)
(async () => {
  const P = window.__senacpr = { feito: false, erro: "", n: 0, total: 0 };
  try {
    const limpa = s => String(s || "").replace(/[|\r\n¶]+/g, " ").replace(/\s+/g, " ").trim();
    const hoje = new Date().toISOString().slice(0, 10);
    await fetch("/cursos/?uep=0", { credentials: "include" });
    const chaves = new Map();
    for (let p = 1; p <= 60; p++) {
      const r = await fetch("/busca/resultado_busca_turmas.asp" + (p > 1 ? "?pg_turm=" + p : ""), {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: "txt_p=&idae=&codlink=NULL&prgGratuidade=1",
      });
      const h = await r.text();
      const antes = chaves.size;
      for (const m of h.matchAll(/cursos\/\?uep=(\d+)&(?:amp;)?tc=(\d+)/g)) chaves.set(m[1] + "-" + m[2], 1);
      if (chaves.size === antes) break;
    }
    const lista = [...chaves.keys()];
    P.total = lista.length;
    if (lista.length < 20) throw new Error("poucas turmas na busca PSG (" + lista.length + ")");

    function ler(h) {
      const d = new DOMParser().parseFromString(h, "text/html");
      d.querySelectorAll("script,style,noscript").forEach(e => e.remove());
      const L = d.body.innerText.split("\n").map(s => s.replace(/\s+/g, " ").trim()).filter(Boolean);
      const at = (re, de = 0) => { for (let i = de; i < L.length; i++) if (re.test(L[i])) return i; return -1; };
      const r = {};
      const io = at(/^Objetivo$/);
      r.titulo = io > 0 ? L[io - 1] : "";
      // 12/12/2026: os cursos técnicos (página «?ehtec=1&…», 79 das 83 turmas que não abriam) não têm «Objetivo»: o
      // nome vem logo depois de «Atenção você está navegando no Senac …», e a carga horária vem depois das datas
      r.tecnico = "0";
      if (!r.titulo) {
        // (entre o aviso e o nome há o texto das janelas do site; o nome é a última linha «TÉCNICO …» antes das datas)
        const idt = at(/^\d{2}\/\d{2}\/\d{4}\s*a\s*\d{2}\/\d{2}\/\d{4}$/);
        let inome = -1;
        for (let k = idt - 1; k >= 0 && k >= idt - 8; k--) if (/^(TÉCNICO|ESPECIALIZAÇÃO TÉCNICA)\b/i.test(L[k])) { inome = k; break; }
        if (idt > 0 && inome >= 0) {
          r.tecnico = "1";
          r.titulo = L[inome];
          r.cidade = L[idt - 1] || "";
          const m = L[idt].match(/(\d{2}\/\d{2}\/\d{4})\s*a\s*(\d{2}\/\d{2}\/\d{4})/);
          r.ini = m[1]; r.fim = m[2];
          r.horario = /\d{1,2}h/.test(L[idt + 1] || "") ? L[idt + 1] : "";
          r.dias = /\b(seg|ter|qua|qui|sex|sáb|sab|dom)\b/i.test(L[idt + 2] || "") ? L[idt + 2] : "";
          const ich = at(/^Carga horária/, idt);
          r.carga = ich >= 0 ? ((L[ich].match(/(\d+)\s*h/) || [])[1] || "") : "";
          r.amostra = "";
        }
      }
      const ic = r.tecnico === "1" ? -1 : at(/^Carga horária/);
      if (r.tecnico !== "1") r.carga = ic >= 0 ? ((L[ic].match(/(\d+)\s*h/) || [])[1] || "") : "";
      if (ic >= 0) {
        r.cidade = L[ic + 1] || "";
        // 2/12/2026: 60 de 209 turmas vieram sem datas (a linha das datas nem sempre é a segunda depois da carga):
        // procura a primeira «dd/mm/aaaa a dd/mm/aaaa» nas 8 linhas seguintes, e o horário e os dias logo depois.
        let id = -1, m = null;
        for (let k = ic + 1; k <= ic + 8 && k < L.length; k++) {
          m = L[k].match(/(\d{2}\/\d{2}\/\d{4})\s*(?:a|até|-)\s*(\d{2}\/\d{2}\/\d{4})/);
          if (m) { id = k; break; }
        }
        r.ini = m ? m[1] : ""; r.fim = m ? m[2] : "";
        const base = id >= 0 ? id : ic + 2;
        r.horario = /\d{1,2}h/.test(L[base + 1] || "") ? L[base + 1] : "";
        r.dias = /\b(seg|ter|qua|qui|sex|sáb|sab|dom)\b/i.test(L[base + 2] || "") ? L[base + 2] : "";
        r.amostra = id >= 0 ? "" : L.slice(ic, ic + 9).join(" / ");
      }
      const it = at(/^trocar cidade$/);
      r.unidade = it > 0 ? L[it - 1] : "";
      const idoc = at(/^Documentos Institucionais$/);
      const req = [];
      if (idoc >= 0) {
        for (let i = idoc + 1; i < L.length && i < idoc + 10; i++) {
          if (L[i].toLowerCase() === r.titulo.toLowerCase() || /^(Regimento Escolar|Unidades Curriculares|C\.H\.)$/.test(L[i]) ||
              /^DOCUMENTOS OBRIGATÓRIOS/i.test(L[i])) break;
          req.push(L[i]);
        }
      }
      r.req = req.join(" ; ");
      r.cursoPsg = L.some(x => /Curso PSG - Programa Senac de Gratuidade/.test(x)) ? "1" : "0";
      const ig = at(/^Programa Senac de Gratuidade$/);
      const iv = ig >= 0 ? at(/^Disponibilidade$/, ig) : -1;
      r.vagas = iv >= 0 && iv - ig <= 2 ? ((L[iv + 1] || "").match(/(\d+)\s*vagas?/) || [])[1] || "" : "";
      // «Disponibilidade / entre na lista de espera»: as vagas gratuitas da turma já foram preenchidas (12/12/2026)
      r.espera = iv >= 0 && iv - ig <= 2 && /lista de espera/i.test(L[iv + 1] || "") ? "1" : "0";
      r.gratis = L.find(x => /vaga gratuita/.test(x)) || "";
      const ip = at(/^período para candidatar-se$/i);
      if (ip >= 0) {
        const a = (L[ip + 1] || "").match(/\d{2}\/\d{2}\/\d{4}/), b = (L[ip + 2] || "").match(/\d{2}\/\d{2}\/\d{4}/);
        r.de = a ? a[0] : ""; r.ate = b ? b[0] : "";
      }
      r.presencial = L.some(x => /Inscrição somente presencial/i.test(x)) ? "1" : "0";
      r.indisp = L.some(x => /inscrição indisponível/i.test(x)) ? "1" : "0";
      // 12/12/2026: «Turma Parceria: <empresa ou prefeitura>» e «Informe a palavra-chave de ativação das inscrições»
      // = turma fechada, só para o público do parceiro (eram 9 em 31 conferidas); não pode ir para o site
      const ipar = L.findIndex(x => /^Turma Parceria\b/i.test(x));
      r.parceria = ipar >= 0 ? L[ipar].replace(/^Turma Parceria:?\s*/i, "") || "sim" : "";
      r.chave = L.some(x => /palavra-chave de ativação/i.test(x)) ? "1" : "0";
      return r;
    }

    const saida = ["#LIDO|" + hoje + "|busca=" + lista.length];
    let gratis = "", amostras = 0;
    let i = 0;
    async function trabalhador() {
      while (i < lista.length) {
        const k = lista[i++];
        const [uep, tc] = k.split("-");
        try {
          let r = {};
          for (let tentativa = 0; tentativa < 3 && !r.titulo; tentativa++) {
            if (tentativa) await new Promise(ok => setTimeout(ok, 1500));
            const h = await fetch("/cursos/?uep=" + uep + "&tc=" + tc, { credentials: "include" }).then(x => x.text());
            r = ler(h);
          }
          if (r.gratis && !gratis) gratis = r.gratis;
          if (!r.titulo) saida.push(["#FALHA", uep, tc, "sem título depois de 3 tentativas"].join("|"));
          if (r.titulo && r.amostra && amostras < 5) { amostras++; saida.push(["#SEMDATA", uep, tc, limpa(r.amostra)].join("|")); }
          if (r.titulo) {
            saida.push(["T", uep, tc, r.titulo, r.unidade, r.cidade, r.ini, r.fim, r.horario, r.dias, r.carga, r.vagas,
              r.de || "", r.ate || "", r.cursoPsg, r.presencial, r.indisp, r.req].map(limpa).join("|"));
            if (r.parceria || r.chave === "1") saida.push(["P", uep, tc, r.chave, r.parceria].map(limpa).join("|"));
            if (r.tecnico === "1" || r.espera === "1") saida.push(["X", uep, tc, r.tecnico, r.espera].join("|"));
          }
        } catch (e) { saida.push(["#FALHA", uep, tc, limpa(e && e.message || e)].join("|")); }
        P.n++;
        await new Promise(r => setTimeout(r, 150));
      }
    }
    await Promise.all([trabalhador(), trabalhador()]);  // 2 em paralelo (2/12/2026: menos pedidos ao mesmo tempo, para não perder turmas)
    saida.splice(1, 0, "#GRATIS|" + limpa(gratis));
    window.__saida = saida.join("\n");
    await fetch("/cursos/?uep=0", { credentials: "include" });
  } catch (e) {
    P.erro = String(e && e.message || e);
  }
  P.feito = true;
})();
