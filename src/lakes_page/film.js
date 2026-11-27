/* «آبِ رودهای ایران کجا می‌رود؟» (rivers_fa): the Persian paper over Blender's frames. Every word, number and place
   comes from /build/film.json (src/rivers3d.py) and the pins Blender projected for the frame (src/rivers_blender.py);
   nothing is typed here but the layout. window.setFrame(src, prev, mix) puts the 3D frame under the paper;
   window.renderAt(t, pins) draws the moment t; window.renderStill(theme, colours, wall) the two look stills. */
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - clamp(p), 3);
const fa = s => String(s).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
// «٪» on the same side everywhere: Persian digits at the start of a line are read as European numbers by the bidi rules
// and the sign lands on their right; after a letter they are Arabic numbers and it lands on their left (the audit, 26 Nov
// 2026). An Arabic Letter Mark before a line that starts with a digit (or with a {key} that does) makes every one Arabic.
const ALM = "؜";
const bidi = s => /^[{]?[۰-۹0-9]/.test(s) ? ALM + s : s;
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" && k !== "zIndex" && k !== "opacity" ? o[k] + "px" : String(o[k]); return e; }
function marked(parent, s) { s.split(/(\{[^}]*\})/).forEach(p => { if (!p) return; if (p[0] === "{") el("span", "key", parent, p.slice(1, -1)); else parent.appendChild(document.createTextNode(p)); }); }
const SVGNS = "http://www.w3.org/2000/svg";
function svg(tag, attrs, parent) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
const boxOf = e => e.getBoundingClientRect();
const touch = (a, b, pad = 6) => a.left < b.right + pad && b.left < a.right + pad && a.top < b.bottom + pad && b.top < a.bottom + pad;

const NAMES = { gulf: "خلیج فارس و دریای عمان", caspian: "دریای کاسپین", urmia: "دریاچهٔ ارومیه",
  central: "کویرهای فلات مرکزی", east: "هامون‌های مرزِ شرق", karakum: "قره‌قوم (ترکمنستان)" };
const ORDER = ["gulf", "central", "caspian", "east", "urmia", "karakum"];
// which side of its dot each name sits (fixed, so names never jump as the camera moves; overlaps are counted below)
const SIDE = { gulf: "right", oman: "left", caspian: "right", urmia: "right", namak: "left", gavkhouni: "right", bakhtegan: "right",
  kavir: "right", lut: "left", jazmurian: "left", hamun: "left", karakum: "right" };

