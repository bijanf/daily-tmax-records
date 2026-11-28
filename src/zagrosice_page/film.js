/* «برف و یخِ سبلان کجا رفت؟» (zagrosice_fa): the Persian paper over Blender's frames and the GMT maps. Every word, number,
   date and place comes from /build/film.json (src/zagrosice_film.py) and /build/maps/maps.json (src/zagrosice_maps.py);
   nothing is typed here but the layout. window.setFrame(src, prev, mix) puts the 3D frame under the paper;
   window.renderAt(t) draws the moment t; window.OVERLAP counts labels that touched (the compositor refuses them). */
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - clamp(p), 3);
const fa = s => String(s).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
// «٪» and digits on the same side everywhere: a line that starts with a digit gets an Arabic Letter Mark (the audit, 26 Nov)
const ALM = "؜";
const bidi = s => /^[{]?[۰-۹0-9]/.test(s) ? ALM + s : s;
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" && !["zIndex", "opacity"].includes(k) ? o[k] + "px" : String(o[k]); return e; }
function marked(parent, s) { s.split(/(\{[^}]*\})/).forEach(p => { if (!p) return; if (p[0] === "{") el("span", "key", parent, p.slice(1, -1)); else parent.appendChild(document.createTextNode(p)); }); }
const SVGNS = "http://www.w3.org/2000/svg";
function svg(tag, attrs, parent) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
const touch = (a, b, pad = 6) => a.left < b.right + pad && b.left < a.right + pad && a.top < b.bottom + pad && b.top < a.bottom + pad;
const merc = lat => Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360));

const MAPTOP = { rivers: 556, iran: 512 };
const SIDE = { sabalan: "left", takht: "left", damavand: "right", zardkuh: "right", oshtoran: "left", ahvaz: "right", isfahan: "left" };
const CHIPOFF = { takht: [-60, -62], sabalan: [0, -62], zardkuh: [70, 52], oshtoran: [-70, -58] };

