/* «هامون و گودِ زره» (hirmand_fa): the Caspian coast reel's page (src/coastline_page) with a two-line chart (the Hamoun's and
   Gowd-e Zereh's late-spring open water, 1392-1405) in place of the level chart. Every
   word, number and pin comes from /build/film.json (src/coasts_texts.py) and the pins Blender projected for the frame
   (src/coasts_blender.py). Cards sit under the text column (the owner's reading order, 28 Nov 2026): the water columns
   (gauges, beside a person of 1.75 m) and a bar card (two numbers to one scale). window.setFrame(src, prev, mix) puts the
   3D frame under the paper; window.renderAt(t, pins) draws the moment t. */
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - clamp(p), 3);
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" && k !== "zIndex" && k !== "opacity" ? o[k] + "px" : String(o[k]); return e; }
function marked(parent, s) { s.split(/(\{[^}]*\})/).forEach(p => { if (!p) return; if (p[0] === "{") el("span", "key", parent, p.slice(1, -1)); else decimals(parent, p); }); }
function decimals(parent, s) {             // a Persian decimal in Lalezar (Vazirmatn draws «٫» like «/»)
  s.split(/([۰-۹]+٫[۰-۹]+)/).forEach((p, k) => { if (!p) return; if (k % 2) el("span", "dec", parent, p); else parent.appendChild(document.createTextNode(p)); });
  return parent;
}
const SVGNS = "http://www.w3.org/2000/svg";
function svg(tag, attrs, parent) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }

