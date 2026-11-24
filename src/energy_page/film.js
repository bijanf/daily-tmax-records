/* «ایران، سرزمینِ آفتاب و باد» (energy_fa): window.renderAt(t) draws the frame of time t (seconds) from
   /build/film.json, which src/energy.py writes (every string, every number, the clock, the cues, the camera).
   Nothing is typed here: this file only decides how the film looks. Iran is one picture on a lon/lat grid (EOX
   Sentinel-2 cloudless) with the year's sunshine (Global Solar Atlas) or wind (Global Wind Atlas) glowing on it; the
   photographs move with their depth (src/cycles_depth.py). Every frame is a pure function of t. */
import * as THREE from "/vendor/three.module.min.js";
const L = 96, R = 924, W = 828;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - p, 3);
const easeInOut = p => p * p * (3 - 2 * p);
const bump = p => Math.sin(Math.PI * clamp(p));
const lerp = (a, b, p) => a + (b - a) * p;
const SVGNS = "http://www.w3.org/2000/svg";
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function svg(tag, attrs, parent) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" ? o[k] + "px" : o[k]; return e; }
function marked(parent, s) {
  s.split(/(\{[^}]*\})/).forEach(part => { if (!part) return; if (part[0] === "{") el("span", "key", parent, part.slice(1, -1)); else parent.appendChild(document.createTextNode(part)); });
}
function decimals(parent, s) {                       // a decimal in the display face: Vazirmatn draws «٫» like «/» («۱٫۶» would read as a sixth)
  s.split(/([۰-۹]+٫[۰-۹]+)/).forEach((part, k) => { if (!part) return; if (k % 2) el("span", "dec", parent, part); else parent.appendChild(document.createTextNode(part)); });
  return parent;
}
function fit(nodes, limit, floor) {
  if (!nodes.length) return;
  let size = parseFloat(getComputedStyle(nodes[0]).fontSize);
  const wide = () => Math.max(...nodes.map(n => n.scrollWidth));
  while (wide() > limit && size > floor) { size -= 1; nodes.forEach(n => css(n, { fontSize: size + "px", lineHeight: Math.round(size * (n.classList.contains("line") ? 1.36 : 1.4)) + "px" })); }
}
const show = (e, p) => { e.style.opacity = clamp(p).toFixed(3); };
const full = () => ({ width: 1080, height: 1920, viewBox: "0 0 1080 1920" });
function keyed(keys, t) {                            // keyframes [t, ...values]: eased between neighbours
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 0; i + 1 < keys.length; i++) {
    const a = keys[i], b = keys[i + 1];
    if (t <= b[0]) { const p = easeInOut(seg(t, a[0], b[0])); return a.slice(1).map((v, k) => lerp(v, b[k + 1], p)); }
  }
  return keys[keys.length - 1].slice(1);
}
function pathOf(pts) { return pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join(""); }
const COL = { gold: "#F2B544", goldf: "#C98A12", cyan: "#5CE1E6", cyanf: "#0F8C9A", red: "#FF5A3C", ink: "#F5F1E8", dim: "#B9C2D2" };
const SCRIM = "6,9,18";
const KEY = { sun: "gold", heat: "red", wind: "cyan", square: "gold", sabalan: "red", today: "gold" };   // the headline's highlight
const LOW = { wind: true, today: true };             // the headline under the photograph's subject
const NIGHT = "brightness(.66) saturate(.85) contrast(1.06)";   // the picture of Iran at night strength

