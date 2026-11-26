/* «یک کوه، دو دنیا» (shomal_fa): the Persian paper over Blender's frames. Every word, number, clock time and pin comes from
   /build/film.json (src/shomal3d.py) and the pins Blender projected for the frame (src/shomal_blender.py); nothing is typed
   here but pixels of the layout. window.setFrame(src, prev, mix) puts the 3D frame under the paper (prev, the last frame of
   the scene before, dissolves out over the first frames); window.renderAt(t, pins) draws the moment t. */
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - clamp(p), 3);
const lerp = (a, b, p) => a + (b - a) * p;
const fa = s => String(s).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" && k !== "zIndex" && k !== "opacity" ? o[k] + "px" : String(o[k]); return e; }
function marked(parent, s) { s.split(/(\{[^}]*\})/).forEach(p => { if (!p) return; if (p[0] === "{") el("span", "key", parent, p.slice(1, -1)); else parent.appendChild(document.createTextNode(p)); }); }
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
  el("div", "tagbar", stage, "شمالِ ایران");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "smallcard", stage), sc = el("div", "sc", smc);
  const src = el("div", "sources", stage, "");
  const chips = []; for (let k = 0; k < 4; k++) chips.push(el("div", "chip", stage, ""));
  const pins = {}; for (const [k, P] of Object.entries(F.places)) pins[k] = { chip: el("div", "pin", stage, P.name), dot: el("div", "dot", stage) };

  // the autumn card: the year's precipitation at Anzali in the four Persian seasons (WMO 1991-2020)
  const autumn = SC.find(s => s.key === "autumn"), SEAS = autumn.seasons.share;
  const acard = el("div", "card", stage), atitle = el("div", "cardt", stage, "انزلی: بارشِ سال در هر فصل");
  const SNAMES = [["spring", "بهار"], ["summer", "تابستان"], ["autumn", "پاییز"], ["winter", "زمستان"]];
  const abars = SNAMES.map(([k]) => el("div", "bar", stage)), alabs = SNAMES.map(([, n]) => el("div", "barl", stage, n));

  // the gauges card: a year's precipitation as a depth of water, next to a person of 1.75 m
  const G = SC.find(s => s.key === "gauges");
  const gcard = el("div", "card", stage), ground = el("div", "ground", stage);
  const glass = G.gauges.map(() => { const g = el("div", "glass", stage); el("i", null, g); return g; });
  // a name with a parenthesis ("تهران (مهرآباد)") puts the parenthesis on a smaller second line, so names never touch
  const gname = G.gauges.map(g => el("div", "colname", stage, g.name.split(" (")[0]));
  const gsub = G.gauges.map(g => el("div", "barl", stage, g.name.includes(" (") ? "(" + g.name.split(" (")[1] : ""));
  const gval = G.gauges.map(g => decimals(el("div", "colval", stage), g.label));
  const person = svg("svg", { width: 220, height: 640, viewBox: "0 0 220 640" }, stage);
  person.style.zIndex = 4;
  svg("circle", { cx: 110, cy: 52, r: 44, fill: "#4a3a2e" }, person);
  svg("path", { d: "M62 118 Q110 100 158 118 L176 330 Q178 350 160 352 L150 352 L142 620 Q141 640 122 640 L116 640 L110 420 L104 640 L98 640 Q79 640 78 620 L70 352 L60 352 Q42 350 44 330 Z", fill: "#4a3a2e" }, person);
  const pname = el("div", "barl", stage, "یک آدم");

  await document.fonts.ready;
  const hideAll = () => { [acard, atitle, ...abars, ...alabs, gcard, ground, ...glass, ...gname, ...gsub, ...gval, pname, ...chips].forEach(e => { e.style.display = "none"; });
    person.style.display = "none"; Object.values(pins).forEach(P => { P.chip.style.display = P.dot.style.display = "none"; }); };

  function setWords(s, i) {
    const k = s.key + ":" + i;
    if (hc.dataset.k !== k) {
      hc.dataset.k = k; hc.innerHTML = ""; s.title.split(" // ").forEach(x => marked(el("span", "line", hc), x));
      sc.innerHTML = ""; (s.small ? s.small.split(" // ") : []).forEach((x, j, all) => decimals(el("span", "s" + (s.key === "hook" && j === all.length - 1 ? " ask" : ""), sc), x));
      head.style.display = "flex"; smc.style.display = s.small ? "flex" : "none";
      const ls = [...hc.children]; let hf = 64; ls.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (hf > 46 && Math.max(...ls.map(e => e.scrollWidth)) > 768) { hf -= 1; ls.forEach(e => { e.style.fontSize = hf + "px"; e.style.lineHeight = Math.round(hf * 1.4) + "px"; }); }
      const ss = [...sc.children]; let fs = 42; ss.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (fs > 30 && ss.length && Math.max(...ss.map(e => e.scrollWidth)) > 768) { fs -= 1; ss.forEach(e => { e.style.fontSize = fs + "px"; e.style.lineHeight = Math.round(fs * 1.47) + "px"; }); }
    }
    const top = s.key === "end" ? 700 : 262;
    css(head, { top }); css(smc, { top: top + hc.offsetHeight + 18 });
    return { lines: [...hc.children], smalls: [...sc.children], bottom: top + hc.offsetHeight + 18 + (s.small ? smc.offsetHeight : 0) };
  }
  function chip(j, text, x, y, a, light = false) {      // x: the chip's right edge
    const c = chips[j]; c.textContent = text; c.className = "chip" + (light ? " light" : "");
    css(c, { display: a > 0 ? "block" : "none", opacity: a }); css(c, { left: x - c.offsetWidth, top: y });
  }
  function pin(k, P, a, minY) {
    const p = pins[k];
    if (!P || !(a > 0)) return;
    const [x, y, front] = P, vis = front && x > 40 && x < 1040 && y > minY && y < 1500;
    // fade in and out over 40 px at the edges of the free band, so a pin never pops as the camera moves it across
    const e = clamp((y - minY) / 40) * clamp((1500 - y) / 40) * clamp((x - 40) / 40) * clamp((1040 - x) / 40);
    css(p.dot, { left: x - 8, top: y - 8, display: vis ? "block" : "none", opacity: a * e });
    const w = p.chip.offsetWidth || 120, cx = x + 14 + w > 1040 ? x - 14 - w : x + 14;
    css(p.chip, { left: cx, top: y - 52, display: vis ? "block" : "none", opacity: a * e });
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
    W.smalls.forEach((ln, k) => { const at = S.small_at[Math.min(k, S.small_at.length - 1)], p = easeOut(seg(dt, at, at + 0.4));
      css(ln, { opacity: p.toFixed(3), transform: `translateY(${(14 * (1 - p)).toFixed(1)}px)` }); });
    smc.style.opacity = W.smalls.length && Math.max(...W.smalls.map(e => +e.style.opacity)) > 0 ? "1" : "0";
    const below = W.bottom + 24;
    (S.chips || []).forEach((c, j) => { const a = easeOut(seg(dt, c.at, c.at + 0.4)) * (c.until ? 1 - easeOut(seg(dt, c.until, c.until + 0.3)) : 1);
      const y = S.key === "hook" ? 1452 : below + 66 * (c.slot || 0); chip(j, c.text, 984, y, a, S.key === "line"); });
    (S.pins || []).forEach(k => pin(k, P[k], easeOut(seg(dt, 0.6, 1.0)), below + 60));
    if (S.key === "autumn") {
      const x0 = 60, w = 840, y0 = 1170, h = 330, p = easeOut(seg(dt, 2.0, 3.0));      // right edge 900: clear of the app's buttons
      css(acard, { display: "block", left: x0, top: y0, width: w, height: h, opacity: p });
      css(atitle, { display: "block", right: 1080 - x0 - w + 34, top: y0 + 18, opacity: p });
      const bw = 150, gap = (w - 68 - 4 * bw) / 3, base = y0 + h - 62, maxh = 190;
      SNAMES.forEach(([k], j) => { const x = x0 + w - 34 - bw - j * (bw + gap), hh = maxh * SEAS[k] / 0.5 * easeOut(seg(dt, 2.4 + 0.15 * j, 3.2 + 0.15 * j));
        css(abars[j], { display: "block", left: x, width: bw, top: base - hh, height: hh, background: k === "autumn" ? "#2F6E99" : "#B9AE9F" });
        css(alabs[j], { display: "block", left: x + bw / 2 - alabs[j].offsetWidth / 2, top: base + 10, opacity: p, color: k === "autumn" ? "#2F6E99" : "#4a3a2e" }); });
    }
    if (S.key === "gauges") {
      const x0 = 60, w = 840, y0 = 600, h = 900, p = easeOut(seg(dt, 0.2, 0.8));      // right edge 900: clear of the app's buttons
      css(gcard, { display: "block", left: x0, top: y0, width: w, height: h, opacity: p });
      const gy = y0 + h - 160, pxm = 600 / G.person_m;                  // pixels a metre: the person is 1.75 m
      css(ground, { display: "block", left: x0 + 40, width: w - 80, top: gy, opacity: p });
      person.style.display = "block"; css(person, { left: x0 + w - 50 - 190, top: gy - 640 * (600 / 640), width: 190, height: 600, opacity: p });
      css(pname, { display: "block", left: x0 + w - 50 - 95 - pname.offsetWidth / 2, top: gy + 16, opacity: p });
      G.gauges.forEach((g, j) => { const cw = 110, x = x0 + w - 50 - 190 - 50 - cw - j * 200, fill = easeOut(seg(dt, 1.0 + 0.5 * j, 2.4 + 0.5 * j)), hh = g.m * pxm;
        css(glass[j], { display: "block", left: x, width: cw, top: gy - 640, height: 640, opacity: p });
        css(glass[j].firstChild, { height: hh * fill });
        css(gname[j], { display: "block", left: x + cw / 2 - gname[j].offsetWidth / 2, top: gy + 12, opacity: p });
        css(gsub[j], { display: gsub[j].textContent ? "block" : "none", fontSize: "24px", lineHeight: "30px", left: x + cw / 2 - gsub[j].offsetWidth / 2, top: gy + 58, opacity: p });
        css(gval[j], { display: "block", fontSize: "31px", lineHeight: "42px", left: x + cw / 2 - gval[j].offsetWidth / 2, top: gy + 92,
          opacity: easeOut(seg(dt, 2.0 + 0.5 * j, 2.4 + 0.5 * j)) }); });
      // no two labels may touch (checked on every frame: the names, the second lines and the values, each row)
      [gname, gsub, gval].forEach(row => { const r = row.filter(e => e.style.display !== "none" && e.textContent).map(e => e.getBoundingClientRect());
        r.forEach((a, i) => r.forEach((b, k) => { if (k > i && a.left < b.right + 8 && b.left < a.right + 8) window.OVERLAP = (window.OVERLAP || 0) + 1; })); });
    }
    src.textContent = S.sources || ""; src.style.display = S.sources ? "block" : "none";
    return i;
  };
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