async function main() {
  const stage = document.getElementById("stage"), bg = document.getElementById("bg"), bgp = document.getElementById("bgprev");
  const F = await (await fetch("/build/film.json")).json();
  const SC = F.scenes, END = F.end;

  const prog = el("div", null, stage); prog.id = "progress"; const segs = SC.map(() => el("i", null, el("div", "seg", prog)));
  el("div", "tagbar", stage, F.tag);
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "smallcard", stage), sc = el("div", "sc", smc);
  const src = el("div", "sources", stage, "");
  const chips = []; for (let k = 0; k < 3; k++) chips.push(el("div", "chip", stage, ""));
  const pins = {}; for (const [k, P] of Object.entries(F.places)) pins[k] = { chip: el("div", "pin", stage, P.name), dot: el("div", "dot", stage) };

  // the bar card of a scene: a title and two horizontal bars to one scale (from zero)
  const BAR = {};
  SC.filter(s => s.bars).forEach(s => {
    const b = s.bars, o = { card: el("div", "card", stage), title: decimals(el("div", "cardt", stage), b.title) };
    o.rows = b.items.map(it => ({ bar: el("div", "bar", stage), name: decimals(el("div", "barl", stage), it.name), val: decimals(el("div", "colval", stage), it.label) }));
    BAR[s.key] = o;
  });
  // the water columns of a scene: a year's rain as a depth of water next to a person
  const GAU = {};
  SC.filter(s => s.gauges).forEach(s => {
    const o = { card: el("div", "card", stage), ground: el("div", "ground", stage), pname: el("div", "barl", stage, "یک آدم") };
    o.glass = s.gauges.map(() => { const g = el("div", "glass", stage); el("i", null, g); return g; });
    o.name = s.gauges.map(g => el("div", "colname", stage, g.name));
    o.val = s.gauges.map(g => decimals(el("div", "colval", stage), g.label));
    o.person = svg("svg", { width: 209, height: 600, viewBox: "0 8 220 632" }, stage);     // head top 8 to feet 640: 600 px = 1.75 m (audit 30 Nov)
    o.person.style.zIndex = 4;
    svg("circle", { cx: 110, cy: 52, r: 44, fill: "#4a3a2e" }, o.person);
    svg("path", { d: "M62 118 Q110 100 158 118 L176 330 Q178 350 160 352 L150 352 L142 620 Q141 640 122 640 L116 640 L110 420 L104 640 L98 640 Q79 640 78 620 L70 352 L60 352 Q42 350 44 330 Z", fill: "#4a3a2e" }, o.person);
    GAU[s.key] = o;
  });

  // the date label: the picture's date, changing as Blender crossfades (scene.flip, seconds into the scene; scene.flips
  // for several crossings in a row, with one more date than crossings)
  const dateEl = el("div", "chip light", stage, "");
  dateEl.style.fontSize = "40px"; dateEl.style.lineHeight = "60px";
  // the two-line chart (scene.chart): the Hamoun (blue) and Gowd-e Zereh (red), one point a spring, 1392-1405
  const CH = {};
  SC.filter(s => s.chart).forEach(s => {
    const o = { card: el("div", "card", stage), svg: svg("svg", { width: 828, height: 400 }, stage), labs: [] };
    o.svg.style.zIndex = 4;
    o.axis = svg("line", { stroke: "#b8ab9b", "stroke-width": 2 }, o.svg);
    o.grid = [1000, 2000].map(() => svg("line", { stroke: "#e2d8ca", "stroke-width": 2, "stroke-dasharray": "6 8" }, o.svg));
    o.ham = svg("polyline", { fill: "none", stroke: "#2F6E99", "stroke-width": 6, "stroke-linejoin": "round" }, o.svg);
    o.gowd = svg("polyline", { fill: "none", stroke: "#A03129", "stroke-width": 6, "stroke-linejoin": "round" }, o.svg);
    o.hdots = s.chart.years.map(() => svg("circle", { r: 6, fill: "#2F6E99" }, o.svg));
    o.gdots = s.chart.years.map(() => svg("circle", { r: 6, fill: "#A03129" }, o.svg));
    for (let k = 0; k < 8; k++) o.labs.push(decimals(el("div", "barl", stage), ""));
    CH[s.key] = o;
  });

  await document.fonts.ready;
  const hideAll = () => {
    chips.forEach(e => { e.style.display = "none"; });
    Object.values(BAR).forEach(o => [o.card, o.title, ...o.rows.flatMap(r => [r.bar, r.name, r.val])].forEach(e => { e.style.display = "none"; }));
    Object.values(GAU).forEach(o => { [o.card, o.ground, o.pname, ...o.glass, ...o.name, ...o.val].forEach(e => { e.style.display = "none"; }); o.person.style.display = "none"; });
    Object.values(pins).forEach(P => { P.chip.style.display = P.dot.style.display = "none"; });
    dateEl.style.display = "none";
    Object.values(CH).forEach(o => { o.card.style.display = "none"; o.svg.style.display = "none"; o.labs.forEach(e => { e.style.display = "none"; }); });
  };

  function setWords(s, i) {
    const k = s.key + ":" + i;
    if (hc.dataset.k !== k) {
      hc.dataset.k = k; hc.innerHTML = ""; s.title.split(" // ").forEach(x => marked(el("span", "line", hc), x));
      sc.innerHTML = ""; (s.small ? s.small.split(" // ") : []).forEach((x, j, all) => decimals(el("span", "s" + (s.key === "end" && j === all.length - 1 ? " ask" : ""), sc), x));
      head.style.display = "flex"; smc.style.display = s.small ? "flex" : "none";
      const ls = [...hc.children]; let hf = 64; ls.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (hf > 46 && Math.max(...ls.map(e => e.scrollWidth)) > 768) { hf -= 1; ls.forEach(e => { e.style.fontSize = hf + "px"; e.style.lineHeight = Math.round(hf * 1.4) + "px"; }); }
      const ss = [...sc.children]; let fs = 42; ss.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (fs > 30 && ss.length && Math.max(...ss.map(e => e.scrollWidth)) > 768) { fs -= 1; ss.forEach(e => { e.style.fontSize = fs + "px"; e.style.lineHeight = Math.round(fs * 1.47) + "px"; }); }
      // a line still wider than the column at the smallest size would be cut at the frame's edge (1 Dec stills): flag it
      if (ss.length && Math.max(...ss.map(e => e.scrollWidth)) > 776) window.OVERLAP = (window.OVERLAP || 0) + 1;
      if (Math.max(...ls.map(e => e.scrollWidth)) > 776) window.OVERLAP = (window.OVERLAP || 0) + 1;
    }
    const top = s.key === "end" ? 640 : 262;
    css(head, { top }); css(smc, { top: top + hc.offsetHeight + 18 });
    return { lines: [...hc.children], smalls: [...sc.children], bottom: top + hc.offsetHeight + 18 + (s.small ? smc.offsetHeight : 0) };
  }
  function chip(j, text, x, y, a) {      // x: the chip's right edge
    const c = chips[j]; c.textContent = text; c.className = "chip";
    css(c, { display: a > 0 ? "block" : "none", opacity: a }); css(c, { left: x - c.offsetWidth, top: y });
  }
  function pin(k, P, a, minY) {
    const p = pins[k];
    if (!P || !(a > 0)) return;
    const [x, y, front] = P, vis = front && x > 40 && x < 1040 && y > minY && y < 1525;
    const e = clamp((y - minY) / 12) * clamp((1525 - y) / 40) * clamp((x - 40) / 40) * clamp((1040 - x) / 40);
    css(p.dot, { left: x - 8, top: y - 8, display: vis ? "block" : "none", opacity: a * e });
    // the name above the dot, or below it when the text column leaves no room above (the Hamoun in the hook; audit 2)
    const w = p.chip.offsetWidth || 120, cx = x + 14 + w > 1040 ? x - 14 - w : x + 14, cy = y - 52 > minY ? y - 52 : y + 12;
    css(p.chip, { left: cx, top: cy, display: vis ? "block" : "none", opacity: a * e });
  }
  function touch(list) {                  // no two labels may touch (checked on every frame)
    const r = list.filter(e => e.style.display !== "none" && e.textContent).map(e => e.getBoundingClientRect());
    r.forEach((a, i) => r.forEach((b, k) => { if (k > i && a.left < b.right + 8 && b.left < a.right + 8 && a.top < b.bottom + 4 && b.top < a.bottom + 4) window.OVERLAP = (window.OVERLAP || 0) + 1; }));
  }

  window.setFrame = async function (srcUrl, prevUrl, mix) {
    if (bg.dataset.src !== srcUrl) { bg.src = srcUrl; bg.dataset.src = srcUrl; await bg.decode(); }
    if (prevUrl && mix < 1) { if (bgp.dataset.src !== prevUrl) { bgp.src = prevUrl; bgp.dataset.src = prevUrl; await bgp.decode(); } bgp.style.opacity = (1 - mix).toFixed(3); }
    else bgp.style.opacity = "0";
  };

  window.renderAt = function (t, P) {
    t = clamp(t, 0, END - 1e-6); P = P || {};
    let i = 0; while (i + 1 < SC.length && t >= SC[i + 1].start) i += 1;
    const S = SC[i], dt = t - S.start;
    hideAll();
    segs.forEach((e, k) => { e.style.width = k < i ? "100%" : k === i ? (100 * clamp(dt / S.length)).toFixed(1) + "%" : "0"; });
    const W = setWords(S, i);
    W.lines.forEach((ln, k) => { const p = i === 0 ? 1 : easeOut(seg(dt, 0.08 * k, 0.32 + 0.08 * k)); css(ln, { opacity: (0.12 + 0.88 * p).toFixed(3), transform: `translateY(${(22 * (1 - p)).toFixed(1)}px)` }); });
    // each small line opens its room as it fades in (audit 2: no empty card before the words)
    let open = 0, full = W.smalls.length ? 24 : 0;                     // the card's height once every line is in
    W.smalls.forEach((ln, k) => { const at = S.small_at[Math.min(k, S.small_at.length - 1)], p = easeOut(seg(dt, at - 0.1, at + 0.3)),
      o = easeOut(seg(dt, at - 0.1, at + 0.15)), lh = parseFloat(getComputedStyle(ln).lineHeight);
      open = Math.max(open, o); full += lh;
      css(ln, { opacity: p.toFixed(3), transform: `translateY(${(14 * (1 - p)).toFixed(1)}px)`, maxHeight: (o * lh).toFixed(1) + "px", overflow: "hidden" }); });
    smc.style.opacity = open > 0 ? Math.min(1, 3 * open).toFixed(3) : "0";
    let below = parseFloat(head.style.top) + hc.offsetHeight + 18;
    const drawBars = () => {
      const o = BAR[S.key], b = S.bars, x0 = 96, w = 828, y0 = below + 6, rowh = 96, h = 92 + rowh * b.items.length, p = easeOut(seg(dt, b.at, b.at + 0.5));
      css(o.card, { display: "block", left: x0, top: y0, width: w, height: h, opacity: p });
      css(o.title, { display: "block", right: 1080 - x0 - w + 34, top: y0 + 20, opacity: p });
      const vmax = Math.max(...b.items.map(it => it.v)), namew = 300, barmax = w - 68 - namew - 230;
      b.items.forEach((it, j) => { const r = o.rows[j], y = y0 + 84 + j * rowh, grow = easeOut(seg(dt, b.at + 0.4 + 0.3 * j, b.at + 1.3 + 0.3 * j));
        const right = x0 + w - 34 - namew - 20, len = barmax * it.v / vmax * grow;
        css(r.name, { display: "block", right: 1080 - (x0 + w - 34), top: y + 8, opacity: p, width: namew, textAlign: "right" });
        css(r.bar, { display: "block", left: right - len, width: len, top: y + 6, height: 46, background: it.colour, borderRadius: "10px" });
        css(r.val, { display: "block", fontSize: "34px", lineHeight: "50px" });          // shown first, so its width is measured
        css(r.val, { left: right - len - 16 - r.val.offsetWidth, top: y + 2, color: it.ink || it.colour,          // dark enough to read (audit 2)
          opacity: easeOut(seg(dt, b.at + 1.0 + 0.3 * j, b.at + 1.4 + 0.3 * j)) }); });
      touch(o.rows.flatMap(r => [r.name, r.val]));
      below = y0 + h + 24;
    };
    const drawChart = () => {
      const o = CH[S.key], c = S.chart, x0 = 96, w = 828, y0 = below + 6, h = 500, p = easeOut(seg(dt, c.at, c.at + 0.5));
      css(o.card, { display: "block", left: x0, top: y0, width: w, height: h, opacity: p });
      o.svg.style.display = "block"; css(o.svg, { left: x0, top: y0 + 70, opacity: p });
      const n = c.years.length, vmax = Math.max(...c.ham, ...c.gowd) * 1.05;
      // years run right to left (Persian reading): 1392 at the right, 1405 at the left
      const X = i => w - 130 - (w - 240) * i / (n - 1), Y = v => 330 - 300 * v / vmax;
      o.axis.setAttribute("x1", X(0) + 20); o.axis.setAttribute("x2", X(n - 1) - 20); o.axis.setAttribute("y1", 332); o.axis.setAttribute("y2", 332);
      [1000, 2000].forEach((v, k) => { const g = o.grid[k]; g.setAttribute("x1", X(0) + 20); g.setAttribute("x2", X(n - 1) - 20);
        g.setAttribute("y1", Y(v)); g.setAttribute("y2", Y(v)); });
      const grow = easeOut(seg(dt, c.at + 0.4, c.at + 2.6)), m = Math.max(1, Math.round(n * grow));
      const pts = arr => arr.slice(0, m).map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(" ");
      o.ham.setAttribute("points", pts(c.ham)); o.gowd.setAttribute("points", pts(c.gowd));
      c.ham.forEach((v, i) => { o.hdots[i].setAttribute("cx", X(i)); o.hdots[i].setAttribute("cy", Y(v)); o.hdots[i].style.opacity = i < m ? 1 : 0; });
      c.gowd.forEach((v, i) => { o.gdots[i].setAttribute("cx", X(i)); o.gdots[i].setAttribute("cy", Y(v)); o.gdots[i].style.opacity = i < m ? 1 : 0; });
      const lab = easeOut(seg(dt, c.at + 2.6, c.at + 3.0));
      const yt = y0 + 70 + 344;
      const L = [[c.title, x0 + w - 30, y0 + 18, p, "right", "#2E2118", 32],
                 [c.years[0], x0 + X(0), yt, p, "mid", "#7a6e62", 28], [c.years[7], x0 + X(7), yt, p, "mid", "#7a6e62", 28],
                 [c.years[n - 1], x0 + X(n - 1), yt, p, "mid", "#7a6e62", 28],
                 [c.ham_name, x0 + X(7) - 22, y0 + 70 + Y(c.ham[7]) - 18, lab, "right", "#2F6E99", 32],
                 [c.gowd_name, x0 + X(c.gowd.indexOf(Math.max(...c.gowd))), y0 + 70 + Y(Math.max(...c.gowd)) - 62, lab, "mid", "#A03129", 32],
                 ["۱٬۰۰۰", x0 + X(0) + 30, y0 + 70 + Y(1000) - 20, p, "left", "#7a6e62", 26],
                 ["۲٬۰۰۰", x0 + X(0) + 30, y0 + 70 + Y(2000) - 20, p, "left", "#7a6e62", 26]];
      L.forEach(([text, x, y, a, anchor, col, fs], k) => { const e = o.labs[k]; e.innerHTML = ""; decimals(e, text);
        css(e, { display: "block", fontSize: fs + "px", fontWeight: k === 0 || k >= 4 ? 800 : 700, top: y, opacity: a, color: col });
        if (k >= 4) css(e, { background: "rgba(251, 247, 240, 0.96)", borderRadius: "10px", padding: "0 10px 2px" });
        css(e, { left: anchor === "right" ? x - e.offsetWidth : anchor === "mid" ? x - e.offsetWidth / 2 : x }); });
      touch(o.labs);
      below = y0 + h + 24;
    };
    const drawGauges = () => {
      const o = GAU[S.key], x0 = 96, w = 828, y0 = Math.max(600, below + 6), h = 1500 - y0, p = easeOut(seg(dt, 0.2, 0.8));
      const gy = y0 + h - 150, pxm = 600 / S.person_m, colh = Math.min(640, gy - y0 - 40);
      css(o.card, { display: "block", left: x0, top: y0, width: w, height: h, opacity: p });
      css(o.ground, { display: "block", left: x0 + 40, width: w - 80, top: gy, opacity: p });
      o.person.style.display = "block"; css(o.person, { left: x0 + w - 50 - 209, top: gy - 600, width: 209, height: 600, opacity: p });
      css(o.pname, { display: "block" }); css(o.pname, { left: x0 + w - 50 - 104.5 - o.pname.offsetWidth / 2, top: gy + 16, opacity: p });
      S.gauges.forEach((g, j) => { const cw = 120, x = x0 + w - 50 - 209 - 80 - cw - j * 230, fill = easeOut(seg(dt, 1.0 + 0.5 * j, 2.4 + 0.5 * j)), hh = g.m * pxm;
        css(o.glass[j], { display: "block", left: x, width: cw, top: gy - colh, height: colh, opacity: p });
        css(o.glass[j].firstChild, { height: hh * fill });
        css(o.name[j], { display: "block" }); css(o.name[j], { left: x + cw / 2 - o.name[j].offsetWidth / 2, top: gy + 12, opacity: p });
        css(o.val[j], { display: "block", fontSize: "31px", lineHeight: "42px" });
        css(o.val[j], { left: x + cw / 2 - o.val[j].offsetWidth / 2, top: gy + 64,
          opacity: easeOut(seg(dt, 2.0 + 0.5 * j, 2.4 + 0.5 * j)) }); });
      touch([...o.name, o.pname]); touch(o.val);
    };
    const drawDate = () => {                           // the picture's date, in the column
      let txt = S.date, vis = 1;
      if (S.dates) {                                   // one crossing (scene.flip) or several in a row (scene.flips, the hook)
        let k = 0;
        (S.flips || [S.flip]).forEach(([a, b], j) => { const p = seg(dt, a, b); if (p >= 0.5) k = j + 1; if (p > 0 && p < 1) vis = p < 0.5 ? 1 - 2 * p : 2 * p - 1; });
        txt = S.dates[k];
      }
      dateEl.textContent = txt; dateEl.className = "chip light";
      css(dateEl, { display: "block", opacity: (easeOut(seg(dt, 0.2, 0.6)) * Math.max(0, Math.min(1, vis * 1.6))).toFixed(3) });
      css(dateEl, { left: 984 - dateEl.offsetWidth, top: below });
      below += 80;
    };
    // the column is stacked in the order things come in (audit 2: nothing may appear ABOVE what the viewer is reading);
    // every block keeps its room from the scene's start, so nothing moves
    const blocks = [];
    if (W.smalls.length) blocks.push({ at: S.small_at[0], draw: () => { css(smc, { top: below }); below += full + 24; } });
    const slots = {};
    (S.chips || []).forEach((c, j) => { const k = c.slot || 0; (slots[k] = slots[k] || []).push([c, j]); });
    Object.values(slots).forEach(list => blocks.push({ at: Math.min(...list.map(([c]) => c.at)), draw: () => {
      list.forEach(([c, j]) => { const a = easeOut(seg(dt, c.at, c.at + 0.4)) * (c.until ? 1 - easeOut(seg(dt, c.until, c.until + 0.3)) : 1);
        chip(j, c.text, 984, below, a); });
      below += 66; } }));
    if (S.dates || S.date) blocks.push({ at: 0.2, draw: drawDate });
    if (S.bars) blocks.push({ at: S.bars.at, draw: drawBars });
    if (S.chart) blocks.push({ at: S.chart.at, draw: drawChart });
    if (S.gauges) blocks.push({ at: 0.2, draw: drawGauges });
    blocks.sort((a, b) => a.at - b.at).forEach(b => b.draw());
    (S.pins || []).forEach(k => pin(k, P[k], easeOut(seg(dt, 0.6, 1.0)), below + 14));
    src.textContent = S.sources || ""; src.style.display = S.sources ? "block" : "none";
    if (S.sources && src.getBoundingClientRect().left < 40) window.OVERLAP = (window.OVERLAP || 0) + 1;   // off the frame's edge
    return i;
  };
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
