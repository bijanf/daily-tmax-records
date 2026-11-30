/* «این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟» (arctic_fa): window.renderAt(t) draws the frame of time t (seconds) from
   /build/film.json, which src/arctic.py writes (every string, every number, the series, the clock and the cues).
   Nothing is typed here; the numbers in this file are pixels of the layout.
   The picture is the Earth itself: NASA's Blue Marble with the NOAA-21 VIIRS picture of 7 Nov 2026 laid on it wherever
   that picture exists (it ends near 62 N, where the November sun stands too low), drawn on a sphere by a shader (three.js, WebGL 2). On it:
   Iran's border, and lines that follow the ERA5 wind at 250 hPa of the same hour (the jet stream), their dashes moving
   with the wind. Every frame is a pure function of t (several workers render the frames out of order). */
import * as THREE from "/vendor/three.module.min.js";
const WIDE = 888, LOW = 828, RIGHT = 984, LOWRIGHT = 924, LEFT = 96;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - clamp(p), 3);
const easeInOut = p => { p = clamp(p); return p * p * (3 - 2 * p); };
const lerp = (a, b, p) => a + (b - a) * p;
const SVGNS = "http://www.w3.org/2000/svg";
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function svg(tag, attrs, parent) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" ? o[k] + "px" : o[k]; return e; }
function marked(parent, s) {
  s.split(/(\{[^}]*\})/).forEach(part => { if (!part) return; if (part[0] === "{") el("span", "key", parent, part.slice(1, -1)); else parent.appendChild(document.createTextNode(part)); });
}
function show(e, p) { p = clamp(p); e.style.opacity = p.toFixed(3); e.style.visibility = p <= 0.001 ? "hidden" : "visible"; }
function pop(e, p) { show(e, p); e.style.transform = `translateY(${(12 * (1 - clamp(p))).toFixed(2)}px)`; }
function fit(node, limit, floor, lh) {                 // a shrink-to-fit plate: its own width against the column's
  let size = parseFloat(getComputedStyle(node).fontSize);
  while (node.offsetWidth > limit && size > floor) { size -= 1; css(node, { fontSize: size + "px", lineHeight: Math.round(size * lh) + "px" }); }
  if (node.offsetWidth > limit + 1) throw new Error("a line wider than its column: " + node.textContent);
}
function keyed(keys, t) {                              // keyframes [t, ...values]: eased between neighbours
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 0; i + 1 < keys.length; i++) {
    const a = keys[i], b = keys[i + 1];
    if (t <= b[0]) { const p = easeInOut(seg(t, a[0], b[0])); return a.slice(1).map((v, k) => lerp(v, b[k + 1], p)); }
  }
  return keys[keys.length - 1].slice(1);
}
const hexRGB = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mixHex = (a, b, p) => { const x = hexRGB(a), y = hexRGB(b); return `rgb(${x.map((v, k) => Math.round(lerp(v, y[k], p))).join(",")})`; };