async function main() {
  const stage = document.getElementById("stage");
  const F = await (await fetch("/build/film.json")).json();
  const END = F.end, Wd = F.words, Q = F.cues, M = F.map, PENDING = [];

  // ── the night behind everything: two slow lights by the clock ──
  const sky = el("canvas", "abs", stage); sky.width = 1080; sky.height = 1920; css(sky, { left: 0, top: 0 });
  const sk = sky.getContext("2d");
  function drawSky(T) {
    sk.clearRect(0, 0, 1080, 1920);
    const lamp = (x, y, r, c) => { const g = sk.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${c},0.20)`); g.addColorStop(1, `rgba(${c},0)`); sk.fillStyle = g; sk.fillRect(x - r, y - r, 2 * r, 2 * r); };
    lamp(230 + 120 * Math.sin(2 * Math.PI * T / 37), 560 + 90 * Math.cos(2 * Math.PI * T / 29), 760, "90,120,200");
    lamp(860 + 110 * Math.cos(2 * Math.PI * T / 41), 1330 + 100 * Math.sin(2 * Math.PI * T / 33), 720, "200,140,60");
  }

  async function image(file) { const im = new Image(); im.src = "/build/" + file; await im.decode(); return im; }
  function texture(im) {
    const t = new THREE.Texture(im); t.flipY = false; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; return t;
  }
  const SHOT = {};
  for (const [k, v] of Object.entries(F.photos)) {
    const im = await image(v.file);
    const dp = await image(v.file.replace("photo_", "depth_").replace(".jpg", ".png")).catch(() => null);
    SHOT[k] = { im, dp };
  }
  // a still that moves like a shot: the near things (white in the depth) slide against the far ones as the camera drifts
  const DEPTH_FS = `
    precision highp float;
    uniform sampler2D tImg, tDepth;
    uniform vec2 uShift;
    uniform float uZoom;
    out vec4 colour;
    void main() {
      vec2 uv = vec2(gl_FragCoord.x / 1080.0, 1.0 - gl_FragCoord.y / 1920.0), c = vec2(0.5, 0.44);
      vec2 p = (uv - c) / uZoom + c;
      float d = texture(tDepth, p).r;
      vec2 q = p + uShift * (d - 0.45);
      d = texture(tDepth, q).r; q = p + uShift * (d - 0.45);
      colour = vec4(texture(tImg, clamp(q, 0.002, 0.998)).rgb, 1.0);
    }`;
  function photo(b, key) {                           // a photograph to the edges of the frame; the camera moves in slowly
    const P = F.photos[key], T = SHOT[key];
    let im, cam = null;
    if (T.dp) {
      const ren = new THREE.WebGLRenderer({ antialias: false, alpha: false, preserveDrawingBuffer: true });
      ren.setPixelRatio(1); ren.setSize(1080, 1920); ren.outputColorSpace = THREE.LinearSRGBColorSpace;
      const mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, fragmentShader: DEPTH_FS,
        vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }",
        uniforms: { tImg: { value: texture(T.im) }, tDepth: { value: texture(T.dp) }, uShift: { value: new THREE.Vector2() }, uZoom: { value: 1 } } });
      const scene = new THREE.Scene(), eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
      scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
      im = ren.domElement; im.className = "abs"; b.appendChild(im);
      cam = (z, u) => { mat.uniforms.uZoom.value = z + 0.035; mat.uniforms.uShift.value.set(0.030 * (2 * u - 1), -0.010 * (2 * u - 1)); ren.render(scene, eye); };
    } else { im = el("img", "abs", b); im.src = "/build/" + P.file; PENDING.push(im.decode().catch(() => {})); }
    css(im, { left: 0, top: 0, width: 1080, height: 1920, objectFit: "cover", transformOrigin: "50% 44%", opacity: "0", filter: P.tone || "brightness(.97) contrast(1.06)" });
    return { credit: P.credit, what: P.what || "", el: im,
             show(alpha, u) { const z = lerp(P.zoom[0], P.zoom[1], clamp(u)); im.style.opacity = clamp(alpha).toFixed(3);
               if (cam) { if (alpha > 0) cam(z, clamp(u)); } else im.style.transform = `scale(${z.toFixed(4)})`; } };
  }
  function motes(b, o = {}) {                        // specks in the light that drift by the clock (dust, wind, heat)
    const cv = el("canvas", "abs", b); cv.width = 1080; cv.height = 1920; css(cv, { left: 0, top: 0 });
    const c2 = cv.getContext("2d"), col = o.colour || "#FFE3C0", sx = o.vx || 1, sy = o.vy || 1;
    let sd = o.seed || 4711; const rn = () => (sd = (Math.imul(sd, 1664525) + 1013904223) >>> 0) / 4294967296;
    const M = Array.from({ length: o.n || 64 }, () => ({ x: rn() * 1080, y: 420 + rn() * 800, r: 1.2 + 3.2 * Math.pow(rn(), 2.2), a: 0.05 + 0.2 * rn(), vx: (6 + 16 * rn()) * sx, vy: -(3 + 9 * rn()) * sy, ph: rn(), per: 3 + 5 * rn() }));
    return t => { c2.clearRect(0, 0, 1080, 1920);
      for (const m of M) { const x = ((m.x + m.vx * t) % 1080 + 1080) % 1080, y = 420 + ((m.y - 420 + m.vy * t) % 800 + 800) % 800;
        c2.globalAlpha = m.a * (0.55 + 0.45 * Math.sin(2 * Math.PI * (t / m.per + m.ph))); c2.fillStyle = col;
        c2.beginPath(); c2.arc(x, y, m.r, 0, 6.2832); c2.fill(); } };
  }
  function scrims(b, top, bottom, strong = 0.80) {   // the fades the type stands on
    const a = top ? css(el("div", "abs", b), { left: 0, top: 0, width: 1080, height: top, background: `linear-gradient(180deg, rgba(${SCRIM},.92) 0, rgba(${SCRIM},.70) 58%, rgba(${SCRIM},0) 100%)` }) : null;
    const c = bottom ? css(el("div", "abs", b), { left: 0, top: bottom, width: 1080, height: 1920 - bottom, background: `linear-gradient(180deg, rgba(${SCRIM},0) 0, rgba(${SCRIM},${strong}) ${Math.round(100 * 240 / (1920 - bottom))}%, rgba(${SCRIM},.95) 100%)` }) : null;
    return [a, c];
  }

  // ── the camera: every picture placed by its corners in degrees; one view moves them all ──
  // a view is [lon, lat of the anchor point, log10 of screen px per degree of latitude, anchor x, y]
  const COS0 = Math.cos(F.lat0 * Math.PI / 180), TX = M.tex;
  function geo(b, layers) {                          // layers: [name, file, [W, S, E, N], natural width, height]
    const Ls = {}, list = [];
    for (const [name, file, bb, w, h] of layers) {
      const im = css(el("img", "abs", b), { left: 0, top: 0, width: w, height: h, transformOrigin: "0 0" }); im.src = "/build/" + file;
      PENDING.push(im.decode().catch(() => {})); Ls[name] = im; list.push({ im, bb, w, h });
    }
    let V = { lon: 0, lat: 0, z: 1, ax: 0, ay: 0 };
    return { L: Ls,
      view(v) { V = { lon: v[0], lat: v[1], z: Math.pow(10, v[2]), ax: v[3], ay: v[4] };
        for (const o of list) { const [W0, S0, E0, N0] = o.bb, x = V.ax + (W0 - V.lon) * COS0 * V.z, y = V.ay + (V.lat - N0) * V.z;
          o.im.style.transform = `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) scale(${((E0 - W0) * COS0 * V.z / o.w).toFixed(6)}, ${((N0 - S0) * V.z / o.h).toFixed(6)})`; } },
      at(lat, lon) { return { x: V.ax + (lon - V.lon) * COS0 * V.z, y: V.ay + (V.lat - lat) * V.z }; },
      z() { return V.z; } };
  }
  const traced = (map, rings) => rings.map(r => pathOf(r.map(([lo, la]) => { const p = map.at(la, lo); return [p.x, p.y]; })) + "Z").join("");
  function iranMap(b, glow) {                        // the picture of Iran, a glow on it, its border
    const layers = [["tex", TX.file, TX.bounds, TX.w, TX.h]];
    if (glow) layers.push(["glow", glow.file, TX.bounds, TX.w, TX.h]);
    const map = geo(b, layers);
    map.L.tex.style.filter = NIGHT;
    const sv = svg("svg", full(), b);
    const border = svg("path", { fill: "none", stroke: "rgba(255,240,220,.72)", "stroke-width": 2.5, "stroke-linejoin": "round" }, sv);
    return { map, sv, border, draw() { border.setAttribute("d", traced(map, M.iran)); } };
  }
  function legend(b, g, label, stops) {              // a colour bar with its unit and three ticks
    const bar = css(el("div", "abs", b), { left: 620, top: 1336, width: 300, height: 16, borderRadius: "8px", background: `linear-gradient(90deg, ${stops})`, boxShadow: "0 0 0 1.5px rgba(255,255,255,.25)" });
    const name = css(el("div", "label", b, label), { top: 1282 });
    const ticks = g.legend.map(([v, s]) => css(el("div", "tick", b, s), { top: 1356 }));
    return { all: [bar, name, ...ticks], prep() { g.legend.forEach(([v], k) => css(ticks[k], { left: 620 + 300 * (v - g.legend[0][0]) / (g.legend[g.legend.length - 1][0] - g.legend[0][0]) - ticks[k].offsetWidth / 2 })); css(name, { left: 920 - name.offsetWidth }); } };
  }
  function dotted(b, s, colour, cls) {               // a chip beside a place, with its dot
    const c = css(el("div", "chip " + (cls || ""), b, s), {});
    c.dot = css(el("div", "abs", b), { width: 22, height: 22, borderRadius: "50%", background: colour, boxShadow: `0 0 0 4px #fff, 0 0 24px 8px ${colour}` });
    return c;
  }
  function place(c, p, dx, dy, a) { css(c.dot, { left: p.x - 11, top: p.y - 11, opacity: a.toFixed(3) }); css(c, { left: p.x + dx(c), top: p.y + dy, opacity: a.toFixed(3) }); }
  const ring = (d, t) => { d.style.scale = (1 + 0.18 * Math.sin(2 * Math.PI * t / 1.2)).toFixed(3); };

  function headOf(root, title, small, side, low, askLast) {
    const head = el("div", "head k-" + side + (low ? " low" : ""), root);
    const lines = title.split(" // ").map(s => { const ln = el("span", "line", head); marked(ln, s); return ln; });
    const parts = small ? small.split(" // ") : [];
    const smalls = parts.map((s, k) => decimals(el("span", "small" + (/[؟?]$/.test(s) || (askLast && k === parts.length - 1) ? " ask" : ""), head), s));
    return { head, lines, smalls };
  }
  function frame(sc) {
    const root = el("div", "scene", stage), heads = [];
    if (sc.before) heads.push(headOf(root, sc.before, sc.before_small || "", KEY[sc.key], false, false));
    heads.push(headOf(root, sc.title, sc.small, KEY[sc.key], !!LOW[sc.key], sc.key === "today"));
    const body = css(el("div", "abs", root), { inset: "0" });
    const src = el("div", "sources", root, sc.source);
    return { root, heads, body, src };
  }

  // ── 1: Iran glowing with a year of sunshine ──
  function sun(sc) {
    const f = frame(sc), b = f.body, q = Q.sun, K = Wd.sun;
    const I = iranMap(b, M.sun);
    I.border.style.filter = `drop-shadow(0 0 8px ${COL.gold})`;
    const name = css(el("div", "abs place", b, K.place), { transformOrigin: "50% 50%" });   // the place's name, large, from frame 0
    scrims(b, 760, 1300);
    const lg = legend(b, M.sun, K.legend, "rgb(150,40,10), rgb(236,98,24), rgb(255,168,40), rgb(255,222,112), rgb(255,248,222)");
    f.prep = lg.prep;
    return { ...f, update(t) {
      I.map.view(keyed(F.view.sun, t)); I.draw();
      const g = 0.6 + 0.4 * easeOut(seg(t, q.glow[0], q.glow[1]));
      I.map.L.glow.style.opacity = (g * (t > q.glow[1] ? 0.9 + 0.1 * Math.sin(2 * Math.PI * (t - q.glow[1]) / 2.4) : 1)).toFixed(3);
      const c = I.map.at(32.6, 54.2), grow = 1 + 0.06 * easeInOut(seg(t, 0, 2.0));
      css(name, { left: c.x - name.offsetWidth / 2, top: c.y - 150, scale: grow.toFixed(4), opacity: (1 - seg(t, 1.3, 2.1)).toFixed(3) });
      lg.all.forEach(e => show(e, easeOut(seg(t, q.legend, q.legend + 0.4))));
    } };
  }

  // ── 2: the heat of the Lut, and what it costs a panel: a year's yield in five cities ──
  function heat(sc) {
    const f = frame(sc), b = f.body, q = Q.heat, K = Wd.heat, pc = photo(b, "lut"), dust = motes(b, { colour: "#FFD9B0" });
    scrims(b, 860, 1150, 0.80);
    const what = el("div", "abs what", b, pc.what), credit = el("div", "abs credit", b, pc.credit);
    const S = F.pv.sites.slice().sort((a, c) => F.pv.values[c] - F.pv.values[a]);   // the longest bar on top
    const X1 = 770, MAXW = 470, VMAX = 1800, Y0 = 820, DY = 78, H = 54;
    const panel = css(el("div", "abs", b), { left: L - 24, top: Y0 - 28, width: W + 48, height: 5 * DY + 92, borderRadius: "26px", background: "rgba(6,9,18,.62)", boxShadow: "0 0 0 1.5px rgba(220,232,255,.12), 0 18px 40px rgba(0,0,0,.45)" });
    const sv = svg("svg", full(), b), bars = {}, names = {}, vals = {};
    const ink = k => (k === "kerman" || k === "zahedan") ? COL.gold : k === "riyadh" ? "rgba(245,241,232,.88)" : "rgba(185,194,210,.55)";
    S.forEach((k, i) => {
      const y = Y0 + i * DY;
      bars[k] = svg("rect", { x: X1, y, width: 0, height: H, rx: 12, fill: ink(k) }, sv);
      if (k === "kerman" || k === "zahedan") bars[k].style.filter = `drop-shadow(0 0 14px rgba(242,181,68,.55))`;
      names[k] = css(el("div", "bar-name", b, K.names[k]), { top: y - 3 });
      vals[k] = css(el("div", "bar-val", b, ""), { top: y - 3, color: (k === "kerman" || k === "zahedan" || k === "riyadh") ? "#1D1204" : COL.ink });
      vals[k].textContent = String(F.pv.values[k]).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
    });
    const eq = svg("line", { stroke: COL.gold, "stroke-width": 4, "stroke-dasharray": "10 8", opacity: 0 }, sv);   // Riyadh's length carried down
    const unit = css(el("div", "label", b, K.unit), { top: Y0 + S.length * DY + 4 });
    f.prep = () => { S.forEach(k => css(names[k], { left: R - names[k].offsetWidth })); css(unit, { left: R - unit.offsetWidth }); };
    const iR = S.indexOf("riyadh"), iK = S.indexOf("kerman");
    return { ...f, update(t) {
      pc.show(seg(t, 0, 0.6), seg(t, 0, sc.length)); dust(t);
      S.forEach((k, i) => {
        const p = easeOut(seg(t, q.bars[0] + 0.18 * i, q.bars[1] + 0.18 * i)), w = MAXW * F.pv.values[k] / VMAX * p;
        bars[k].setAttribute("x", (X1 - w).toFixed(1)); bars[k].setAttribute("width", w.toFixed(1));
        const a = easeOut(seg(t, q.bars[0] + 0.18 * i, q.bars[0] + 0.18 * i + 0.4));
        show(names[k], a); show(vals[k], p > 0.25 ? p : 0);
        css(vals[k], { left: X1 - w + 14 });
      });
      const e = easeOut(seg(t, q.ratio, q.ratio + 0.5)), xr = X1 - MAXW * F.pv.values.riyadh / VMAX;
      eq.setAttribute("x1", xr); eq.setAttribute("x2", xr); eq.setAttribute("y1", Y0 + iR * DY - 6); eq.setAttribute("y2", Y0 + iR * DY + (iK - iR) * DY * e + H + 6);
      eq.setAttribute("opacity", (e > 0 ? 0.95 : 0).toString());
      const pulse = t > q.ratio ? 0.55 + 0.45 * Math.sin(2 * Math.PI * (t - q.ratio) / 1.4) : 0;
      ["kerman", "zahedan"].forEach(k => { bars[k].style.filter = `drop-shadow(0 0 ${(14 + 12 * pulse).toFixed(1)}px rgba(242,181,68,${(0.45 + 0.35 * pulse).toFixed(2)}))`; });
      show(unit, easeOut(seg(t, q.bars[1], q.bars[1] + 0.5))); show(panel, easeOut(seg(t, q.bars[0] - 0.3, q.bars[0] + 0.2)));
      show(what, 0.82 * seg(t, 0.4, 0.8)); show(credit, 0.62 * seg(t, 0.4, 0.8));
    } };
  }

  // ── 3: the wind on the map, then the windmills of Nashtifan ──
  function wind(sc) {
    const f = frame(sc), b = f.body, q = Q.wind, K = Wd.wind;
    const mb = css(el("div", "abs", b), { inset: "0" });
    const I = iranMap(mb, M.wind);
    I.border.style.filter = `drop-shadow(0 0 8px ${COL.cyan})`;
    scrims(mb, 760, 1300);
    const lg = legend(mb, M.wind, K.legend, "rgb(10,70,96), rgb(20,150,170), rgb(70,220,236), rgb(190,250,255), #fff");
    const chips = ["manjil", "khaf", "zabol"].map(k => [k, dotted(mb, K[k], COL.cyan, "cyan")]);
    const pb = css(el("div", "abs", b), { inset: "0", opacity: "0" });
    const P = photo(pb, "mills"), dust = motes(pb, { colour: "#FFF1DC", vx: 3.2, vy: 0.4, n: 80 });
    scrims(pb, 0, 700, 0.84);
    const what = el("div", "abs what", pb, P.what), credit = el("div", "abs credit", pb, P.credit);
    f.prep = lg.prep;
    return { ...f, update(t) {
      const sw = easeInOut(seg(t, q.swap[0], q.swap[1]));
      if (sw < 1) {
        I.map.view(keyed(F.view.wind, t)); I.draw();
        const g = easeOut(seg(t, q.glow[0], q.glow[1]));
        I.map.L.glow.style.opacity = (g * (t > q.glow[1] ? 0.88 + 0.12 * Math.sin(2 * Math.PI * (t - q.glow[1]) / 1.6) : 1)).toFixed(3);
        lg.all.forEach(e => show(e, easeOut(seg(t, q.legend, q.legend + 0.4))));
        chips.forEach(([k, c], i) => {
          const p = I.map.at(F.places[k][0], F.places[k][1]);
          place(c, p, c2 => (k === "manjil" ? 26 : -c2.offsetWidth - 26), -30, easeOut(seg(t, q.chips[i], q.chips[i] + 0.4))); ring(c.dot, t + 0.4 * i);
        });
      }
      mb.style.opacity = (1 - sw).toFixed(3); mb.style.display = sw >= 1 ? "none" : "block";
      pb.style.opacity = sw.toFixed(3); P.show(sw > 0 ? 1 : 0, seg(t, q.swap[0], sc.length)); if (sw > 0) dust(t);
      show(what, 0.82 * sw); show(credit, 0.62 * sw);
    } };
  }

  // ── 4: a year of Iran's electricity on a square of panels; the Middle East's beside it; Tehran province for size ──
  function square(sc) {
    const f = frame(sc), b = f.body, q = Q.square, K = Wd.square, SQ = F.squares;
    const I = iranMap(b, M.sun);
    I.map.L.glow.style.opacity = "0.32";
    scrims(b, 760, 1300);
    const sv = svg("svg", full(), b);
    const teh = svg("path", { fill: "rgba(185,194,210,.16)", stroke: "rgba(230,236,248,.85)", "stroke-width": 3, "stroke-dasharray": "9 7" }, sv);
    const sqI = svg("path", { fill: "rgba(242,181,68,.92)", stroke: "#FFE7AE", "stroke-width": 3 }, sv);
    const sqM = svg("path", { fill: "rgba(242,181,68,.30)", stroke: COL.gold, "stroke-width": 4 }, sv);
    sqI.style.filter = `drop-shadow(0 0 16px ${COL.gold})`; sqM.style.filter = `drop-shadow(0 0 10px rgba(242,181,68,.6))`;
    const cI = css(el("div", "chip gold", b, K.iran), {}), cM = css(el("div", "chip", b, K.mideast), {}), tT = css(el("div", "label", b, K.tehran), {});
    const note = el("div", "abs what", b, K.note);
    const box = (at, km, s) => {                     // a square of km x km around a point, grown by s
      const h = km * s / 2, dlat = h / 111.2, dlon = h / (111.2 * Math.cos(at[0] * Math.PI / 180));
      const c = [[at[1] - dlon, at[0] + dlat], [at[1] + dlon, at[0] + dlat], [at[1] + dlon, at[0] - dlat], [at[1] - dlon, at[0] - dlat]];
      return pathOf(c.map(([lo, la]) => { const p = I.map.at(la, lo); return [p.x, p.y]; })) + "Z";
    };
    return { ...f, update(t) {
      I.map.view(keyed(F.view.square, t)); I.draw();
      const a = easeOut(seg(t, q.iran[0], q.iran[1])), m = easeOut(seg(t, q.mideast[0], q.mideast[1]));
      const br = 1 + (t > q.iran[1] ? 0.04 * Math.sin(2 * Math.PI * (t - q.iran[1]) / 1.3) : 0);
      sqI.setAttribute("d", a > 0 ? box(SQ.at.iran, SQ.iran_km, a * br) : ""); sqM.setAttribute("d", m > 0 ? box(SQ.at.mideast, SQ.me_km, m) : "");
      teh.setAttribute("d", traced(I.map, M.tehran)); teh.setAttribute("opacity", m.toFixed(3));
      const pI = I.map.at(SQ.at.iran[0], SQ.at.iran[1]), pM = I.map.at(SQ.at.mideast[0], SQ.at.mideast[1]);
      const hI = SQ.iran_km / 2 / 111.2 * I.map.z(), hM = SQ.me_km / 2 / 111.2 * I.map.z();
      css(cI, { left: pI.x - cI.offsetWidth / 2, top: pI.y + hI + 18, opacity: a.toFixed(3) });
      css(cM, { left: pM.x - cM.offsetWidth / 2, top: pM.y + hM + 18, opacity: m.toFixed(3) });
      const pt = I.map.at(35.55, 51.45); css(tT, { left: pt.x - tT.offsetWidth / 2, top: pt.y - 20, opacity: m.toFixed(3) });
      show(note, 0.82 * m);
    } };
  }

  // ── 5: Sabalan: the earth's heat became electricity ──
  function sabalan(sc) {
    const f = frame(sc), b = f.body, pc = photo(b, "sabalan"), heatm = motes(b, { colour: "#FFB48A", vx: 0.2, vy: 2.2, seed: 1405 });
    scrims(b, 860, 1180);
    const what = el("div", "abs what", b, pc.what), credit = el("div", "abs credit", b, pc.credit);
    return { ...f, update(t) {
      pc.show(seg(t, 0, 0.6), seg(t, 0, sc.length)); heatm(t);
      show(what, 0.82 * seg(t, 0.4, 0.8)); show(credit, 0.62 * seg(t, 0.4, 0.8));
    } };
  }

  // ── 6: Manjil's turbines over the Sefidrud: what is left is to build ──
  function today(sc) {
    const f = frame(sc), b = f.body, pc = photo(b, "manjil"), dust = motes(b, { colour: "#FFF1DC", vx: 2.4, vy: 0.5, seed: 77 });
    scrims(b, 0, 640, 0.88);
    const what = el("div", "abs what", b, pc.what), credit = el("div", "abs credit", b, pc.credit);
    return { ...f, update(t) {
      pc.show(seg(t, 0, 0.6), seg(t, 0, sc.length)); dust(t);
      show(what, 0.82 * seg(t, 0.4, 0.8)); show(credit, 0.62 * seg(t, 0.4, 0.8));
    } };
  }

  const builders = { sun, heat, wind, square, sabalan, today };
  const scenes = F.scenes.map(sc => Object.assign(builders[sc.key](sc), { sc }));
  await document.fonts.ready;
  await Promise.all(PENDING);
  scenes.forEach(s => {
    s.root.style.display = "block";
    s.heads.forEach(h => { fit(h.lines, W, 54); fit(h.smalls, W, 34); });
    fit([s.src], W, 22);
    if (s.src.scrollWidth > W + 1) throw new Error("sources wider than 828 px: " + s.sc.key);
    if (s.prep) s.prep();
    s.root.style.display = "none";
  });
  window.renderAt = function (t) {
    t = clamp(t, 0, END - 1e-6);
    let i = 0;
    while (i + 1 < F.scenes.length && t >= F.scenes[i + 1].start) i += 1;
    const sc = F.scenes[i], dt = t - sc.start, s = scenes[i];
    scenes.forEach((x, k) => { x.root.style.display = k === i ? "block" : "none"; });
    drawSky(t);
    s.update(dt, t);
    const enter = i === 0 ? 1 : easeOut(seg(dt, 0, 0.35));
    css(s.body, { opacity: (0.25 + 0.75 * enter).toFixed(3), transform: `translateY(${(14 * (1 - enter)).toFixed(2)}px)` });
    const turn = s.heads.length > 1 ? sc.turn : null, ph = turn !== null && dt >= turn ? 1 : 0;
    const lt = ph ? dt - turn : dt;
    s.heads.forEach((h, k) => { h.head.style.display = k === ph ? "block" : "none"; });
    if (!ph && turn !== null) s.heads[0].head.style.opacity = (1 - seg(dt, turn - 0.35, turn)).toFixed(3);
    const late = ph === s.heads.length - 1 && sc.small_at !== undefined ? sc.small_at : null;   // small lines with their own moments
    s.heads[ph].smalls.forEach((ln, k) => { if (late === null) return; const at = late[Math.min(k, late.length - 1)], p = easeOut(seg(dt, at, at + 0.4)); css(ln, { opacity: p.toFixed(3), transform: `translateY(${(18 * (1 - p)).toFixed(2)}px)` }); });
    [...s.heads[ph].lines, ...(late === null ? s.heads[ph].smalls : [])].forEach((ln, k) => {   // the headline arrives line by line (the first scene stands from frame 0)
      const p = i === 0 && !ph ? 1 : easeOut(seg(lt, 0.08 * k, 0.30 + 0.08 * k));
      css(ln, { opacity: (0.15 + 0.85 * p).toFixed(3), transform: `translateY(${(22 * (1 - p)).toFixed(2)}px)` });
    });
    return i;
  };
  window.renderAt(0);
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