async function main() {
  const stage = document.getElementById("stage"), bg = document.getElementById("bg"), bgp = document.getElementById("bgprev");
  let F = null;
  try { const r = await fetch("/build/film.json"); if (r.ok) F = await r.json(); } catch (e) { F = null; }
  const SC = F ? F.scenes : [], END = F ? F.end : 1;
  const prog = el("div", null, stage); prog.id = "progress";
  const segs = (SC.length ? SC : [0, 1, 2, 3, 4]).map(() => el("i", null, el("div", "seg", prog)));
  el("div", "tagbar", stage, "ایران");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "sub", stage), sc = el("div", "sc", smc);
  const src = el("div", "sources", stage, "");
  const pins = {};
  if (F) for (const [k, P] of Object.entries(F.places)) pins[k] = { chip: el("div", "pin", stage, P.name), dot: el("div", "dot", stage) };

  // the legend (look stills)
  const leg = el("div", "legend", stage);
  const grid = el("div", "grid", leg), sw = {};
  ORDER.forEach(k => { const it = el("div", "it", grid); sw[k] = el("span", "sw", it); el("span", null, it, NAMES[k]); });
  const wall = el("div", "wall", leg);
  const icon = svg("svg", { width: 70, height: 40, viewBox: "0 0 70 40" }, wall);
  svg("path", { d: "M4 36 L22 30 L40 33 L66 26 L66 8 L40 14 L22 6 L4 14 Z", fill: "#1F5A8C", opacity: 0.9 }, icon);
  el("span", null, wall, "ارتفاعِ دیواره‌ها: آبِ رود");

  // the tally card: one bar of Iran's land, split by where its water ends; each part comes in with its scene
  const TL = F && F.tally ? F.tally : [];
  const tcard = el("div", "tally", stage), tbar = el("div", "tbar", tcard), tparts = [], tlabs = [];
  const tnums = [];
  TL.forEach(x => { tparts.push(el("i", null, tbar)); const l = el("div", "tl", tcard); tnums.push(el("b", "num", l, ALM + fa(x.pct) + "٪"));
    x.name.split(" // ").forEach(n => el("span", null, l, n)); tlabs.push(l); });
  const tnote = el("div", "tnote", tcard, "خاکِ ایران، به جایی که آبش می‌رسد");
  const brk = el("div", "brk", tcard), brkt = el("div", "brkt", tcard, "");
  const chips = [0, 1].map(() => el("div", "chip", stage, ""));
  // the satellite card (the drying-lakes film): the earlier picture, the later one revealed by a wipe from the right
  // (the way a Persian line is read), a third crossfaded in for Urmia's 1405, the year on each side of the line
  const sat = el("div", "sat", stage), satA = el("img", null, sat), satB = el("img", null, sat), satC = el("img", null, sat);
  const satLine = el("i", "satline", sat);
  const satLa = el("div", "satlab", sat), satLb = el("div", "satlab", sat), satLc = el("div", "satlab", sat);
  const PICS = F && F.pics ? F.pics : {};
  async function satLoad(img, key) { if (!key) return; const src = "/build/" + PICS[key].file; if (img.dataset.src !== src) { img.src = src; img.dataset.src = src; await img.decode(); } }
  window.preloadSat = async function () { for (const S of SC) if (S.sat) { const k = S.sat; await satLoad(satA, k.before); await satLoad(satB, k.after); if (k.then) await satLoad(satC, k.then); } };

  await document.fonts.ready;
  const hideAll = () => { [leg, tcard, ...chips, sat].forEach(e => { e.style.display = "none"; });
    Object.values(pins).forEach(P => { P.chip.style.display = P.dot.style.display = "none"; }); };

  function setWords(s, i) {
    const k = s.key + ":" + i;
    if (hc.dataset.k !== k) {
      hc.dataset.k = k; hc.innerHTML = ""; s.title.split(" // ").forEach(x => marked(el("span", "line", hc), bidi(x)));
      sc.innerHTML = ""; (s.small ? s.small.split(" // ") : []).forEach(x => el("span", "s", sc, bidi(x)));
      smc.style.display = s.small ? "flex" : "none";
      // long lines get smaller until they fit the 828 px column (headline 64 -> 46 px, small lines 38 -> 28 px)
      const ls = [...hc.children]; let hf = 64; ls.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (hf > 46 && Math.max(...ls.map(e => e.scrollWidth)) > 768) { hf -= 1; ls.forEach(e => { e.style.fontSize = hf + "px"; e.style.lineHeight = Math.round(hf * 1.4) + "px"; }); }
      const ss = [...sc.children]; let fs = 38; ss.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (fs > 28 && ss.length && Math.max(...ss.map(e => e.scrollWidth)) > 776) { fs -= 1; ss.forEach(e => { e.style.fontSize = fs + "px"; e.style.lineHeight = Math.round(fs * 1.47) + "px"; }); }
      if (ss.length && Math.max(...ss.map(e => e.scrollWidth)) > 776) window.OVERLAP = (window.OVERLAP || 0) + 1;   // still too long
    }
    css(head, { top: 262 }); css(smc, { top: 262 + hc.offsetHeight + 18 });
    return { lines: [...hc.children], smalls: [...sc.children], bottom: 262 + hc.offsetHeight + 18 + (s.small ? smc.offsetHeight : 0) };
  }
  function pin(k, P, a, minY, placed) {
    const p = pins[k];
    if (!P || !(a > 0)) return;
    const [x, y, front] = P;
    const e = clamp((y - minY) / 40) * clamp((1560 - y) / 40) * clamp((x - 30) / 40) * clamp((1050 - x) / 40);
    const vis = front && e > 0;
    css(p.dot, { left: x - 8, top: y - 8, display: vis ? "block" : "none", opacity: a * e });
    p.chip.style.display = vis ? "block" : "none";
    const w = p.chip.offsetWidth, cx = SIDE[k] === "left" ? x - 14 - w : x + 14;
    css(p.chip, { left: cx, top: y - 50, opacity: a * e });
    if (vis) { const b = boxOf(p.chip); placed.forEach(o => { if (touch(b, o)) window.OVERLAP = (window.OVERLAP || 0) + 1; }); placed.push(b);
      if (b.right > 900 && b.bottom > 1100) window.OVERLAP = (window.OVERLAP || 0) + 1; }      // clear of the app's buttons
  }

  window.setFrame = async function (srcUrl, prevUrl, mix) {
    bg.style.display = srcUrl ? "block" : "none";                 // a satellite scene draws on the paper alone
    if (srcUrl && bg.dataset.src !== srcUrl) { bg.src = srcUrl; bg.dataset.src = srcUrl; await bg.decode(); }
    if (prevUrl && mix < 1) { if (bgp.dataset.src !== prevUrl) { bgp.src = prevUrl; bgp.dataset.src = prevUrl; await bgp.decode(); } bgp.style.opacity = (1 - mix).toFixed(3); }
    else bgp.style.opacity = "0";
  };

  window.renderAt = function (t, P) {
    document.documentElement.className = (window.LOOK || F.look) === "dark" ? "dark" : "";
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
    const placed = [boxOf(hc)];
    if (W.smalls.length && smc.style.opacity === "1") placed.push(boxOf(sc));
    (S.pins || []).forEach(([k, at]) => pin(k, P[k], easeOut(seg(dt, at, at + 0.5)), W.bottom + 70, placed));
    // chips: the hook's note on what the walls are, low on the page where the bar will later stand
    (S.chips || []).forEach((c, j) => { const a = easeOut(seg(dt, c.at, c.at + 0.4)); const e = chips[j]; e.textContent = bidi(c.text);
      css(e, { display: a > 0 ? "block" : "none", opacity: a, top: 1430 + 66 * j }); css(e, { left: 984 - e.offsetWidth }); });
    if (TL.length && t >= TL[0].at - 0.5 && S.key !== "end") {
      css(tcard, { display: "block", opacity: easeOut(seg(t, TL[0].at - 0.5, TL[0].at)) });
      // the water scene turns the land's bar into the water's: each part's width moves to the middle of the two official
      // estimates (FAO AQUASTAT 2008 and the national balance), its number cross-fades from the land's percent to both
      const M = S.morph, m = M ? easeOut(seg(dt, M.at, M.at + 1.4)) : 0;
      let acc = 0; const BW = 744;
      TL.forEach((x, j) => { const pct = x.pct + (x.wmid - x.pct) * m, w = BW * pct / 100, grow = easeOut(seg(t, x.at, x.at + 0.8));
        const pal = F.palette[window.LOOK || F.look], col = x.key === "closed" ? pal.central : pal[x.key];
        css(tparts[j], { right: acc, width: Math.max(0, w * grow - 4), background: col });
        tnums[j].textContent = m > 0.5 ? ALM + x.wlabel : ALM + fa(x.pct) + "٪";
        tnums[j].style.opacity = (M ? Math.abs(2 * m - 1) : 1).toFixed(3);
        const lw = tlabs[j].offsetWidth;
        css(tlabs[j], { right: Math.max(0, Math.min(BW - lw, acc + w / 2 - lw / 2)) + 30, opacity: easeOut(seg(t, x.at + 0.4, x.at + 0.9)) });
        acc += w; });
      tnote.textContent = M && m > 0.5 ? M.header : "خاکِ ایران، به جایی که آبش می‌رسد";
      // the tally scene: a bracket over the parts that never reach the ocean
      const B = S.bracket, q = B ? easeOut(seg(dt, B.at, B.at + 0.5)) : 0;
      tnote.style.opacity = (M ? Math.abs(2 * m - 1) : 1 - q).toFixed(3);
      if (B) { const w0 = BW * TL[0].pct / 100; brkt.textContent = bidi(B.text);
        css(brk, { display: "block", left: 30, width: BW - w0 - 4, opacity: q });
        css(brkt, { display: "block", left: 30 + (BW - w0) / 2 - brkt.offsetWidth / 2, opacity: q }); }
      else { brk.style.display = brkt.style.display = "none"; }
      const L = tlabs.filter(e => +e.style.opacity > 0).map(boxOf);
      L.forEach((a, m) => L.forEach((b, n) => { if (n > m && touch(a, b, 4)) window.OVERLAP = (window.OVERLAP || 0) + 1; }));
    }
    if (S.sat) {
      const k = S.sat, A = PICS[k.before], top = W.bottom + 34, maxH = 1640 - top;
      const scale = Math.min(1080 / A.w, maxH / A.h), w = A.w * scale, h = A.h * scale;
      css(sat, { display: "block", left: (1080 - w) / 2, top, width: w, height: h });
      [satA, satB, satC].forEach(im => css(im, { width: w, height: h }));
      satA.src = "/build/" + PICS[k.before].file; satB.src = "/build/" + PICS[k.after].file;
      if (k.then) satC.src = "/build/" + PICS[k.then].file;
      // the wipe: the later picture comes in from the right edge
      const p = easeOut(seg(dt, k.wipe[0], k.wipe[1])), x = w * (1 - p);
      satB.style.clipPath = `inset(0 0 0 ${x.toFixed(1)}px)`;
      css(satLine, { display: p > 0 && p < 1 ? "block" : "none", left: x - 2, height: h });
      const c = k.then ? easeOut(seg(dt, k.then_at[0], k.then_at[1])) : 0;
      satC.style.display = k.then ? "block" : "none"; satC.style.opacity = c.toFixed(3);
      satLa.textContent = bidi(k.before_label); satLb.textContent = bidi(k.after_label); satLc.textContent = k.then ? bidi(k.then_label) : "";
      css(satLa, { left: 16, top: 16, opacity: (1 - p).toFixed(3) });
      css(satLb, { right: 16, top: 16, opacity: (p * (1 - c)).toFixed(3) });
      css(satLc, { right: 16, top: 16, display: k.then ? "block" : "none", opacity: c.toFixed(3) });
    }
    src.textContent = S.sources || ""; src.style.display = S.sources ? "block" : "none";
    if (S.sources && boxOf(src).left < 40) window.OVERLAP = (window.OVERLAP || 0) + 1;      // the line must stay on the page
    return i;
  };

  window.renderStill = function (theme, colours, wallColour) {
    document.documentElement.className = theme === "dark" ? "dark" : "";
    hideAll(); leg.style.display = "block";
    hc.innerHTML = ""; ["آبِ رودهای ایران", "به کجا {می‌رود}؟"].forEach(x => marked(el("span", "line", hc), x));
    sc.innerHTML = ""; el("span", "s", sc, "زمین، به رنگِ جایی که آبش به آن می‌رسد"); smc.style.display = "flex"; smc.style.opacity = "1";
    src.textContent = "HydroSHEDS (WWF) · SRTM15+ · Sentinel-2 cloudless (EOX) · Natural Earth"; src.style.display = "block";
    segs.forEach((e, k) => { e.style.width = k === 0 ? "62%" : "0"; });
    ORDER.forEach(k => { sw[k].style.background = colours[k]; });
    icon.querySelector("path").setAttribute("fill", wallColour);
    css(head, { top: 262 }); css(smc, { top: 262 + hc.offsetHeight + 18 });
    const inside = (e, card, pad) => { const r = document.createRange(); r.selectNodeContents(e); const a = r.getBoundingClientRect(), b = card.getBoundingClientRect();
      return a.left >= b.left + pad - 1 && a.right <= b.right - pad + 1; };
    return [...leg.querySelectorAll(".it, .wall")].filter(e => !inside(e, leg, 20)).length + [...hc.querySelectorAll(".line")].filter(e => !inside(e, hc, 20)).length;
  };
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