const GLOBE_FS = `
  precision highp float;
  uniform sampler2D tWorld, tDay, tNear, tIce;
  uniform vec4 uView;        // centre latitude, longitude, zoom, disc radius (px)
  uniform vec2 uC;           // disc centre (stage px)
  uniform vec4 uNear;        // the near picture's box: lon0, lon1, lat0, lat1
  uniform vec2 uFade;        // the day's picture fades out between these latitudes (no daylight picture north of them in November)
  uniform float uH, uDim, uCold, uWarm, uIce0;   // uIce0: the southern edge of the ice picture (degrees north)
  out vec4 colour;
  void main() {
    float X = gl_FragCoord.x, Y = uH - gl_FragCoord.y;
    float Rs = uView.w * uView.z, nx = (X - uC.x) / Rs, ny = (uC.y - Y) / Rs, r2 = nx * nx + ny * ny;
    vec3 sky = vec3(0.043, 0.071, 0.125);
    if (r2 >= 1.0) {                               // the air: a soft blue rim on the dark sky
      float r = sqrt(r2) - 1.0, g = 0.06;
      float a = r < g ? 0.7 * pow(1.0 - r / g, 2.2) : 0.0;
      colour = vec4(mix(sky, vec3(0.45, 0.66, 0.95), a) * (1.0 - 0.45 * uDim), 1.0); return;
    }
    float nz = sqrt(1.0 - r2), p0 = radians(uView.x), s0 = sin(p0), c0 = cos(p0);
    float la = asin(clamp(ny * c0 + nz * s0, -1.0, 1.0)), d = atan(nx, nz * c0 - ny * s0);
    float lat = degrees(la), lon = mod(uView.y + degrees(d) + 180.0, 360.0) - 180.0;
    vec2 uv = vec2((lon + 180.0) / 360.0, (90.0 - lat) / 180.0);
    vec3 c = texture(tWorld, uv).rgb, day = texture(tDay, uv).rgb;
    vec2 un = vec2((lon - uNear.x) / (uNear.y - uNear.x), (uNear.w - lat) / (uNear.w - uNear.z));
    float inside = smoothstep(0.0, 0.04, un.x) * smoothstep(0.0, 0.04, 1.0 - un.x) * smoothstep(0.0, 0.05, un.y) * smoothstep(0.0, 0.05, 1.0 - un.y);
    if (inside > 0.0) day = mix(day, texture(tNear, clamp(un, 0.0, 1.0)).rgb, inside);
    float there = smoothstep(0.015, 0.05, max(day.r, max(day.g, day.b))) * (1.0 - smoothstep(uFade.x, uFade.y, lat));
    float ice = lat > uIce0 ? texture(tIce, vec2(uv.x, (90.0 - lat) / (90.0 - uIce0))).r : 0.0;
    c = mix(c, vec3(0.925, 0.95, 0.97), ice * (1.0 - there));    // the sea ice of the day, where the day's picture ends
    c = mix(c, day, there);
    c = mix(c, vec3(0.30, 0.58, 1.0), 0.42 * uCold * smoothstep(50.0, 68.0, lat));          // the cold air of the high latitudes
    c = mix(c, vec3(1.0, 0.40, 0.22), 0.36 * uWarm * (1.0 - smoothstep(16.0, 34.0, lat)));   // the warm air of the low latitudes
    c *= 0.80 + 0.20 * sqrt(nz);                   // the limb a little darker
    float edge = clamp((1.0 - sqrt(r2)) * Rs, 0.0, 1.0);
    c = mix(sky, c, edge) * (1.0 - 0.62 * uDim);
    colour = vec4(c, 1.0);
  }`;

