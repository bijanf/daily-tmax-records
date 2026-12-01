/* «این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟» (arctic_fa): window.renderAt(t) draws the frame of time t (seconds) from
   /build/film.json, which src/arctic.py writes (every string, every number, the clock, the cues and the camera).
   Nothing is typed here; the numbers in this file are pixels of the layout.
   The picture is the Earth itself, seen by a camera in space (a pinhole camera; each pixel's ray is cut with the
   sphere in a shader: three.js, WebGL 2): NASA's Blue Marble with the NOAA-21 VIIRS picture of 7 Nov 2026 laid on it
   wherever that picture exists (it ends near 62 N, where the November sun stands too low), three times sharper near
   Iran, and the sea ice of the day on the cap. On it: Iran's border, and lines that follow the ERA5 wind at 250 hPa of
   the same hour (the jet stream), their dashes moving with the wind, lifted above the clouds (the height is drawn
   larger than it is). The film opens low over the rain system, turning, and only then rises.
   Every frame is a pure function of t (several workers render the frames out of order). */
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
// ── vectors, and the camera: it looks at a place (lat, lon) from `range` Earth radii away, tilted by `tilt` degrees off
//    the place's vertical, looking towards the compass direction `head`; `f` is its focal length in pixels ──
const RAD = Math.PI / 180;
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unitv = a => mul(a, 1 / Math.hypot(a[0], a[1], a[2]));
const place = (la, lo) => [Math.cos(la * RAD) * Math.cos(lo * RAD), Math.cos(la * RAD) * Math.sin(lo * RAD), Math.sin(la * RAD)];
function camera(k) {
  const [la, lo, range, tilt, head, f, cx, cy] = k, T = place(la, lo);
  const E = [-Math.sin(lo * RAD), Math.cos(lo * RAD), 0], N = [-Math.sin(la * RAD) * Math.cos(lo * RAD), -Math.sin(la * RAD) * Math.sin(lo * RAD), Math.cos(la * RAD)];
  const H = add(mul(N, Math.cos(head * RAD)), mul(E, Math.sin(head * RAD)));       // along the ground, the way the camera looks
  const C = add(T, add(mul(T, range * Math.cos(tilt * RAD)), mul(H, -range * Math.sin(tilt * RAD))));
  const Fw = unitv(sub(T, C)), U = unitv(add(mul(H, Math.cos(tilt * RAD)), mul(T, Math.sin(tilt * RAD)))), R = cross(Fw, U);
  return { C, F: Fw, U, R, f, cx, cy };
}
// keyframes [t, lat, lon, range, tilt, head, f, cx, cy]: eased between neighbours; range and focal length in logarithms
function keyed(keys, t) {
  const pack = k => [k[1], k[2], Math.log(k[3]), k[4], k[5], Math.log(k[6]), k[7], k[8]];
  const open = v => [v[0], v[1], Math.exp(v[2]), v[3], v[4], Math.exp(v[5]), v[6], v[7]];
  if (t <= keys[0][0]) return open(pack(keys[0]));
  for (let i = 0; i + 1 < keys.length; i++) {
    const a = keys[i], b = keys[i + 1];
    if (t <= b[0]) {                                   // a key that ends in "l" is reached at a steady pace (a path laid out key by key)
      const q = seg(t, a[0], b[0]), p = b[9] === "l" ? q : easeInOut(q), x = pack(a), y = pack(b); return open(x.map((v, k) => lerp(v, y[k], p))); }
  }
  return open(pack(keys[keys.length - 1]));
}
const blend = (a, b, p) => { const x = [a[0], a[1], Math.log(a[2]), a[3], a[4], Math.log(a[5]), a[6], a[7]], y = [b[0], b[1], Math.log(b[2]), b[3], b[4], Math.log(b[5]), b[6], b[7]];
  const v = x.map((q, k) => lerp(q, y[k], p)); return [v[0], v[1], Math.exp(v[2]), v[3], v[4], Math.exp(v[5]), v[6], v[7]]; };

