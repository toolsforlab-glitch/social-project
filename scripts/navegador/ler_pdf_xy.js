// Leitor de PDF com posições (31/12/2026): igual a ler_pdf.js, mas guarda também cada pedaço de texto com a posição
// na página em window.__itens = [{p: página, itens: [[x, y, texto], ...]}] (o texto corrido continua em window.__pdfTexto).
// Serve para tabelas de editais em que as células vazias ou fundidas fazem o texto corrido perder a coluna (ex.: turno
// Matutino/Vespertino/Noturno do Edital nº 48/2026 da SEEDF): a coluna sai do x, a linha do y. Uso: await lerPdfXY(url).
// Leitor de PDF para colar na página (regra T18), sem bibliotecas de fora.
// Uso, na própria página do site (mesma origem do PDF):
//   await lerPdf(url)  ->  devolve o texto, página a página, e guarda-o em window.__pdfTexto
// Lê os objetos do ficheiro, corta cada stream pelo /Length, descomprime FlateDecode com DecompressionStream,
// traduz o texto pelos mapas ToUnicode das fontes e junta as linhas pela posição (Td/TD/Tm/T*).
// Lições: cortar pelo /Length (não até «endstream»); nada de expressões regulares que atravessem o ficheiro inteiro.
// 5/12/2026 (edital do Ceprocamp).
window.lerPdfXY = async function lerPdfXY(url) {
  const buf = new Uint8Array(await (await fetch(url, { credentials: "include" })).arrayBuffer());
  const n = buf.length;
  const latin = (a, b) => { let s = ""; for (let i = a; i < b; i++) s += String.fromCharCode(buf[i]); return s; };
  const findBytes = (str, from) => {
    const c0 = str.charCodeAt(0);
    outer: for (let i = from; i <= n - str.length; i++) {
      if (buf[i] !== c0) continue;
      for (let k = 1; k < str.length; k++) if (buf[i + k] !== str.charCodeAt(k)) continue outer;
      return i;
    }
    return -1;
  };
  // 1) objetos «N G obj ... endobj»
  const objs = {};
  let p = 0;
  while (true) {
    const o = findBytes(" obj", p);
    if (o < 0) break;
    // número e geração antes de « obj»
    let a = o - 1; while (a >= 0 && buf[a] >= 48 && buf[a] <= 57) a--; // geração
    let b = a - 1; while (b >= 0 && buf[b] === 32) b--;
    let c = b; while (c >= 0 && buf[c] >= 48 && buf[c] <= 57) c--;
    const num = parseInt(latin(c + 1, b + 1), 10);
    const st = findBytes("stream", o);
    const eo = findBytes("endobj", o);
    if (eo < 0) break;
    if (st >= 0 && st < eo) {
      let ds = st + 6; if (buf[ds] === 13) ds++; if (buf[ds] === 10) ds++;
      objs[num] = { dict: latin(o + 4, st), dataStart: ds, end: eo };
    } else {
      objs[num] = { dict: latin(o + 4, eo) };
    }
    p = eo + 6;
  }
  const ref = (s, key) => { const m = s.match(new RegExp("/" + key + "\\s+(\\d+)\\s+\\d+\\s+R")); return m ? +m[1] : null; };
  const lenOf = (o) => {
    const m = o.dict.match(/\/Length\s+(\d+)(\s+\d+\s+R)?/);
    if (!m) return null;
    if (m[2]) { const r = objs[+m[1]]; return r ? parseInt(r.dict.trim(), 10) : null; }
    return +m[1];
  };
  const inflate = async (bytes) => {
    const ds = new DecompressionStream("deflate");
    const w = ds.writable.getWriter(); w.write(bytes); w.close();
    const out = new Uint8Array(await new Response(ds.readable).arrayBuffer());
    let s = ""; for (let i = 0; i < out.length; i += 8192) s += String.fromCharCode.apply(null, out.subarray(i, i + 8192));
    return s;
  };
  const streamText = async (num) => {
    const o = objs[num]; if (!o || o.dataStart == null) return "";
    if (o.text != null) return o.text;
    let L = lenOf(o); if (L == null || o.dataStart + L > n) L = o.end - o.dataStart;
    const bytes = buf.subarray(o.dataStart, o.dataStart + L);
    let t;
    if (/FlateDecode/.test(o.dict)) { try { t = await inflate(bytes); } catch (e) { t = ""; } }
    else { t = ""; for (let i = 0; i < bytes.length; i++) t += String.fromCharCode(bytes[i]); }
    o.text = t; return t;
  };
  // streams de objetos (PDF 1.5+): objetos guardados dentro de /Type /ObjStm
  for (const k of Object.keys(objs)) {
    const o = objs[k];
    if (o.dataStart == null || !/\/Type\s*\/ObjStm/.test(o.dict)) continue;
    const t = await streamText(+k);
    const N = +(o.dict.match(/\/N\s+(\d+)/) || [0, 0])[1], F = +(o.dict.match(/\/First\s+(\d+)/) || [0, 0])[1];
    const head = t.slice(0, F).trim().split(/\s+/).map(Number);
    for (let i = 0; i < N; i++) {
      const id = head[2 * i], off = head[2 * i + 1], nxt = i + 1 < N ? head[2 * i + 3] : t.length - F;
      if (!objs[id]) objs[id] = { dict: t.slice(F + off, F + nxt) };
    }
  }
  // 2) mapas ToUnicode
  const hexToStr = (h) => { let s = ""; for (let i = 0; i + 3 < h.length + 0; i += 4) s += String.fromCharCode(parseInt(h.substr(i, 4), 16)); if (h.length === 2) s = String.fromCharCode(parseInt(h, 16)); return s; };
  const cmapCache = {};
  const cmapOf = async (num) => {
    if (cmapCache[num]) return cmapCache[num];
    const t = await streamText(num); const map = {}; let bytesPer = 1;
    const cs = t.match(/<([0-9A-Fa-f]+)>\s*<[0-9A-Fa-f]+>\s*endcodespacerange/); if (cs) bytesPer = cs[1].length / 2;
    for (const blk of t.split("beginbfchar").slice(1)) {
      const body = blk.split("endbfchar")[0]; const re = /<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>/g; let m;
      while ((m = re.exec(body))) map[parseInt(m[1], 16)] = hexToStr(m[2]);
    }
    for (const blk of t.split("beginbfrange").slice(1)) {
      const body = blk.split("endbfrange")[0]; const re = /<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]+>|\[[^\]]*\])/g; let m;
      while ((m = re.exec(body))) {
        const lo = parseInt(m[1], 16), hi = parseInt(m[2], 16);
        if (m[3][0] === "<") { const base = m[3].slice(1, -1); const b0 = parseInt(base.slice(-4), 16); const pre = hexToStr(base.slice(0, -4));
          for (let c = lo; c <= hi; c++) map[c] = pre + String.fromCharCode(b0 + c - lo); }
        else { const arr = m[3].match(/<([0-9A-Fa-f]+)>/g) || []; arr.forEach((x, i) => { map[lo + i] = hexToStr(x.slice(1, -1)); }); }
      }
    }
    return (cmapCache[num] = { map, bytesPer });
  };
  const dictOf = (s) => { const m = s.match(/^\s*(\d+)\s+\d+\s+R\s*$/); return m && objs[+m[1]] ? objs[+m[1]].dict : s; };
  const subDict = (s, key) => { // /Key << ... >>  ou  /Key N 0 R
    const i = s.indexOf("/" + key); if (i < 0) return "";
    let j = i + key.length + 1; while (s[j] === " " || s[j] === "\n" || s[j] === "\r") j++;
    if (s.startsWith("<<", j)) { let d = 0, k = j; for (; k < s.length; k++) { if (s.startsWith("<<", k)) { d++; k++; } else if (s.startsWith(">>", k)) { d--; k++; if (!d) break; } } return s.slice(j, k + 1); }
    const m = s.slice(j).match(/^(\d+)\s+\d+\s+R/); return m && objs[+m[1]] ? objs[+m[1]].dict : "";
  };
  // 3) páginas, por ordem da árvore
  const pages = [];
  const walk = (num, inheritedRes) => {
    const o = objs[num]; if (!o) return; const d = o.dict;
    const res = subDict(d, "Resources") || inheritedRes;
    if (/\/Type\s*\/Pages/.test(d)) { const kids = (d.match(/\/Kids\s*\[([^\]]*)\]/) || [0, ""])[1].match(/(\d+)\s+\d+\s+R/g) || []; kids.forEach((k) => walk(parseInt(k, 10), res)); }
    else if (/\/Type\s*\/Page\b/.test(d)) pages.push({ num, d, res });
  };
  const root = Object.keys(objs).find((k) => /\/Type\s*\/Catalog/.test(objs[k].dict));
  if (root) walk(ref(objs[root].dict, "Pages"), "");
  const decodeStr = (raw, isHex, cm) => {
    let bytes = [];
    if (isHex) { const h = raw.replace(/\s/g, ""); for (let i = 0; i < h.length; i += 2) bytes.push(parseInt(h.substr(i, 2).padEnd(2, "0"), 16)); }
    else { for (let i = 0; i < raw.length; i++) { let ch = raw[i];
      if (ch === "\\") { const nx = raw[++i]; if (/[0-7]/.test(nx)) { let oc = nx; while (oc.length < 3 && /[0-7]/.test(raw[i + 1])) oc += raw[++i]; bytes.push(parseInt(oc, 8)); }
        else bytes.push({ n: 10, r: 13, t: 9, b: 8, f: 12 }[nx] != null ? { n: 10, r: 13, t: 9, b: 8, f: 12 }[nx] : nx.charCodeAt(0)); }
      else bytes.push(ch.charCodeAt(0)); } }
    if (!cm) return String.fromCharCode.apply(null, bytes);
    let s = ""; const bp = cm.bytesPer;
    for (let i = 0; i < bytes.length; i += bp) { let code = 0; for (let k = 0; k < bp; k++) code = code * 256 + (bytes[i + k] || 0); s += cm.map[code] != null ? cm.map[code] : (bp === 1 ? String.fromCharCode(code) : ""); }
    return s;
  };
  const out = [];
  for (const pg of pages) {
    const fontsDict = subDict(pg.res, "Font"); const fonts = {};
    const fre = /\/([^\s\/<>\[\]]+)\s+(\d+)\s+\d+\s+R/g; let fm;
    while ((fm = fre.exec(fontsDict))) { const fd = objs[+fm[2]] ? objs[+fm[2]].dict : ""; const tu = ref(fd, "ToUnicode"); fonts[fm[1]] = tu ? await cmapOf(tu) : null; }
    const cont = pg.d.match(/\/Contents\s*(\[[^\]]*\]|\d+\s+\d+\s+R)/); if (!cont) continue;
    const ids = (cont[1].match(/(\d+)\s+\d+\s+R/g) || []).map((x) => parseInt(x, 10));
    let t = ""; for (const id of ids) t += (await streamText(id)) + "\n";
    let cm = null, line = "", lines = [], y = null; let cx = 0, cy = 0, lx = 0, ly = 0; const itens = [];
    // posição real: matriz do texto (Tm/Td) vezes a matriz da página (cm, com q/Q) — 31/12/2026, PDFs que põem cada letra com cm
    let ctm = [1, 0, 0, 1, 0, 0], pilha = [], tlm = [1, 0, 0, 1, 0, 0], tracos = [], ultimo = null;
    const mul = (m, n) => [m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3], m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3], m[4] * n[0] + m[5] * n[2] + n[4], m[4] * n[1] + m[5] * n[3] + n[5]];
    const emit = (s) => { if (s && s.trim()) { const r = mul(tlm, ctm); itens.push([Math.round(r[4]), Math.round(r[5]), s]); } };
    const re = /\/([^\s\/\[\]()<>]+)\s+[\d.]+\s+Tf|\[((?:\([^)\\]*(?:\\.[^)\\]*)*\)|<[0-9A-Fa-f\s]*>|[^\]])*)\]\s*TJ|\(((?:[^)\\]|\\.)*)\)\s*(?:Tj|'|")|<([0-9A-Fa-f\s]*)>\s*Tj|([-\d.]+)\s+([-\d.]+)\s+(?:Td|TD)|[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+([-\d.]+)\s+([-\d.]+)\s+Tm|T\*|ET|([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+cm|(?<![\w\/])([qQ])(?![\w])|([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+re(?![\w])|([-\d.]+)\s+([-\d.]+)\s+([ml])(?![\w])/g;
    let m;
    while ((m = re.exec(t))) {
      if (m[0] === "ET") { lx = 0; ly = 0; cx = 0; cy = 0; tlm = [1, 0, 0, 1, 0, 0]; continue; }
      if (m[9] != null) { ctm = mul([+m[9], +m[10], +m[11], +m[12], +m[13], +m[14]], ctm); continue; }
      if (m[15] === "q") { pilha.push(ctm.slice()); continue; }
      if (m[15] === "Q") { ctm = pilha.pop() || [1, 0, 0, 1, 0, 0]; continue; }
      // traços (bordas de tabela): retângulos finos e linhas, já com a matriz da página — window.__tracos
      if (m[16] != null) { const a = mul([1, 0, 0, 1, +m[16], +m[17]], ctm), b = mul([1, 0, 0, 1, +m[16] + +m[18], +m[17] + +m[19]], ctm); tracos.push([Math.round(a[4]), Math.round(a[5]), Math.round(b[4]), Math.round(b[5])]); continue; }
      if (m[20] != null) { const a = mul([1, 0, 0, 1, +m[20], +m[21]], ctm); if (m[22] === "l" && ultimo) tracos.push([ultimo[0], ultimo[1], Math.round(a[4]), Math.round(a[5])]); ultimo = [Math.round(a[4]), Math.round(a[5])]; continue; }
      if (m[1]) cm = fonts[m[1]] || null;
      else if (m[2] != null) { const pr = /\(((?:[^)\\]|\\.)*)\)|<([0-9A-Fa-f\s]*)>|(-?[\d.]+)/g; let q; let ss = "";
        while ((q = pr.exec(m[2]))) { if (q[1] != null) ss += decodeStr(q[1], false, cm); else if (q[2] != null) ss += decodeStr(q[2], true, cm); else if (+q[3] < -200) ss += " "; } line += ss; emit(ss); }
      else if (m[3] != null) { const ss = decodeStr(m[3], false, cm); line += ss; emit(ss); }
      else if (m[4] != null) { const ss = decodeStr(m[4], true, cm); line += ss; emit(ss); }
      else if (m[5] != null) { tlm = mul([1, 0, 0, 1, +m[5], +m[6]], tlm); lx += +m[5]; ly += +m[6]; cx = lx; cy = ly; if (Math.abs(+m[6]) > 1) { lines.push(line); line = ""; } else if (+m[5] > 1 && line && !line.endsWith(" ")) line += " "; }
      else if (m[7] != null) { tlm = m[0].trim().split(/\s+/).slice(0, 6).map(Number); lx = +m[7]; ly = +m[8]; cx = lx; cy = ly; const ny = +m[8]; if (y == null || Math.abs(ny - y) > 1) { lines.push(line); line = ""; } else if (line && !line.endsWith(" ")) line += " "; y = ny; }
      else if (m[0] === "T*") { lines.push(line); line = ""; }
    }
    lines.push(line);
    (window.__itens = window.__itens || []).push({ p: out.length + 1, itens });
    (window.__tracos = window.__tracos || []).push({ p: out.length + 1, tracos });
    out.push(lines.map((l) => l.replace(/\s+/g, " ").trim()).filter(Boolean).join("\n"));
  }
  window.__pdfTexto = out.map((x, i) => "=== página " + (i + 1) + " ===\n" + x).join("\n\n");
  return { paginas: pages.length, caracteres: window.__pdfTexto.length };
};