async function main() {
  const stage = document.getElementById("stage");
  const F = await (await fetch("/build/film.json")).json();
  const C = F.scenes, col = F.colours, END = F.end, Wd = F.words, Q = F.cues;
  for (const k in col) document.documentElement.style.setProperty("--" + k, col[k]);
  async function image(src) { const im = new Image(); im.src = src; await im.decode(); return im; }
  const [imWorld, imDay, imNear, imIce] = await Promise.all(["/data/" + F.maps.world, "/data/" + F.maps.day, "/data/" + F.maps.near, "/build/" + F.maps.ice].map(image));

  // ── the Earth: one canvas under everything ──
  const ren = new THREE.WebGLRenderer({ antialias: false, alpha: false, preserveDrawingBuffer: true });
  ren.setPixelRatio(1); ren.setSize(1080, 1920, false); ren.outputColorSpace = THREE.LinearSRGBColorSpace;
  stage.appendChild(ren.domElement);
  const maxTex = ren.capabilities.maxTextureSize;
  if (maxTex < Math.max(imWorld.naturalWidth, imDay.naturalWidth, imNear.naturalWidth)) throw new Error("a picture wider than the GPU's largest texture: " + maxTex);
  function texture(im, wrap) {
    const t = new THREE.Texture(im); t.flipY = false; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.needsUpdate = true;
    return t;
  }
  const B = F.maps.near_box;
  const mat = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, depthTest: false,
    vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }", fragmentShader: GLOBE_FS,
    uniforms: { tWorld: { value: texture(imWorld, true) }, tDay: { value: texture(imDay, true) }, tNear: { value: texture(imNear, false) },
                tIce: { value: texture(imIce, true) }, uIce0: { value: F.maps.ice_lat0 },
                uView: { value: new THREE.Vector4() }, uC: { value: new THREE.Vector2() }, uNear: { value: new THREE.Vector4(B[0], B[1], B[2], B[3]) },
                uFade: { value: new THREE.Vector2(F.maps.day_fade[0], F.maps.day_fade[1]) }, uH: { value: 1920 }, uDim: { value: 0 },
                uCold: { value: 0 }, uWarm: { value: 0 } } });
  const scene3 = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  scene3.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
  let V = null;
  function earth(view, dim, cold, warm) {
    V = view;
    const [la0, lo0, z, cx, cy, Rg] = view, u = mat.uniforms;
    u.uView.value.set(la0, lo0, z, Rg); u.uC.value.set(cx, cy); u.uDim.value = dim; u.uCold.value = cold; u.uWarm.value = warm;
    ren.render(scene3, cam);
  }
  function project(lat, lon) {                         // stage x, y of a place; on the near side or not
    const [la0, lo0, z, cx, cy, Rg] = V, Rs = Rg * z, p = lat * Math.PI / 180, l = (lon - lo0) * Math.PI / 180, p0 = la0 * Math.PI / 180;
    const x = Math.cos(p) * Math.sin(l), y = Math.cos(p0) * Math.sin(p) - Math.sin(p0) * Math.cos(p) * Math.cos(l), zz = Math.sin(p0) * Math.sin(p) + Math.cos(p0) * Math.cos(p) * Math.cos(l);
    return { x: cx + Rs * x, y: cy - Rs * y, on: zz > 0.03 };
  }

  // ── on the Earth: the jet stream's lines and Iran's border ──
  const over = svg("svg", { class: "over", width: 1080, height: 1920, viewBox: "0 0 1080 1920" }, stage);
  const gJet = svg("g", { fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }, over);
  const JET = F.jet.lines.map((pts, k) => {
    const mean = pts.reduce((s, p) => s + p[2], 0) / pts.length, f = clamp((mean - F.jet.min) / (F.jet.core - F.jet.min));
    return { pts, v: 3.0 * mean, phase: (k * 37) % 64,
             path: svg("path", { stroke: col.wind, "stroke-width": (3 + 3.5 * f).toFixed(1), "stroke-opacity": (0.4 + 0.5 * f).toFixed(2), "stroke-dasharray": "26 38" }, gJet) };
  });
  function trace(pts) {                                // a line on the near side of the Earth and inside the frame
    let d = "", pen = false;
    for (const p of pts) {
      const q = project(p[0], p[1]);
      if (!q.on || q.x < -120 || q.x > 1200 || q.y < -120 || q.y > 2040) { pen = false; continue; }
      d += (pen ? "L" : "M") + q.x.toFixed(1) + "," + q.y.toFixed(1); pen = true;
    }
    return d;
  }
  function jet(alpha, t) {
    gJet.setAttribute("opacity", alpha.toFixed(3));
    if (alpha <= 0.001) return;
    JET.forEach(ln => { ln.path.setAttribute("d", trace(ln.pts)); ln.path.setAttribute("stroke-dashoffset", (-(t * ln.v + ln.phase)).toFixed(1)); });
  }
  const gB = svg("g", { fill: "none", "stroke-linejoin": "round" }, over);
  const bUnder = svg("path", { stroke: "rgba(12,9,6,0.55)", "stroke-width": 8 }, gB), bLine = svg("path", { stroke: "#fff", "stroke-width": 3.5 }, gB);
  function border(alpha) {
    gB.setAttribute("opacity", alpha.toFixed(3));
    if (alpha <= 0.001) return;
    const d = trace(F.border); bUnder.setAttribute("d", d); bLine.setAttribute("d", d);
  }
  el("div", null, stage).id = "shade";

  // ── the top: the story's progress and the film's tag ──
  const progress = el("div", null, stage); progress.id = "progress";
  const segs = C.map(() => el("i", null, el("div", "seg", progress)));
  el("div", null, stage, Wd.tag).id = "tag";

  // a scene's frame: the headline's plates, the small line under them, the sources
  function frame(sc, extra) {
    const root = el("div", "scene", stage), head = el("div", "head", root);
    const lines = sc.title.split(" // ").map(s => { const ln = el("div", "line", head); marked(ln, s); return ln; });
    (extra || []).forEach(([s, cls]) => { const ln = el("div", "line " + cls, head); marked(ln, s); css(ln, { fontSize: "64px", lineHeight: "92px" }); lines.push(ln); });
    const small = sc.small ? el("div", "plate", root) : null;        // the small line: one plate, of one line or two (« // »)
    if (small) sc.small.split(" // ").forEach((part, k) => { if (k) el("br", null, small); small.appendChild(document.createTextNode(part)); });
    const src = el("div", "sources", root); sc.source.split(" // ").forEach(s => el("span", null, src, s));
    return { root, head, lines, small, src, plates: [] };
  }
  function plate(f, s, cls, o) {                       // a plate of one line, or of two (« // »)
    const p = css(el("div", "plate " + (cls || ""), f.root), o || {});
    s.split(" // ").forEach((part, k) => { if (k) el("br", null, p); marked(p, part); });
    f.plates.push(p); return p;
  }
  function chip(f, s, cls) { const c = el("div", "chip " + (cls || ""), f.root, s); c.pin = el("div", "pin", f.root); return c; }
  // a chip beside its place: side "above" (centred over it), "right" or "left"; kept inside the column
  function pinAt(c, place, side, p) {
    const q = project(place[0], place[1]), w = c.offsetWidth, h = c.offsetHeight, hi = q.y < 1000 ? RIGHT : LOWRIGHT;
    let x = q.x - w / 2, y = q.y - h - 22;
    if (side === "right") { x = q.x + 24; y = q.y - h / 2; }
    if (side === "left") { x = q.x - w - 24; y = q.y - h / 2; }
    if (side === "below") { y = q.y + 22; }
    css(c, { left: clamp(x, LEFT, hi - w), top: y }); css(c.pin, { left: q.x, top: q.y });
    const vis = q.on ? p : 0; show(c, vis); show(c.pin, vis);
    return q;
  }

  // ── 1: the rain system over Iran on the jet stream; then the whole chain of waves around the pole ──
  function hook(sc) {
    const f = frame(sc), q = Q.hook, H = Wd.hook;
    const iran = chip(f, H.iran), sys = chip(f, H.system), jt = chip(f, H.jet), pole = chip(f, H.pole);
    jt.pin.style.display = "none"; sys.pin.style.display = "none";
    return { ...f, look: { dim: 0, jet: 1, border: 1 }, update(t) {
      pop(f.small, easeOut(seg(t, q.answer, q.answer + 0.45)));
      // the two names on the picture step aside while the view pulls back (they would slide across the frame)
      const still = t < q.pull[0] ? 1 : Math.max(1 - seg(t, q.pull[0], q.pull[0] + 0.3), seg(t, q.pull[1] - 0.1, q.pull[1] + 0.3));
      pinAt(iran, F.places.iran, "right", still);
      pinAt(sys, F.places.system, "above", still);
      pinAt(jt, F.places.jet, "above", easeOut(seg(t, q.jet, q.jet + 0.4)));
      pinAt(pole, F.places.pole, "below", easeOut(seg(t, q.pole, q.pole + 0.4)));
    } };
  }

  // ── 2: the two fuels, one at a time ──
  function fuels(sc) {
    const f = frame(sc), q = Q.fuels, K = Wd.fuels;
    const cold = chip(f, K.cold, "cold"), warm = chip(f, K.warm, "warm"), jt = chip(f, Wd.hook.jet);
    cold.pin.style.display = "none"; warm.pin.style.display = "none"; jt.pin.style.display = "none";
    const one = plate(f, K.one, "temp", { right: 96, top: 860 });
    const two = plate(f, K.two, "vapour", { right: 156, top: 1100 }); el("span", "sub", two, K.two_small);
    const RING = 66, ring = svg("circle", { r: RING, fill: "none", stroke: col.vapour, "stroke-width": 9 }, over), ring2 = svg("circle", { r: RING, fill: "none", stroke: "#fff", "stroke-width": 3 }, over);
    return { ...f, look: { dim: 0, jet: 0.9, border: 1 }, rings: [ring, ring2], update(t) {
      const c = easeOut(seg(t, q.cold, q.cold + 0.6)), w = easeOut(seg(t, q.warm, q.warm + 0.6));
      pop(one, easeOut(seg(t, q.one, q.one + 0.4)));
      pinAt(cold, F.places.cold, "above", c); pinAt(warm, F.places.warm, "right", w); pinAt(jt, F.places.jet, "above", 1);
      pop(two, easeOut(seg(t, q.two, q.two + 0.4)));
      const g = easeOut(seg(t, q.glow[0], q.glow[1])), p = project(F.places.vapour[0], F.places.vapour[1]);
      const beat = 1 + 0.07 * Math.sin(2 * Math.PI * Math.max(0, t - q.glow[0]) / 1.4);
      [ring, ring2].forEach(r => { r.setAttribute("cx", p.x.toFixed(1)); r.setAttribute("cy", p.y.toFixed(1)); r.setAttribute("r", (RING * (0.6 + 0.4 * g) * beat).toFixed(1)); r.setAttribute("opacity", g.toFixed(3)); });
      return { cold: c, warm: w };
    } };
  }

  // ── 3: how much each belt of latitude warmed: the Arctic against the tropics ──
  function warm(sc) {
    const K = Wd.warm, q = Q.warm, f = frame(sc, [[K.less, "less"], [K.more, "more"]]);
    const N = F.belts.length, ROW = 50, Y0 = 66, HT = Y0 + N * ROW + 20, X0 = 540, XL = 130;
    const card = css(el("div", "card", f.root), { height: HT }), g = svg("svg", { width: LOW, height: HT, viewBox: `0 0 ${LOW} ${HT}` }, card);
    const vmax = Math.max(...F.belts.map(b => b.v)), bw = v => Math.max(0, v) / vmax * (X0 - XL);
    svg("line", { x1: X0, x2: X0, y1: Y0 - 12, y2: Y0 + N * ROW, stroke: col.ink, "stroke-width": 3 }, g);
    const bars = F.belts.map((b, i) => {
      const hot = b.key === K.hot, mid = b.key === K.mid;
      const r = svg("rect", { x: X0, y: Y0 + i * ROW, width: 0, height: ROW - 14, rx: 8, fill: hot ? col.more : mid ? col.less : "#d8cdbb", stroke: col.ink, "stroke-width": hot || mid ? 2.5 : 0 }, g);
      const v = el("div", "t v", card, b.label); css(v, { top: Y0 + i * ROW - 8 }); show(v, 0);
      const name = hot ? K.north : mid ? K.equator : i === N - 1 ? K.south : "";
      if (name) css(el("div", "t m", card, name), { left: X0 + 18, top: Y0 + i * ROW - 3 });
      return { r, v, b, hot, mid };
    });
    css(el("div", "t m", card, K.unit), { left: 30, top: 10 });
    const so = plate(f, K.so, ""), hedge = plate(f, K.hedge, "dark");
    [so, hedge].forEach(e => css(e, { fontSize: "44px", lineHeight: "64px" }));
    return { ...f, look: { dim: 0.85, jet: 0.4, border: 0 }, fits: [[so, LOW, 36, 1.45], [hedge, LOW, 36, 1.45]],
      prep() {                                         // the card under the headline's plates, the conclusion and the hedge under the card
        const top = f.head.offsetTop + f.head.offsetHeight + 8, y1 = top + HT + 14, y2 = y1 + so.offsetHeight + 10;
        css(card, { top }); css(so, { right: 156, top: y1 }); css(hedge, { right: 156, top: y2 });
        if (y2 + hedge.offsetHeight > 1470) throw new Error("the warming scene is taller than the frame's safe area: " + (y2 + hedge.offsetHeight));
      }, update(t) {
      const lp = easeOut(seg(t, q.less, q.less + 0.4)), mp = easeOut(seg(t, q.more, q.more + 0.4));
      show(f.lines[f.lines.length - 2], lp); show(f.lines[f.lines.length - 1], mp);
      bars.forEach((o, i) => {
        const at = lerp(q.bars[1] - 0.6, q.bars[0], i / (N - 1)), p = easeOut(seg(t, at, at + 0.6)), w = bw(o.b.v) * p;   // the south first, the Arctic last
        o.r.setAttribute("x", (X0 - w).toFixed(1)); o.r.setAttribute("width", w.toFixed(1));
        css(o.v, { left: X0 - w - o.v.offsetWidth - 14 }); show(o.v, (o.hot || o.mid) ? p : 0);
      });
      pop(so, easeOut(seg(t, q.so, q.so + 0.4))); pop(hedge, easeOut(seg(t, q.hedge, q.hedge + 0.4)));
    } };
  }

  // ── 4: the paper's result: each model's dot against the line, from the past to the far future ──
  function line(sc) {
    const K = Wd.line, q = Q.line, f = frame(sc);
    const HT = 640, card = css(el("div", "card", f.root), { height: HT }), g = svg("svg", { width: LOW, height: HT, viewBox: `0 0 ${LOW} ${HT}` }, card);
    const YT = 124, YB = 544, [d0, d1] = F.d_range, yOf = d => YB - (d - d0) / (d1 - d0) * (YB - YT), yL = yOf(F.d_line);
    svg("rect", { x: 0, y: 84, width: LOW, height: yL - 84, fill: col.vapour, opacity: 0.13 }, g);
    svg("rect", { x: 0, y: yL, width: LOW, height: 578 - yL, fill: col.temp, opacity: 0.13 }, g);
    svg("line", { x1: 30, x2: LOW - 30, y1: yL, y2: yL, stroke: col.ink, "stroke-width": 5, "stroke-dasharray": "16 10" }, g);
    // the scale: an arrow up the left edge, named
    svg("path", { d: `M54,${YB + 30} V${YT - 24}`, stroke: col.ink, "stroke-width": 4, fill: "none" }, g);
    svg("path", { d: `M42,${YT - 8} L54,${YT - 30} L66,${YT - 8}`, stroke: col.ink, "stroke-width": 4, fill: "none", "stroke-linejoin": "round", "stroke-linecap": "round" }, g);
    const up = el("div", "t up", card, K.above), down = el("div", "t down", card, K.below), dot = el("div", "t m", card, K.dot);
    css(up, { right: 30, top: 86 }); css(down, { right: 30, top: 528 }); css(dot, { right: 60, top: 586 });   // clear of the dots: these lie low on the right, high on the left
    svg("circle", { cx: LOW - 30 - 10, cy: 609, r: 10, fill: "#8a7a6a", stroke: "#fff", "stroke-width": 2.5 }, g);
    const per = [K.past, K.mid, K.far].map(s => css(el("div", "period", card, s), { right: 30, top: 22 }));
    const n = F.dots.length, x0 = LOW - 110, step = (LOW - 110 - 130) / (n - 1);
    const dots = F.dots.map((o, i) => ({ o, c: svg("circle", { cx: (x0 - i * step).toFixed(1), cy: yOf(o.h), r: 10.5, stroke: "#fff", "stroke-width": 2.5 }, g) }));
    const e1 = plate(f, K.end, "more"), e3 = plate(f, K.scenario, "dark");      // the result (its years stand on the card's chip) and its scenario
    css(e3, { fontSize: "40px", lineHeight: "58px" });
    return { ...f, look: { dim: 0.85, jet: 0.4, border: 0 }, fits: [[e1, LOW, 40, 1.5], [e3, LOW, 34, 1.5], [up, LOW - 120, 28, 1.3], [down, LOW - 120, 28, 1.3], [dot, LOW - 100, 28, 1.3]],
      prep() {
        const top = f.head.offsetTop + f.head.offsetHeight + 8, y1 = top + HT + 16, y3 = y1 + e1.offsetHeight + 10;
        css(card, { top }); css(e1, { right: 156, top: y1 }); css(e3, { right: 156, top: y3 });
        if (y3 + e3.offsetHeight > 1470) throw new Error("the dots scene is taller than the frame's safe area: " + (y3 + e3.offsetHeight));
      }, update(t) {
      const a = easeInOut(seg(t, q.mid[0], q.mid[1])), b = easeInOut(seg(t, q.far[0], q.far[1])), arrive = easeOut(seg(t, q.dots[0], q.dots[1]));
      dots.forEach((dd, i) => {
        const d = lerp(lerp(dd.o.h, dd.o.m, a), dd.o.e, b), side = clamp((d - F.d_line) / 0.0008 * 0.5 + 0.5);
        dd.c.setAttribute("cy", yOf(d).toFixed(1)); dd.c.setAttribute("fill", mixHex(col.temp, col.vapour, side));
        dd.c.setAttribute("opacity", easeOut(seg(arrive, i / n * 0.7, i / n * 0.7 + 0.3)).toFixed(3));
      });
      const lab = easeOut(seg(t, q.labels, q.labels + 0.4)); [up, down].forEach(e => show(e, lab));
      const stage3 = t < q.mid[0] + 0.5 * (q.mid[1] - q.mid[0]) ? 0 : t < q.far[0] + 0.5 * (q.far[1] - q.far[0]) ? 1 : 2;
      per.forEach((p, k) => show(p, k === stage3 ? 1 : 0));
      pop(e1, easeOut(seg(t, q.end, q.end + 0.4))); pop(e3, easeOut(seg(t, q.scenario, q.scenario + 0.4)));
    } };
  }

  // ── 5: what the paper is, and what it is not about ──
  function paper(sc) {
    const K = Wd.paper, q = Q.paper, f = frame(sc);
    const page = css(el("div", "page", f.root), { top: 700 });
    el("div", "journal", page, K.journal); el("div", "title", page, K.title); el("div", "authors", page, K.authors);   // Latin lines, left to right
    const free = plate(f, K.free, "gold", { right: 156, top: 1300 });
    return { ...f, look: { dim: 0.45, jet: 0.35, border: 1 }, page, update(t) {
      pop(f.small, easeOut(seg(t, 0.2, 0.6))); pop(page, easeOut(seg(t, q.card, q.card + 0.5))); pop(free, easeOut(seg(t, q.free, q.free + 0.4)));
    } };
  }

  // ── 6: the call ──
  function call(sc) {
    const K = Wd.call, q = Q.call, f = frame(sc);
    const icon = svg("svg", { width: 220, height: 220, viewBox: "-60 -60 120 120" }, f.root); css(icon, { position: "absolute", left: 540 - 110, top: 760 });
    svg("circle", { r: 58, fill: "rgba(12,9,6,0.72)" }, icon);
    const ic = svg("g", { fill: "none", stroke: col.gold, "stroke-width": 8, "stroke-linecap": "round", "stroke-linejoin": "round", transform: "scale(0.72)" }, icon);
    svg("path", { d: "M-34,-8 v-14 a10,10 0 0 1 10,-10 h52" }, ic); svg("path", { d: "M18,-44 l12,12 l-12,12" }, ic);
    svg("path", { d: "M34,8 v14 a10,10 0 0 1 -10,10 h-52" }, ic); svg("path", { d: "M-18,44 l-12,-12 l12,-12" }, ic);
    const send = plate(f, K.send, "dark", { right: 156, top: 1080 });
    return { ...f, look: { dim: 0.2, jet: 0.8, border: 0.7 }, fits: [[send, LOW, 36, 1.5]], update(t) {
      pop(f.small, easeOut(seg(t, 0.3, 0.7)));
      const p = easeOut(seg(t, q.icon, q.icon + 0.5));
      css(icon, { opacity: p.toFixed(3), scale: (0.7 + 0.3 * p + 0.04 * Math.sin(2 * Math.PI * Math.max(0, t - q.icon) / 1.3)).toFixed(3) });
      pop(send, easeOut(seg(t, q.send, q.send + 0.4)));
    } };
  }

  const builders = { hook, fuels, warm, line, paper, call };
  const scenes = C.map(sc => Object.assign(builders[sc.key](sc), { sc }));
  await document.fonts.ready;
  await Promise.all(['900 76px "Vazirmatn"', '800 50px "Vazirmatn"', '700 42px "Vazirmatn"', '500 30px "Inter"', '700 52px "Inter"'].map(fnt => document.fonts.load(fnt, "خ۱a")));
  scenes.forEach(s => {
    s.root.style.display = "block";
    s.lines.forEach(l => fit(l, WIDE, 46, 1.4));
    if (s.small) { fit(s.small, WIDE, 36, 1.5); css(s.small, { right: LEFT, top: s.head.offsetTop + s.head.offsetHeight + 2 }); }
    (s.fits || []).forEach(([node, limit, floor, lh]) => fit(node, limit, floor, lh));
    if (s.src.offsetWidth > LOW + 1) throw new Error("sources wider than 828 px: " + s.sc.key);
    if (s.prep) s.prep();
    s.root.style.display = "none";
  });
  const viewAt = (i, dt) => {                          // a scene's view; its first 0.9 s lead over from the last view of the scene before
    const v = keyed(F.view[C[i].key], dt);
    if (i === 0 || dt >= 0.9) return v;
    const pv = keyed(F.view[C[i - 1].key], C[i - 1].length), p = easeInOut(dt / 0.9);
    return v.map((x, k) => lerp(pv[k], x, p));
  };
  window.renderAt = function (t) {
    t = clamp(t, 0, END - 1e-6);
    let i = 0;
    while (i + 1 < C.length && t >= C[i + 1].start) i += 1;
    const sc = C[i], dt = t - sc.start, s = scenes[i], lead = i === 0 ? 1 : easeInOut(seg(dt, 0, 0.6));
    const was = i === 0 ? s.look : scenes[i - 1].look, look = k => lerp(was[k], s.look[k], lead);
    scenes.forEach((x, k) => { x.root.style.display = k === i ? "block" : "none"; (x.rings || []).forEach(r => { if (k !== i) r.setAttribute("opacity", "0"); }); });
    V = viewAt(i, dt);
    const tint = s.update(dt, t) || { cold: 0, warm: 0 };
    earth(V, look("dim"), tint.cold, tint.warm);
    jet(look("jet"), t); border(look("border"));
    const enter = i === 0 ? 1 : easeOut(seg(dt, 0, 0.35));
    css(s.root, { opacity: (0.2 + 0.8 * enter).toFixed(3) });
    segs.forEach((g, k) => { g.style.width = (k < i ? 100 : k > i ? 0 : 100 * dt / sc.length).toFixed(3) + "%"; });
    return i;
  };
  window.renderAt(0);
  window.INFO = { maxTexture: maxTex, renderer: ren.getContext().getParameter(ren.getContext().RENDERER) };
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