const GLOBE_FS = `
  precision highp float;
  uniform sampler2D tWorld, tDay, tNear, tClose, tIce;
  uniform vec3 uCam, uRt, uUp, uFw;   // the camera: its place (Earth radii) and its right, up and forward directions
  uniform float uF;                   // its focal length (px)
  uniform vec2 uC;                    // where its axis meets the stage (px)
  uniform vec4 uNear, uClose;         // the boxes of the two sharper pictures: lon0, lon1, lat0, lat1
  uniform vec2 uFade;                 // the day's picture fades out between these latitudes (no daylight picture north of them in November)
  uniform float uH, uDim, uCold, uWarm, uHot, uMild, uIce0;   // uIce0: the southern edge of the ice picture (degrees north)
  out vec4 colour;
  float inbox(vec2 u, float m) { return smoothstep(0.0, m, u.x) * smoothstep(0.0, m, 1.0 - u.x) * smoothstep(0.0, m, u.y) * smoothstep(0.0, m, 1.0 - u.y); }
  void main() {
    float X = gl_FragCoord.x, Y = uH - gl_FragCoord.y;
    vec3 rd = normalize(uFw * uF + uRt * (X - uC.x) + uUp * (uC.y - Y));
    float b = dot(uCam, rd), cc = dot(uCam, uCam) - 1.0, disc = b * b - cc;
    float miss = sqrt(max(dot(uCam, uCam) - b * b, 0.0)) - 1.0;       // how far the ray passes above the ground (Earth radii)
    vec3 sky = vec3(0.043, 0.071, 0.125);
    if (disc <= 0.0 || b >= 0.0) {                 // the air above the limb: a soft blue rim on the dark sky
      float g = 0.035, a = (b < 0.0 && miss < g) ? 0.8 * pow(1.0 - miss / g, 2.0) : 0.0;
      colour = vec4(mix(sky, vec3(0.45, 0.66, 0.95), a) * (1.0 - 0.45 * uDim), 1.0); return;
    }
    vec3 p = uCam + (-b - sqrt(disc)) * rd;         // where the ray meets the ground
    float lat = degrees(asin(clamp(p.z, -1.0, 1.0))), lon = degrees(atan(p.y, p.x));
    vec2 uv = vec2((lon + 180.0) / 360.0, (90.0 - lat) / 180.0);
    vec3 c = texture(tWorld, uv).rgb, day = texture(tDay, uv).rgb;
    vec2 un = vec2((lon - uNear.x) / (uNear.y - uNear.x), (uNear.w - lat) / (uNear.w - uNear.z));
    float w1 = inbox(un, 0.04);
    if (w1 > 0.0) day = mix(day, texture(tNear, clamp(un, 0.0, 1.0)).rgb, w1);
    vec2 uc = vec2((lon - uClose.x) / (uClose.y - uClose.x), (uClose.w - lat) / (uClose.w - uClose.z));
    float w2 = inbox(uc, 0.06);
    if (w2 > 0.0) day = mix(day, texture(tClose, clamp(uc, 0.0, 1.0)).rgb, w2);
    float there = smoothstep(0.015, 0.05, max(day.r, max(day.g, day.b))) * (1.0 - smoothstep(uFade.x, uFade.y, lat));
    float ice = lat > uIce0 ? texture(tIce, vec2(uv.x, (90.0 - lat) / (90.0 - uIce0))).r : 0.0;
    c = mix(c, vec3(0.925, 0.95, 0.97), ice * (1.0 - there));    // the sea ice of the day, where the day's picture ends
    c = mix(c, day, there);
    c = mix(c, vec3(0.30, 0.58, 1.0), 0.42 * uCold * smoothstep(50.0, 68.0, lat));          // the cold air of the high latitudes
    c = mix(c, vec3(1.0, 0.40, 0.22), 0.36 * uWarm * (1.0 - smoothstep(16.0, 34.0, lat)));   // the warm air of the low latitudes
    c = mix(c, vec3(0.98, 0.50, 0.45), 0.55 * uHot * smoothstep(62.5, 65.5, lat));           // the belt 64-90 N
    c = mix(c, vec3(0.74, 0.91, 0.69), 0.50 * uMild * (1.0 - smoothstep(22.5, 25.5, abs(lat))));   // the belt 24 S-24 N
    float mu = clamp(dot(p, -rd), 0.0, 1.0);       // how steeply the ray meets the ground
    c *= 0.80 + 0.20 * sqrt(mu);                   // the limb a little darker
    c = mix(c, vec3(0.62, 0.76, 0.98), 0.55 * pow(1.0 - mu, 4.0));    // and hazier
    float edge = clamp(-miss * uF * 0.5, 0.0, 1.0);
    c = mix(sky, c, edge) * (1.0 - 0.62 * uDim);
    colour = vec4(c, 1.0);
  }`;