async function main() {
  const stage = document.getElementById("stage"), bg = document.getElementById("bg"), bgp = document.getElementById("bgprev");
  const F = await (await fetch("/build/film.json")).json();
  const M = await (await fetch("/build/maps/maps.json")).json();
  const SC = F.scenes, END = F.end, P = F.places;
  el("div", "shade top", stage);
  const prog = el("div", null, stage); prog.id = "progress";
  const segs = SC.map(() => el("i", null, el("div", "seg", prog)));
  el("div", "tagbar", stage, "یخِ کوه‌های ایران");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "sub", stage), sc = el("div", "sc", smc);
  const src = el("div", "sources", stage, "");

  // the wipe's line and the two dates (3D scenes)
  const wline = el("div", "wline", stage);
  const yb = el("div", "year", stage, ""), ya = el("div", "year", stage, "");
  const mchip = el("div", "chip", stage); el("span", "sw", mchip); mchip.appendChild(document.createTextNode("سفید: برف و یخِ اندازه‌گیری‌شده"));
  // the locator: Iran with the mountain's dot
  const loc = el("div", "locator", stage), limg = el("img", null, loc), ldot = el("i", null, loc);
  limg.src = "/build/maps/iran.png";
  const LW = 200, LH = Math.round(200 * M.iran.size[1] / M.iran.size[0]);
  css(limg, { width: LW, height: LH }); css(loc, { left: 54, top: 1236 - LH - 26, width: LW, height: LH });

  // the maps
  const maps = {};
  for (const k of ["rivers", "iran"]) {
    const m = M[k], box = el("div", "map", stage), img = el("img", null, box);
    img.src = `/build/maps/${k}.png`; css(img, { width: m.size[0], height: m.size[1] }); css(box, { top: MAPTOP[k], width: m.size[0], height: m.size[1] });
    const s = svg("svg", { width: m.size[0], height: m.size[1], viewBox: `0 0 ${m.size[0]} ${m.size[1]}` }, box);
    const [w, e, so, n] = m.region;
    const xy = (lon, lat) => [(lon - w) / (e - w) * m.size[0], (merc(n) - merc(lat)) / (merc(n) - merc(so)) * m.size[1]];
    maps[k] = { box, svg: s, xy, top: MAPTOP[k], lines: {}, labs: {}, pins: {}, chips: [] };
  }
  // the locator's dot positions use the Iran map's projection, scaled
  const locXY = (lon, lat) => { const [x, y] = maps.iran.xy(lon, lat); return [x * LW / M.iran.size[0], y * LH / M.iran.size[1]]; };
  // rivers: lines from maps.json, drawn by their length
  const RN = { karun: "کارون", zayandeh: "زاینده‌رود" };
  for (const [k, L] of Object.entries(M.rivers.lines)) {
    const R = maps.rivers, pts = L.line.map(([lon, lat]) => R.xy(lon, lat));
    const d = "M" + pts.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L");
    const halo = svg("path", { d, fill: "none", stroke: "#fbf7f0", "stroke-width": 11, "stroke-linecap": "round", "stroke-linejoin": "round", opacity: 0.9 }, R.svg);
    const line = svg("path", { d, fill: "none", stroke: "#1F5A8C", "stroke-width": 6, "stroke-linecap": "round", "stroke-linejoin": "round" }, R.svg);
    const len = line.getTotalLength();
    for (const p of [halo, line]) { p.style.strokeDasharray = `${len} ${len}`; p.style.strokeDashoffset = len; }
    const mid = pts[Math.floor(pts.length * (k === "karun" ? 0.42 : 0.55))];
    const lab = el("div", "rlab", R.box, RN[k]);
    R.lines[k] = { halo, line, len, lab, mid };
  }
  // pins on both maps
  for (const k of ["rivers", "iran"]) for (const [p, Q] of Object.entries(P)) {
    const [x, y] = maps[k].xy(Q.lon, Q.lat);
    if (x < 0 || y < 0 || x > M[k].size[0] || y > M[k].size[1]) continue;
    const dot = el("div", "dot", maps[k].box), chip = el("div", "pin", maps[k].box, Q.name);
    css(dot, { left: x - 10, top: y - 10 });
    maps[k].pins[p] = { dot, chip, x, y };
  }
  // the chips of the ice map (beside their pins)
  const ichips = [];
  // the tiles card
  const tc = el("div", "tiles", stage);
  const rowsEl = [0, 1].map(() => { const r = el("div", "row", tc); return { r, rh: el("div", "rh", r), cnt: el("div", "cnt", r), strip: el("div", "strip", r), tiles: [] }; });
  const leg = el("div", "leg", tc);
  [["snow", "var(--ice)", "برف و یخ ماند"], ["bare", "var(--bare)", "تقریباً بی‌برف"], ["none", "transparent", "تصویرِ صاف نبود"]].forEach(([c, col, txt]) => {
    const s = el("span", null, leg); const i = el("i", null, s); i.style.background = col;
    if (c === "snow") i.style.boxShadow = "inset 0 0 0 2px rgba(31,90,140,0.45)"; if (c === "none") i.style.border = "2px dashed rgba(46,33,24,0.30)"; s.appendChild(document.createTextNode(txt)); });
  const markEl = el("div", "mark", stage, "");
  let tilesFor = null;

  function buildTiles(S) {
    if (tilesFor === S.key) return;
    tilesFor = S.key;
    S.tiles.rows.forEach((R, i) => {
      const E = rowsEl[i];
      E.rh.textContent = `${fa(R.span[0])} تا ${fa(R.span[1])}`;
      E.cnt.innerHTML = ""; el("b", null, E.cnt, R.bare === 0 ? "هیچ‌کدام" : fa(R.bare)); E.cnt.appendChild(document.createTextNode(` از ${fa(R.n)} تابستان`));     // a real space («هیچ‌کداماز», audit)
      E.strip.innerHTML = ""; E.tiles = [];
      R.tiles.forEach((T, j) => {
        const t = el("div", "t " + (T.km2 === null ? "none" : T.bare ? "bare" : "snow"), E.strip);
        const yl = el("div", "ty", E.strip, fa(String(T.py).slice(2)));
        css(t, { right: j * 54 }); css(yl, { right: j * 54 });
        E.tiles.push({ t, yl, py: T.py });
      });
      css(E.strip, { width: R.tiles.length * 54 });
    });
  }

  let lastScene = null;
  window.setFrame = async (f, p, mix) => {
    const load = (img, s) => new Promise(r => { if (!s) { img.removeAttribute("src"); img.style.display = "none"; return r(); }
      img.style.display = "block"; if (img.getAttribute("src") === s) return r(); img.onload = r; img.onerror = r; img.src = s; });
    await Promise.all([load(bg, f), load(bgp, p)]);
    bgp.style.opacity = p ? String(1 - mix) : "0";
  };

  window.renderAt = (t) => {
    const i = Math.max(0, SC.findIndex(s => t >= s.start && t < s.start + s.length - 1e-6));
    const S = SC[i < 0 ? SC.length - 1 : i], u = t - S.start, inA = easeOut(seg(u, 0, 0.45));
    // the cut: the scene's words fade out in its last quarter second (they blinked off in one frame), except the last
    const outA = i < SC.length - 1 ? 1 - easeOut(seg(u, S.length - 0.25, S.length)) : 1;
    const prevS = i > 0 ? SC[i - 1] : null;
    segs.forEach((g, k) => { g.style.width = (k < i ? 100 : k > i ? 0 : 100 * clamp(u / S.length)) + "%"; });
    if (lastScene !== S.key) {
      hc.innerHTML = ""; S.title.split(" // ").forEach(l => marked(el("span", "line", hc), bidi(l)));
      sc.innerHTML = ""; (S.small || "").split(" // ").filter(x => x).forEach(l => el("span", "s", sc, bidi(l)));
      src.textContent = S.sources || ""; src.style.display = S.sources ? "block" : "none";
      lastScene = S.key;
    }
    head.style.opacity = String(inA); head.style.transform = `translateY(${(1 - inA) * -18}px)`;
    const hb = hc.getBoundingClientRect();
    css(smc, { top: hb.bottom + 16 });
    const lines = [...sc.children];
    // the date line of a wipe flips with the picture: the older date until the line is at the frame's middle, then
    // the newer one (one line in the reading column, not chips at the frame's sides; the viewer's note of 28 Nov)
    if (S.flip) { const L = lines[S.flip.line], txt = bidi(u >= S.flip.at ? S.flip.text : S.small.split(" // ")[S.flip.line]);
      if (L.textContent !== txt) L.textContent = txt; }
    lines.forEach((l, k) => { const at = (S.small_at || [])[k] ?? 0;
      let a = easeOut(seg(u, at, at + 0.5));
      if (S.flip && k === S.flip.line) a *= 1 - 0.75 * Math.max(0, 1 - Math.abs(u - S.flip.at) / 0.14);   // a short dip at the flip
      l.style.display = u >= at ? "block" : "none";              // a line takes room only once it comes in,
      l.style.overflow = "hidden"; l.style.maxHeight = `${56 * easeOut(seg(u, at, at + 0.35))}px`;   // and opens smoothly (it popped the card, motion check)
      l.style.opacity = String(a); l.style.transform = `translateY(${(1 - easeOut(seg(u, at, at + 0.5))) * 12}px)`; });
    smc.style.opacity = lines.length ? String(easeOut(seg(u, (S.small_at || [0])[0], (S.small_at || [0])[0] + 0.5))) : "0";
    src.style.opacity = String(easeOut(seg(u, 0, 0.45)));

    // 3D scenes: the wipe's line; the locator (a picture, there from the first frame, top left beside the title)
    const is3d = !!S.shot, wipeScene = !!S.wipe;
    yb.style.display = ya.style.display = mchip.style.display = "none";
    if (wipeScene) {
      const p = easeOut((u - S.wipe[0]) / (S.wipe[1] - S.wipe[0]));
      const x = (1.02 - 1.04 * p) * 1080;
      wline.style.display = u > S.wipe[0] && u < S.wipe[1] + 0.25 ? "block" : "none";
      css(wline, { left: x - 2.5, opacity: clamp(1 - seg(u, S.wipe[1], S.wipe[1] + 0.25)) });
    } else wline.style.display = "none";
    if (is3d && wipeScene) {
      const site = P[S.shot], [lx, ly] = locXY(site.lon, site.lat);
      css(loc, { left: 54, top: 262 });
      css(ldot, { left: lx - 11, top: ly - 11 }); loc.style.display = "block"; loc.style.opacity = String(inA);
    } else loc.style.display = "none";

    // the tiles card: in the column, directly under the small card (it comes in after the small line)
    if (S.tiles) {
      buildTiles(S);
      css(tc, { top: smc.getBoundingClientRect().bottom + 26 });
      tc.style.display = "block"; tc.style.opacity = String(easeOut(seg(u, S.card_at[0] - 0.2, S.card_at[0] + 0.2)));
      const at = S.card_at;
      rowsEl.forEach((E, r) => {
        E.rh.style.opacity = String(easeOut(seg(u, at[r], at[r] + 0.4)));
        E.tiles.forEach((T, j) => { const a = easeOut(seg(u, at[r] + j * 0.035, at[r] + j * 0.035 + 0.3));
          T.t.style.opacity = T.yl.style.opacity = String(a); T.t.style.transform = `scale(${0.6 + 0.4 * a})`; });
        E.cnt.style.opacity = String(easeOut(seg(u, at[2] + r * 0.3, at[2] + r * 0.3 + 0.4)));
      });
      const mk = (S.mark || [])[0];
      if (mk) {
        markEl.textContent = bidi(mk.text);
        markEl.style.display = "block";      // shown BEFORE it is measured (hidden, its width was 0: the arrow pointed at the wrong year)
        const T = rowsEl[1].tiles.find(x => x.py === mk.py);
        const b = T.t.getBoundingClientRect(), mw = markEl.getBoundingClientRect().width;
        css(markEl, { left: Math.min(1080 - 30 - mw, Math.max(30, b.left + b.width / 2 - mw / 2)), top: b.bottom + 44 });
        markEl.style.display = "block"; markEl.style.opacity = String(easeOut(seg(u, at[3], at[3] + 0.4)));
      } else markEl.style.display = "none";
    } else { tc.style.display = "none"; markEl.style.display = "none"; }

    // the maps
    for (const [k, Mp] of Object.entries(maps)) {
      const on = S.map === k;
      Mp.box.style.display = on ? "block" : "none";
      if (!on) continue;
      // one slow zoom across the scenes that share this map (the end scene goes on where the ice map stopped), and the
      // map comes in only after a 3D scene (the compositor dissolves that 3D frame under it); after a map it is just there
      let j = i; while (j > 0 && SC[j - 1].map === k) j--;
      let runLen = 0; for (let q = j; q < SC.length && SC[q].map === k; q++) runLen += SC[q].length;
      const z = 1 + 0.05 * clamp((t - SC[j].start) / runLen);
      Mp.box.style.transformOrigin = "50% 50%"; Mp.box.style.transform = `scale(${z})`;
      Mp.box.style.opacity = String(prevS && prevS.shot ? easeOut(seg(u, 0, 0.4)) : 1);
      const pinAt = Object.fromEntries((S.pins || []).map(([p, a]) => [p, a]));
      for (const [p, Q] of Object.entries(Mp.pins)) {
        const a = p in pinAt ? easeOut(seg(u, pinAt[p], pinAt[p] + 0.4)) : 0;
        Q.dot.style.opacity = Q.chip.style.opacity = String(a);
        const cw = Q.chip.getBoundingClientRect().width / z;
        css(Q.chip, { left: SIDE[p] === "left" ? Q.x - 22 - cw : Q.x + 22, top: Q.y - 23 });
      }
      if (k === "rivers") for (const [r, L] of Object.entries(Mp.lines)) {
        const d = (S.draw || []).find(x => x[0] === r);
        const p = d ? easeOut(seg(u, d[1], d[2])) : 0;
        for (const path of [L.halo, L.line]) path.style.strokeDashoffset = String(L.len * (1 - p));
        L.lab.style.opacity = String(seg(p, 0.5, 0.9));
        const lw = L.lab.getBoundingClientRect().width / z;
        css(L.lab, { left: r === "karun" ? L.mid[0] + 18 : L.mid[0] - lw / 2, top: r === "karun" ? L.mid[1] - 22 : L.mid[1] + 14 });
      }
      // the ice map's chips beside their pins
      ichips.forEach(c => c.remove()); ichips.length = 0;
      (S.chips || []).forEach(c => { const on = [].concat(c.on), Ps = on.map(p => Mp.pins[p]).filter(x => x); if (!Ps.length) return;
        const Q = { x: Ps.reduce((a, p) => a + p.x, 0) / Ps.length, y: Math.min(...Ps.map(p => p.y)) };       // between two pins: their middle
        const e = el("div", "chip", Mp.box, c.text);
        const [dx, dy] = CHIPOFF[c.on] || [0, -60]; const w = e.getBoundingClientRect().width / z;
        css(e, { left: Q.x - w / 2 + dx, top: Q.y + dy - 24, opacity: easeOut(seg(u, c.at, c.at + 0.4)) }); ichips.push(e); });
      // the end scene: a ring around Oshtorankuh
      if (S.key === "end" && Mp.pins.oshtoran) { const Q = Mp.pins.oshtoran, ph = (u % 1.4) / 1.4;
        Q.dot.style.boxShadow = `0 0 0 4px #fbf7f0, 0 0 0 ${4 + 22 * ph}px rgba(160, 49, 41, ${0.45 * (1 - ph)})`; }
    }
    if (S.map) smc.style.top = (MAPTOP[S.map] + M[S.map].size[1] + 22) + "px";

    // the scene's words fade out together at its end (the maps' pictures stay; their labels go with the words)
    if (outA < 1) {
      const words = [head, smc, src, tc, markEl, loc, ...stage.querySelectorAll(".map .pin, .map .dot, .map .rlab, .map .chip")];
      words.forEach(e => { if (e.style.display !== "none") e.style.opacity = String(parseFloat(e.style.opacity || "1") * outA); });
      if (S.map) for (const L of Object.values(maps.rivers.lines)) { L.line.style.opacity = L.halo.style.opacity = String(S.map === "rivers" ? outA : 1); }
    } else if (S.map === "rivers") for (const L of Object.values(maps.rivers.lines)) { L.line.style.opacity = "1"; L.halo.style.opacity = "0.9"; }

    // overlap check: every visible label against every other (the compositor refuses a frame where any touched)
    const vis = [...stage.querySelectorAll(".pin, .chip, .year, .mark, .rlab, .head .hc, .sub .sc, .tiles, .locator")]
      .filter(e => e.offsetParent !== null && getComputedStyle(e).display !== "none" && parseFloat(getComputedStyle(e).opacity) > 0.05);
    const parentOf = e => e.closest(".tiles") ? "tiles" : null;
    let n = 0;
    for (let a = 0; a < vis.length; a++) for (let b = a + 1; b < vis.length; b++) {
      if (vis[a].contains(vis[b]) || vis[b].contains(vis[a])) continue;
      if (parentOf(vis[a]) && parentOf(vis[a]) === parentOf(vis[b])) continue;
      const cl = [vis[a].className, vis[b].className].sort().join("|");
      if (cl === "mark|tiles") continue;                 // the marked summer sits on its own card by design
      const A = vis[a].getBoundingClientRect(), B = vis[b].getBoundingClientRect();
      if (touch(A, B, 2)) { n++; if (window.DEBUG) console.log("touch", vis[a].className, vis[a].textContent, "|", vis[b].className, vis[b].textContent); }
    }
    window.OVERLAP = (window.OVERLAP || 0) + n;
  };
  window.preload = async () => {
    const imgs = [...document.images].filter(i => i.getAttribute("src"));
    await Promise.all(imgs.map(i => i.complete ? null : new Promise(r => { i.onload = r; i.onerror = r; })));
    await document.fonts.ready;
  };
  window.READY = true;
}
main();