async function main() {
  const stage = document.getElementById("stage");
  const F = await (await fetch("/build/film.json")).json();
  const C = F.scenes, col = F.colours, END = F.end, Wd = F.words, Q = F.cues;
  for (const k in col) document.documentElement.style.setProperty("--" + k, col[k]);
  async function image(src) { const im = new Image(); im.src = src; await im.decode(); return im; }
  const [imWorld, imDay, imNear, imClose, imIce] = await Promise.all(["/data/" + F.maps.world, "/data/" + F.maps.day, "/data/" + F.maps.near,
    "/data/" + F.maps.close, "/build/" + F.maps.ice].map(image));

  // ── the Earth: one canvas under everything ──
  const ren = new THREE.WebGLRenderer({ antialias: false, alpha: false, preserveDrawingBuffer: true });
  ren.setPixelRatio(1); ren.setSize(1080, 1920, false); ren.outputColorSpace = THREE.LinearSRGBColorSpace;
  stage.appendChild(ren.domElement);
  const maxTex = ren.capabilities.maxTextureSize;
  if (maxTex < Math.max(imWorld.naturalWidth, imDay.naturalWidth, imNear.naturalWidth, imClose.naturalWidth)) throw new Error("a picture wider than the GPU's largest texture: " + maxTex);
  function texture(im, wrap) {
    const t = new THREE.Texture(im); t.flipY = false; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.needsUpdate = true;
    return t;
  }
  const v3 = () => ({ value: new THREE.Vector3() }), box = b => ({ value: new THREE.Vector4(b[0], b[1], b[2], b[3]) });
  const mat = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, depthTest: false,
    vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }", fragmentShader: GLOBE_FS,
    uniforms: { tWorld: { value: texture(imWorld, true) }, tDay: { value: texture(imDay, true) }, tNear: { value: texture(imNear, false) },
                tClose: { value: texture(imClose, false) }, tIce: { value: texture(imIce, true) }, uIce0: { value: F.maps.ice_lat0 },
                uCam: v3(), uRt: v3(), uUp: v3(), uFw: v3(), uF: { value: 1 }, uC: { value: new THREE.Vector2() },
                uNear: box(F.maps.near_box), uClose: box(F.maps.close_box),
                uFade: { value: new THREE.Vector2(F.maps.day_fade[0], F.maps.day_fade[1]) }, uH: { value: 1920 }, uDim: { value: 0 },
                uCold: { value: 0 }, uWarm: { value: 0 }, uHot: { value: 0 }, uMild: { value: 0 } } });
  const scene3 = new THREE.Scene(), cam3 = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  scene3.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
  let V = null, KEY = null;                             // the camera of the frame, and its key
  function look(key) { KEY = key; V = camera(key); }
  function earth(dim, tint) {
    const u = mat.uniforms;
    u.uCam.value.set(...V.C); u.uRt.value.set(...V.R); u.uUp.value.set(...V.U); u.uFw.value.set(...V.F); u.uF.value = V.f; u.uC.value.set(V.cx, V.cy);
    u.uDim.value = dim; u.uCold.value = tint.cold || 0; u.uWarm.value = tint.warm || 0; u.uHot.value = tint.hot || 0; u.uMild.value = tint.mild || 0;
    ren.render(scene3, cam3);
  }
  function project(lat, lon, alt) {                    // stage x, y of a place (alt Earth radii above the ground); in sight or not
    const p = mul(place(lat, lon), 1 + (alt || 0)), d = sub(p, V.C), z = dot(d, V.F);
    if (z <= 1e-6) return { x: 0, y: 0, on: false };
    const a = dot(d, d), b = dot(V.C, d), c = dot(V.C, V.C) - 1, disc = b * b - a * c;
    let on = true;
    if (disc > 0) { const t1 = (-b - Math.sqrt(disc)) / a; if (t1 > 0 && t1 < 1 - 1e-4) on = false; }     // the Earth stands in the way
    return { x: V.cx + V.f * dot(d, V.R) / z, y: V.cy - V.f * dot(d, V.U) / z, on };
  }

  // ── on the Earth: the jet stream's lines (lifted above the clouds) and Iran's border ──
  const over = svg("svg", { class: "over", width: 1080, height: 1920, viewBox: "0 0 1080 1920" }, stage);
  const gJet = svg("g", { fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }, over);
  const JET = F.jet.lines.map((pts, k) => {
    const mean = pts.reduce((s, p) => s + p[2], 0) / pts.length, f = clamp((mean - F.jet.min) / (F.jet.core - F.jet.min));
    return { pts, v: 3.0 * mean, phase: (k * 37) % 64, w: 3 + 3.5 * f,
             path: svg("path", { stroke: col.wind, "stroke-opacity": (0.4 + 0.5 * f).toFixed(2), "stroke-dasharray": "26 38" }, gJet) };
  });
  function trace(pts, alt, graze) {                    // a line in sight of the camera and inside the frame
    let d = "", pen = false;
    for (const p of pts) {
      const q = project(p[0], p[1], alt);
      if (graze && q.on) {                             // a wind line seen nearly edge-on (at the horizon) is left out: the lines pile up there
        const u = place(p[0], p[1]), w = unitv(sub(V.C, u));
        if (dot(u, w) < graze) q.on = false;
      }
      if (!q.on || q.x < -160 || q.x > 1240 || q.y < -160 || q.y > 2080) { pen = false; continue; }
      d += (pen ? "L" : "M") + q.x.toFixed(1) + "," + q.y.toFixed(1); pen = true;
    }
    return d;
  }
  function jet(alpha, t, wide) {
    gJet.setAttribute("opacity", alpha.toFixed(3));
    if (alpha <= 0.001) return;
    const near = wide * clamp(1.25 / Math.pow(KEY[2], 0.25), 1, 1.5);   // a little thicker when the camera is close; `wide` is the scene's own emphasis
    JET.forEach(ln => { ln.path.setAttribute("d", trace(ln.pts, F.jet.alt, 0.16)); ln.path.setAttribute("stroke-width", (ln.w * near).toFixed(1));
      ln.path.setAttribute("stroke-dashoffset", (-(t * ln.v + ln.phase)).toFixed(1)); });
  }
  const gB = svg("g", { fill: "none", "stroke-linejoin": "round" }, over);
  const bUnder = svg("path", { stroke: "rgba(12,9,6,0.55)", "stroke-width": 8 }, gB), bLine = svg("path", { stroke: "#fff", "stroke-width": 3.5 }, gB);
  function border(alpha) {
    gB.setAttribute("opacity", alpha.toFixed(3));
    if (alpha <= 0.001) return;
    const d = trace(F.border, 0); bUnder.setAttribute("d", d); bLine.setAttribute("d", d);
  }
  el("div", null, stage).id = "shade";

  // ── the top: the story's progress and the film's tag ──
  const progress = el("div", null, stage); progress.id = "progress";
  const segs = C.map(() => el("i", null, el("div", "seg", progress)));
  el("div", null, stage, Wd.tag).id = "tag";

  // a scene's frame: the headline's plates, the small line under them, the sources
  function frame(sc) {
    const root = el("div", "scene", stage), head = el("div", "head", root);
    const lines = sc.title.split(" // ").map(s => { const ln = el("div", "line", head); marked(ln, s); return ln; });
    const small = sc.small ? el("div", "plate", root) : null;        // the small line: one plate, of one line or two (« // »)
    if (small) sc.small.split(" // ").forEach((part, k) => { if (k) el("br", null, small); small.appendChild(document.createTextNode(part)); });
    const src = el("div", "sources", root); sc.source.split(" // ").forEach(s => el("span", null, src, s));
    return { root, head, lines, small, src, plates: [] };
  }
  function plate(f, s, cls, o) {                       // a plate of one line, or of more (« // »)
    const p = css(el("div", "plate " + (cls || ""), f.root), o || {});
    s.split(" // ").forEach((part, k) => { if (k) el("br", null, p); marked(p, part); });
    f.plates.push(p); return p;
  }
  function chip(f, s, cls) { const c = el("div", "chip " + (cls || ""), f.root, s); c.pin = el("div", "pin", f.root); return c; }
  // a chip (or a plate) beside its place: "above" (centred over it), "below", "right" or "left"; kept inside the column
  function pinAt(c, at, side, p) {
    const q = project(at[0], at[1], 0), w = c.offsetWidth, h = c.offsetHeight, hi = q.y < 1000 ? RIGHT : LOWRIGHT;
    let x = q.x - w / 2, y = q.y - h - 22;
    if (side === "right") { x = q.x + 24; y = q.y - h / 2; }
    if (side === "left") { x = q.x - w - 24; y = q.y - h / 2; }
    if (side === "below") { y = q.y + 22; }
    css(c, { left: clamp(x, LEFT, hi - w), top: y });
    const seen = q.on && q.y > 200 && q.y < 1560 ? p : 0; show(c, seen);
    if (c.pin) { css(c.pin, { left: q.x, top: q.y }); show(c.pin, seen); }
    return q;
  }

  // ── 1: low over the rain system, turning; the question and its answer; then up, until the system is one link of the chain ──
  function hook(sc) {
    const f = frame(sc), q = Q.hook, H = Wd.hook;
    const iran = chip(f, H.iran), sys = chip(f, H.system);
    sys.pin.style.display = "none";
    return { ...f, look: { dim: 0, jet: 1, border: 1, wide: 1.5 }, update(t) {
      pop(f.small, easeOut(seg(t, q.answer, q.answer + 0.45)));
      // the two names on the picture step aside while the camera rises (they would slide across the frame)
      const still = t < q.rise[0] ? 1 : Math.max(1 - seg(t, q.rise[0], q.rise[0] + 0.3), seg(t, q.rise[1] - 0.1, q.rise[1] + 0.3));
      const low = t < (q.rise[0] + q.rise[1]) / 2;      // the names change their places while they are away
      pinAt(iran, low ? F.places.iran_low : F.places.iran, "right", still);
      pinAt(sys, F.places.system_low, "above", low ? still : 0);   // the date stands on the low pass only: on the whole Earth it would cover the system
    } };
  }

  // ── 2: the system on the jet stream's waves, as on most rainy days ──
  function waves(sc) {
    const f = frame(sc), q = Q.waves, jt = chip(f, Wd.waves.jet), pole = chip(f, Wd.waves.pole);
    jt.pin.style.display = "none";
    return { ...f, look: { dim: 0, jet: 1, border: 1, wide: 1.7 }, update(t) {
      pinAt(jt, F.places.jet, "above", easeOut(seg(t, q.jet, q.jet + 0.4)));
      pinAt(pole, F.places.pole, "below", easeOut(seg(t, q.pole, q.pole + 0.4)));
    } };
  }

  // ── 3: the first fuel's two ends on the Earth, each with its measured warming; the conclusion and its hedge together ──
  function warm(sc) {
    const K = Wd.warm, q = Q.warm, f = frame(sc);
    const more = plate(f, K.more, "more"), less = plate(f, K.less, "less");
    const so = plate(f, K.so, ""), hedge = plate(f, K.hedge, "dark");
    [so, hedge].forEach(e => css(e, { fontSize: "44px", lineHeight: "66px" }));
    return { ...f, look: { dim: 0, jet: 0.35, border: 0.8, wide: 1 }, fits: [[more, LOW, 40, 1.5], [less, LOW, 40, 1.5], [so, LOW, 34, 1.5], [hedge, LOW, 34, 1.5]],
      prep() { css(so, { right: 156, top: 1252 }); css(hedge, { right: 156, top: 1252 + so.offsetHeight + 10 });
        if (1252 + so.offsetHeight + 10 + hedge.offsetHeight > 1410) throw new Error("the warming scene's two lines reach the sources"); },
      update(t) {
      const a = easeOut(seg(t, q.more, q.more + 0.6)), b = easeOut(seg(t, q.less, q.less + 0.6));
      pinAt(less, [K.at_less[0], KEY[1] + K.at_less[1]], "above", b);
      pinAt(more, [K.at_more[0], KEY[1] + K.at_more[1]], "above", a);
      const s = easeOut(seg(t, q.so, q.so + 0.4)); pop(so, s); pop(hedge, s);        // the hedge lands with the conclusion
      return { hot: a, mild: b };
    } };
  }

  // ── 4: what the paper shows, in plain words, over the Arctic ──
  function paper(sc) {
    const K = Wd.paper, q = Q.paper, f = frame(sc);
    const how = plate(f, K.how, ""), when = chip(f, K.when, "");
    when.pin.style.display = "none";
    css(how, { fontSize: "44px", lineHeight: "66px" });
    return { ...f, look: { dim: 0.15, jet: 0.9, border: 0, wide: 1.3 }, fits: [[how, LOW, 36, 1.5]],
      prep() { css(how, { right: 156, top: 1196 }); css(when, { left: "auto", right: 156, top: 1196 - when.offsetHeight - 12 });
        if (1196 + how.offsetHeight > 1410) throw new Error("the paper scene's lines reach the sources"); },
      update(t) {
      pop(how, easeOut(seg(t, q.how, q.how + 0.4))); show(when, easeOut(seg(t, q.how, q.how + 0.4)));
    } };
  }

  // ── 5: what the paper is not about; the paper itself ──
  function limit(sc) {
    const K = Wd.limit, q = Q.limit, f = frame(sc);
    const page = css(el("div", "page", f.root), { top: 0 });
    el("div", "journal", page, K.journal); el("div", "title", page, K.title); el("div", "authors", page, K.authors);   // Latin lines, left to right
    return { ...f, look: { dim: 0.3, jet: 0.5, border: 1, wide: 1 }, page,
      prep() { css(page, { top: f.small.offsetTop + f.small.offsetHeight + 26 }); },
      update(t) {
      pop(f.small, easeOut(seg(t, 0.2, 0.6))); pop(page, easeOut(seg(t, q.card, q.card + 0.5)));
    } };
  }

  // ── 6: the call, and one question for the comments ──
  function call(sc) {
    const K = Wd.call, q = Q.call, f = frame(sc);
    const icon = svg("svg", { width: 200, height: 200, viewBox: "-60 -60 120 120" }, f.root); css(icon, { position: "absolute", left: 540 - 100, top: 770 });
    svg("circle", { r: 58, fill: "rgba(12,9,6,0.72)" }, icon);
    const ic = svg("g", { fill: "none", stroke: col.gold, "stroke-width": 8, "stroke-linecap": "round", "stroke-linejoin": "round", transform: "scale(0.72)" }, icon);
    svg("path", { d: "M-34,-8 v-14 a10,10 0 0 1 10,-10 h52" }, ic); svg("path", { d: "M18,-44 l12,12 l-12,12" }, ic);
    svg("path", { d: "M34,8 v14 a10,10 0 0 1 -10,10 h-52" }, ic); svg("path", { d: "M-18,44 l-12,-12 l12,-12" }, ic);
    const ask = plate(f, K.ask, "dark", { right: 156, top: 1090 });
    return { ...f, look: { dim: 0.2, jet: 0.8, border: 0.7, wide: 1 }, fits: [[ask, LOW, 36, 1.5]], update(t) {
      pop(f.small, easeOut(seg(t, 0.3, 0.7)));
      const p = easeOut(seg(t, q.icon, q.icon + 0.5));
      css(icon, { opacity: p.toFixed(3), scale: (0.7 + 0.3 * p + 0.04 * Math.sin(2 * Math.PI * Math.max(0, t - q.icon) / 1.3)).toFixed(3) });
      pop(ask, easeOut(seg(t, q.ask, q.ask + 0.4)));
    } };
  }

  const builders = { hook, waves, warm, paper, limit, call };
  const scenes = C.map(sc => Object.assign(builders[sc.key](sc), { sc }));
  await document.fonts.ready;
  await Promise.all(['900 76px "Vazirmatn"', '800 50px "Vazirmatn"', '700 42px "Vazirmatn"', '500 30px "Inter"', '700 52px "Inter"'].map(fnt => document.fonts.load(fnt, "خ۱a")));
  look(keyed(F.view[C[0].key], 0));
  scenes.forEach(s => {
    s.root.style.display = "block";
    s.lines.forEach(l => fit(l, WIDE, 46, 1.4));
    if (s.small) { fit(s.small, WIDE, 36, 1.5); css(s.small, { right: LEFT, top: s.head.offsetTop + s.head.offsetHeight + 2 }); }
    (s.fits || []).forEach(([node, limit, floor, lh]) => fit(node, limit, floor, lh));
    if (s.src.offsetWidth > LOW + 1) throw new Error("sources wider than 828 px: " + s.sc.key);
    if (s.prep) s.prep();
    s.root.style.display = "none";
  });
  const viewAt = (i, dt) => {                          // a scene's camera; its first second leads over from the last camera of the scene before
    const v = keyed(F.view[C[i].key], dt);
    if (i === 0 || dt >= F.lead) return v;
    return blend(keyed(F.view[C[i - 1].key], C[i - 1].length), v, easeInOut(dt / F.lead));
  };
  window.renderAt = function (t) {
    t = clamp(t, 0, END - 1e-6);
    let i = 0;
    while (i + 1 < C.length && t >= C[i + 1].start) i += 1;
    const sc = C[i], dt = t - sc.start, s = scenes[i], lead = i === 0 ? 1 : easeInOut(seg(dt, 0, 0.6));
    const was = i === 0 ? s.look : scenes[i - 1].look, lk = k => lerp(was[k], s.look[k], lead);
    scenes.forEach((x, k) => { x.root.style.display = k === i ? "block" : "none"; });
    look(viewAt(i, dt));
    const tint = s.update(dt, t) || {};
    earth(lk("dim"), tint);
    jet(lk("jet"), t, lk("wide")); border(lk("border"));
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
