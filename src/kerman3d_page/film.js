/* «زمینِ رفسنجان پایین می‌رود» in daylight 3D (kerman_fa, version 3): the audited timeline of src/kerman.py (words, numbers,
   clock and cues from /build/film.json, written by src/kerman3d.py) on the real relief of the Rafsanjan plain (SRTM) with
   its Landsat pictures, the radar's sinking applied to the ground (exaggerated, as the screen says), the photographs moving
   with their depth, and the Alborz reel's paper cards. Every frame is a pure function of t. */
import * as THREE from "/vendor/three.module.min.js";
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - p, 3);
const easeInOut = p => p * p * (3 - 2 * p);
const bump = p => Math.sin(Math.PI * clamp(p));
const lerp = (a, b, p) => a + (b - a) * p;
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" && k !== "zIndex" && k !== "opacity" ? o[k] + "px" : String(o[k]); return e; }
function marked(parent, s) {
  s.split(/(\{[^}]*\})/).forEach(part => { if (!part) return; if (part[0] === "{") el("span", "key", parent, part.slice(1, -1)); else parent.appendChild(document.createTextNode(part)); });
}
function decimals(parent, s) {
  s.split(/([۰-۹]+٫[۰-۹]+)/).forEach((part, k) => { if (!part) return; if (k % 2) el("span", "dec", parent, part); else parent.appendChild(document.createTextNode(part)); });
  return parent;
}
function keyed(keys, t) {
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 0; i + 1 < keys.length; i++) { const a = keys[i], b = keys[i + 1];
    if (t <= b[0]) { const p = easeInOut(seg(t, a[0], b[0])); return a.slice(1).map((v, k) => lerp(v, b[k + 1], p)); } }
  return keys[keys.length - 1].slice(1);
}
const KM = 6371.0, SVG = "http://www.w3.org/2000/svg";
function svg(tag, attrs, parent) { const e = document.createElementNS(SVG, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
const fy = s => String(s).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);

// the cameras: [t, lon, lat, distance km, azimuth from north towards the camera, elevation, VE, fov]
const CAM = {
  over:  [[0, 57.4, 29.4, 2700, 178, 60, 4, 40], [1.2, 57.0, 29.9, 2100, 182, 62, 4, 40], [2.2, 55.75, 30.72, 420, 186, 66, 4, 40]],
  dive:  [[2.2, 55.70, 30.80, 110, 190, 62, 1.5, 42], [3.0, 55.66, 30.84, 62, 196, 38, 1.5, 44], [14, 55.68, 30.83, 56, 214, 33, 1.5, 44]],
  // the plain from the first frame (cue over = 0, since 2 Dec 2026): a slow push in, then the dive's own drift
  plain: [[0, 55.665, 30.835, 70, 191, 41, 1.5, 44], [3.0, 55.66, 30.84, 62, 196, 38, 1.5, 44], [14, 55.68, 30.83, 56, 214, 33, 1.5, 44]],
  wells: [[0, 55.80, 30.62, 85, 168, 40, 1.5, 44], [14, 55.84, 30.60, 76, 152, 36, 1.5, 44]],
};

async function main() {
  const stage = document.getElementById("stage");
  const F = await (await fetch("/build/film.json")).json();
  const END = F.end, Q = F.cues, W = F.words, SINK = F.numbers.sink;
  async function image(file) { const im = new Image(); im.src = "/build/" + file; await im.decode(); return im; }
  function texture(im) { const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; }
  const empty = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); empty.needsUpdate = true;
  const ren = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  ren.setPixelRatio(1); ren.setSize(1080, 1920); ren.setClearColor(0x000000, 0); ren.outputColorSpace = THREE.LinearSRGBColorSpace;
  css(ren.domElement, { position: "absolute", left: 0, top: 0 }); stage.appendChild(ren.domElement);
  const cam = new THREE.PerspectiveCamera(40, 1080 / 1920, 0.05, 30000); cam.up.set(0, 0, 1);

  // ── the terrains: the plain (with the sinking rate per point) and Iran (for the opening) ──
  const TER = {};
  for (const [name, T] of Object.entries(F.terrains)) {
    const H = T.heights, [W0, S0, E0, N0] = T.box, LONC = (W0 + E0) / 2, LATC = (S0 + N0) / 2;
    const KX = 111.32 * Math.cos(LATC * Math.PI / 180), KY = 110.574, xy = (lon, lat) => [(lon - LONC) * KX, (lat - LATC) * KY];
    const hts = new Float32Array(await (await fetch("/build/" + H.file)).arrayBuffer());
    const rate = T.rate ? new Float32Array(await (await fetch("/build/" + T.rate)).arrayBuffer()) : new Float32Array(hts.length);
    const n = H.nx * H.ny, pos = new Float32Array(3 * n), uv = new Float32Array(2 * n), hh = new Float32Array(n), rr = new Float32Array(n);
    for (let j = 0; j < H.ny; j++) for (let i = 0; i < H.nx; i++) {
      const k = j * H.nx + i, lon = lerp(H.lon0, H.lon1, i / (H.nx - 1)), lat = lerp(H.lat0, H.lat1, j / (H.ny - 1)), [x, y] = xy(lon, lat);
      pos[3 * k] = x; pos[3 * k + 1] = y; hh[k] = hts[k] / 1000; rr[k] = rate[k]; uv[2 * k] = (lon - W0) / (E0 - W0); uv[2 * k + 1] = (N0 - lat) / (N0 - S0);
    }
    const idx = new Uint32Array(6 * (H.nx - 1) * (H.ny - 1)); let q = 0;
    for (let j = 0; j + 1 < H.ny; j++) for (let i = 0; i + 1 < H.nx; i++) { const a = j * H.nx + i, b = a + 1, c = a + H.nx, d = c + 1; idx[q++] = a; idx[q++] = c; idx[q++] = b; idx[q++] = b; idx[q++] = c; idx[q++] = d; }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3)); geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    geo.setAttribute("h", new THREE.BufferAttribute(hh, 1)); geo.setAttribute("r", new THREE.BufferAttribute(rr, 1)); geo.setIndex(new THREE.BufferAttribute(idx, 1));
    const mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3,
      uniforms: { tGround: { value: texture(await image(T.ground.file)) }, tThen: { value: T.ground_then ? texture(await image(T.ground_then.file)) : empty },
                  tDrape: { value: T.sink ? texture(await image(T.sink)) : empty }, uDrape: { value: 0 }, uWipe: { value: -1 }, uVE: { value: 1.5 }, uSink: { value: 0 },
                  uFog: { value: new THREE.Color("#E3D7C2") }, uFogNear: { value: 900 }, uFogFar: { value: 4200 } },
      vertexShader: `in float h; in float r; out vec2 vUv; out float vDist; uniform float uVE, uSink;
        void main() { vUv = uv; vec3 p = position; p.z = h * uVE - r * uSink - (p.x * p.x + p.y * p.y) / (2.0 * ${KM.toFixed(1)});
          vec4 mv = modelViewMatrix * vec4(p, 1.0); vDist = -mv.z; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `precision highp float; uniform sampler2D tGround, tThen, tDrape; uniform float uDrape, uWipe, uFogNear, uFogFar; uniform vec3 uFog;
        in vec2 vUv; in float vDist; out vec4 colour;
        void main() { vec3 c = vUv.x < uWipe ? texture(tThen, vUv).rgb : texture(tGround, vUv).rgb;
          float line = uWipe > 0.0 && uWipe < 1.0 ? exp(-pow((vUv.x - uWipe) / 0.0025, 2.0)) : 0.0; c = mix(c, vec3(1.0, 0.86, 0.45), line);
          vec4 o = texture(tDrape, vUv); c = mix(c, o.rgb, o.a * uDrape);
          float f = smoothstep(uFogNear, uFogFar, vDist); colour = vec4(mix(c, uFog, 0.72 * f), 1.0); }` });
    const scene = new THREE.Scene(); scene.add(new THREE.Mesh(geo, mat));
    const heightAt = (lon, lat) => { const i = Math.round((lon - H.lon0) / (H.lon1 - H.lon0) * (H.nx - 1)), j = Math.round((lat - H.lat0) / (H.lat1 - H.lat0) * (H.ny - 1));
      const k = clamp(j, 0, H.ny - 1) * H.nx + clamp(i, 0, H.nx - 1); return [hts[k] / 1000, rate[k]]; };
    TER[name] = { mat, scene, xy, heightAt };
  }
  // Kerman province's outline on the Iran terrain, a little above the ground
  const ringMat = new THREE.LineBasicMaterial({ color: 0xF2B544 });
  const ring = new THREE.Group(); TER.iran.scene.add(ring);
  function ringAt(ve) { ring.clear(); for (const r of F.zoom.kerman) { const pts = r.map(([lo, la]) => { const [x, y] = TER.iran.xy(lo, la); return new THREE.Vector3(x, y, TER.iran.heightAt(lo, la)[0] * ve + 2.5 - (x * x + y * y) / (2 * KM)); });
    ring.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), ringMat)); } }
  let RVE = -1;
  function look(T, v) {
    const [lon, lat, d, az, elv, ve, fov] = v, [x, y] = T.xy(lon, lat), A = az * Math.PI / 180, E = elv * Math.PI / 180, gz = T.heightAt(lon, lat)[0] * ve;
    cam.fov = fov; cam.updateProjectionMatrix();
    cam.position.set(x + d * Math.sin(A) * Math.cos(E), y + d * Math.cos(A) * Math.cos(E), gz + d * Math.sin(E)); cam.lookAt(x, y, gz);
    T.mat.uniforms.uVE.value = ve; T.mat.uniforms.uFogNear.value = 1.2 * d; T.mat.uniforms.uFogFar.value = 4 * d;
    return ve;
  }
  function screenOf(T, lon, lat, ve, sinkKm) {
    const [x, y] = T.xy(lon, lat), [hk, r] = T.heightAt(lon, lat), v = new THREE.Vector3(x, y, hk * ve - r * sinkKm - (x * x + y * y) / (2 * KM)).project(cam);
    return { x: (v.x + 1) / 2 * 1080, y: (1 - v.y) / 2 * 1920, on: v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 };
  }

  // ── the photographs, each moving with its depth ──
  const DEPTH_FS = `precision highp float; uniform sampler2D tImg, tDepth; uniform vec2 uShift; uniform float uZoom; out vec4 colour;
    void main() { vec2 uv = vec2(gl_FragCoord.x / 1080.0, 1.0 - gl_FragCoord.y / 1920.0), c = vec2(0.5, 0.44); vec2 p = (uv - c) / uZoom + c;
      float d = texture(tDepth, p).r; vec2 q = p + uShift * (d - 0.45); d = texture(tDepth, q).r; q = p + uShift * (d - 0.45);
      colour = vec4(texture(tImg, clamp(q, 0.002, 0.998)).rgb, 1.0); }`;
  const PHOTO = {};
  for (const key of Object.keys(F.photos)) {
    const P = F.photos[key], im = await image(P.file), dp = await image(P.file.replace("photo_", "depth_").replace(".jpg", ".png"));
    const r = new THREE.WebGLRenderer({ antialias: false, alpha: false, preserveDrawingBuffer: true }); r.setPixelRatio(1); r.setSize(1080, 1920); r.outputColorSpace = THREE.LinearSRGBColorSpace;
    const tx = t => { const x = new THREE.Texture(t); x.flipY = false; x.colorSpace = THREE.NoColorSpace; x.generateMipmaps = false; x.minFilter = x.magFilter = THREE.LinearFilter; x.needsUpdate = true; return x; };
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, fragmentShader: DEPTH_FS, vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }",
      uniforms: { tImg: { value: tx(im) }, tDepth: { value: tx(dp) }, uShift: { value: new THREE.Vector2() }, uZoom: { value: 1 } } });
    const sc = new THREE.Scene(); sc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m)); const oc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    css(r.domElement, { position: "absolute", left: 0, top: 0, display: "none", filter: P.tone || "none" }); stage.appendChild(r.domElement);
    PHOTO[key] = { P, show(alpha, u) { r.domElement.style.display = alpha > 0 ? "block" : "none"; r.domElement.style.opacity = clamp(alpha).toFixed(3);
      if (alpha > 0) { m.uniforms.uZoom.value = lerp(P.zoom[0], P.zoom[1], clamp(u)) + 0.035; m.uniforms.uShift.value.set(0.03 * (2 * u - 1), -0.01 * (2 * u - 1)); r.render(sc, oc); } } };
  }

  // ── the paper ──
  const prog = el("div", null, stage); prog.id = "progress"; const segs = F.scenes.map(() => el("i", null, el("div", "seg", prog)));
  el("div", "tagbar", stage, "کرمان");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "smallcard", stage), sc = el("div", "sc", smc);
  const src = el("div", "sources", stage, ""), photoLine = el("div", "photoline", stage, "");
  const place = el("div", "place", stage, W.sink.province);
  const chipB = el("div", "chip red", stage, W.sink.bahreman), chipR = el("div", "chip dark", stage, W.sink.rafsanjan);
  const dotB = css(el("div", "abs", stage), { width: 18, height: 18, borderRadius: "50%", background: "#A03129", boxShadow: "0 0 0 4px #FBF7F0", zIndex: 4 });
  const dotR = css(el("div", "abs", stage), { width: 16, height: 16, borderRadius: "50%", background: "#2E2118", boxShadow: "0 0 0 3px #FBF7F0", zIndex: 4 });
  const xnote = el("div", "xnote", stage, `فرونشست ${fy(F.sink_x)} برابر بزرگ‌تر نمایش داده شده`);
  // the legend of the radar's colours (cm a year), on paper
  const leg = el("div", "legend3d", stage); el("div", "t", leg, W.sink.legend);
  css(el("div", "abs", leg), { position: "relative", height: "16px", width: "300px", borderRadius: "8px", margin: "8px 0 4px",
    background: "linear-gradient(90deg, rgb(255,196,92), rgb(255,92,52), rgb(232,36,50), rgb(255,214,222))" });
  const lt = el("div", "ticks", leg); F.legend.forEach(([v, s]) => { const e = el("span", null, lt, s); e.v = v; });
  // the pole: a well casing anchored deep, the ground falling along it with a person on it (paper card, soil)
  const PX = 90, drop = SINK.drop_m * PX, man = F.person_m * PX, X0 = 110, X1 = 496, G0 = 1150, BOT = 1470, POLE = 232;
  const pc = el("div", "cardbox", stage); css(pc, { left: X0 - 14, top: 990, width: X1 - X0 + 28, height: BOT - 990 });
  const sv = svg("svg", { width: 1080, height: 1920, viewBox: "0 0 1080 1920" }, stage); css(sv, { position: "absolute", left: 0, top: 0, zIndex: 3, overflow: "visible" });
  const clip = svg("clipPath", { id: "pcl" }, svg("defs", {}, sv)); svg("rect", { x: X0 - 14, y: 990, width: X1 - X0 + 28, height: BOT - 990, rx: 26 }, clip);
  const g = svg("g", { "clip-path": "url(#pcl)" }, sv);
  const soil = svg("rect", { x: X0 - 14, width: X1 - X0 + 28, fill: "#8B6A48" }, g);
  const soilLine = svg("line", { x1: X0 - 14, x2: X1 + 14, stroke: "#5A3A22", "stroke-width": 4 }, g);
  svg("line", { x1: X0, x2: X1, y1: G0, y2: G0, stroke: "#2E2118", "stroke-width": 3, "stroke-dasharray": "12 10" }, g);
  svg("rect", { x: POLE - 9, y: G0 - 70, width: 18, height: BOT - G0 + 70, rx: 4, fill: "#D9DDE2", stroke: "#6E757C", "stroke-width": 2 }, g);
  const person = svg("g", { fill: "#2E2118" }, g); const u_ = man / 1.75;
  svg("circle", { cx: 0, cy: -man + 0.12 * u_, r: 0.12 * u_ }, person);
  svg("path", { d: `M${-0.2 * u_},${-man + 0.27 * u_} h${0.4 * u_} l${0.06 * u_},${0.62 * u_} h${-0.1 * u_} l${-0.02 * u_},${-0.5 * u_} h${-0.04 * u_} v${0.5 * u_} l0,${0.73 * u_} h${-0.13 * u_} l${-0.02 * u_},${-0.62 * u_} l${-0.02 * u_},${0.62 * u_} h${-0.13 * u_} v${-0.73 * u_} v${-0.5 * u_} h${-0.04 * u_} l${-0.02 * u_},${0.5 * u_} h${-0.1 * u_} z` }, person);
  const bracket = svg("path", { d: "", fill: "none", stroke: "#A03129", "stroke-width": 5, "stroke-linecap": "round" }, g);
  const tOld = el("div", "lab", stage, W.sink.then), year = el("div", "lab", stage, ""), tag = decimals(el("div", "tag", stage), W.sink.tag), pers = decimals(el("div", "lab", stage), W.sink.person);
  const Y = ["۱۳۹۳", "۱۳۹۴", "۱۳۹۵", "۱۳۹۶", "۱۳۹۷", "۱۳۹۸", "۱۳۹۹", "۱۴۰۰", "۱۴۰۱"];
  // the wipe's year chips and the plain's town
  const cThen = el("div", "chip", stage, W.wells.then), cNow = el("div", "chip red", stage, W.wells.now);
  // the warm chart on paper: CRU TS 4.10 over the plain, each year and the 11-year mean, the two periods' means
  const A = F.air, wc = el("div", "cardbox", stage), CX0 = 150, CX1 = 900, CY0 = 1360, CY1 = 1050, V0 = 14.6, V1 = 18.6;
  css(wc, { left: 80, top: 960, width: 920, height: 480 });
  const xs = y => CX0 + (y - 1951) / 74 * (CX1 - CX0), ys = v => CY0 - (v - V0) / (V1 - V0) * (CY0 - CY1);
  const cv = svg("svg", { width: 1080, height: 1920, viewBox: "0 0 1080 1920" }, stage); css(cv, { position: "absolute", left: 0, top: 0, zIndex: 3, overflow: "visible" });
  svg("line", { x1: CX0, x2: CX1, y1: CY0 + 18, y2: CY0 + 18, stroke: "rgba(46,33,24,.35)", "stroke-width": 3 }, cv);
  const m1 = svg("line", { x1: xs(1951), x2: xs(1980), y1: ys(A.first), y2: ys(A.first), stroke: "#5f86ad", "stroke-width": 5, "stroke-dasharray": "14 10" }, cv);
  const m2 = svg("line", { x1: xs(1996), x2: xs(2025), y1: ys(A.last), y2: ys(A.last), stroke: "#A03129", "stroke-width": 5, "stroke-dasharray": "14 10" }, cv);
  const thin = svg("path", { d: "", fill: "none", stroke: "rgba(46,33,24,.35)", "stroke-width": 2.5 }, cv);
  const bold = svg("path", { d: "", fill: "none", stroke: "#A03129", "stroke-width": 8, "stroke-linecap": "round", "stroke-linejoin": "round" }, cv);
  const tip = svg("circle", { r: 12, fill: "#A03129", stroke: "#FBF7F0", "stroke-width": 4 }, cv);
  const gapT = decimals(el("div", "tag", stage), W.warm.gap), wFirst = el("div", "tick", stage, W.warm.first), wLast = el("div", "tick", stage, W.warm.last), wUnit = el("div", "lab", stage, W.warm.unit);
  const pathOf = pts => pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join("");
  const PTS = A.series.map(p => [xs(p[0]), ys(p[1])]), SM = A.smooth.filter(p => p[1] !== null).map(p => [xs(p[0]), ys(p[1])]);
  // the crack under Kerman
  const ck = svg("svg", { width: 1080, height: 1920, viewBox: "0 0 1080 1920" }, stage); css(ck, { position: "absolute", left: 0, top: 0, zIndex: 2, overflow: "visible" });
  let sd = 1405; const rn = () => (sd = (Math.imul(sd, 1664525) + 1013904223) >>> 0) / 4294967296;
  const mid = [[1100, 1240, 16]]; for (let x = 1100; x > -30;) { x -= 18 + 30 * rn(); mid.push([x, 1240 + (rn() - 0.5) * 46 + 14 * Math.sin(x / 110), 4 + 16 * Math.pow(rn(), 1.5) * (0.4 + 0.6 * x / 1100)]); }
  const poly = [...mid.map(p => [p[0], p[1] - p[2] / 2]), ...mid.slice().reverse().map(p => [p[0], p[1] + p[2] / 2])];
  const cclip = svg("clipPath", { id: "ckc" }, svg("defs", {}, ck)), open = svg("rect", { x: 1080, y: 1100, width: 0, height: 300 }, cclip);
  const gC = svg("g", { "clip-path": "url(#ckc)" }, ck); svg("path", { d: pathOf(poly) + "Z", fill: "#1a0f08" }, gC);

  await document.fonts.ready;
  // widths are measured once, while shown: a hidden element measures 0 (version 3's first render put chips past the edge)
  [place, chipB, chipR, cThen, cNow].forEach(e => { e.style.display = "block"; e.w = e.offsetWidth; e.style.display = "none"; });
  [...lt.children].forEach(e => css(e, { left: 300 * (e.v - 2) / 26 - e.offsetWidth / 2 }));
  css(wFirst, { left: xs(1951) - wFirst.offsetWidth / 2, top: CY0 + 26 }); css(wLast, { left: xs(2025) - wLast.offsetWidth / 2, top: CY0 + 26 });
  css(wUnit, { left: CX1 - wUnit.offsetWidth, top: 980 }); css(gapT, { left: xs(2025) - gapT.offsetWidth - 46, top: (ys(A.first) + ys(A.last)) / 2 - 37 });

  function setWords(title, small, k, low) {
    if (hc.dataset.k !== k) { hc.dataset.k = k; hc.innerHTML = ""; title.split(" // ").forEach(s => marked(el("span", "line", hc), s));
      sc.innerHTML = ""; (small ? small.split(" // ") : []).forEach(s => decimals(el("span", "s" + (/[؟?]$/.test(s) ? " ask" : ""), sc), s));
      const ss = [...sc.children]; let fs = 40; while (fs > 28 && Math.max(0, ...ss.map(e => e.scrollWidth)) > 768) { fs -= 1; ss.forEach(e => { e.style.fontSize = fs + "px"; e.style.lineHeight = Math.round(fs * 1.45) + "px"; }); }
      const ls = [...hc.children]; let hf = 62; while (hf > 44 && Math.max(...ls.map(e => e.scrollWidth)) > 768) { hf -= 1; ls.forEach(e => { e.style.fontSize = hf + "px"; e.style.lineHeight = Math.round(hf * 1.39) + "px"; }); } }
    css(head, { top: low ? 880 : 256 }); css(smc, { top: (low ? 880 : 256) + hc.offsetHeight + 16, display: small ? "flex" : "none" });
    return { lines: [...hc.children], smalls: [...sc.children] };
  }
  const ALL = [place, chipB, chipR, dotB, dotR, xnote, leg, pc, sv, tOld, year, tag, pers, cThen, cNow, wc, cv, gapT, wFirst, wLast, wUnit, ck, photoLine];
  window.renderAt = function (t) {
    t = clamp(t, 0, END - 1e-6);
    let i = 0; while (i + 1 < F.scenes.length && t >= F.scenes[i + 1].start) i += 1;
    const S = F.scenes[i], dt = t - S.start, key = S.key, q = Q[key];
    ALL.forEach(e => { e.style.display = "none"; }); Object.values(PHOTO).forEach(P => P.show(0, 0)); ren.domElement.style.display = "none";
    segs.forEach((e, k) => { e.style.width = k < i ? "100%" : k === i ? (100 * clamp(dt / S.length)).toFixed(1) + "%" : "0"; });
    let words = [S.title, S.small, key], low = false, smallAt = S.small_at, lt0 = dt;
    if (key === "sink") {
      if (dt < q.over) {                                 // over Kerman province, «کرمان» large, diving (2.2 s in version 3)
        const v = keyed(CAM.over, dt), T = TER.iran, ve = look(T, v); T.mat.uniforms.uSink.value = 0; T.mat.uniforms.uDrape.value = 1 - easeInOut(seg(dt, 1.3, 1.9)); T.mat.uniforms.uWipe.value = -1;
        ring.visible = false;
        ren.domElement.style.display = "block"; ren.render(T.scene, cam);
        const p = screenOf(T, F.zoom.label[1], F.zoom.label[0], ve, 0);
        css(place, { display: "block", left: clamp(p.x, 300, 780) - place.w / 2, top: p.y - 130, opacity: 1 - seg(dt, 1.2, 2.0) });
      } else {                                           // the plain: the radar's glow, then the ground falling year by year
        const v = keyed(q.over > 0 ? CAM.dive : CAM.plain, dt), T = TER.plain, ve = look(T, v);
        const pp = easeInOut(seg(dt, q.pole[0], q.pole[1])), yrs = pp * SINK.years_B, sinkKm = yrs / 100 * F.sink_x / 1000;
        T.mat.uniforms.uSink.value = sinkKm; T.mat.uniforms.uWipe.value = -1;
        T.mat.uniforms.uDrape.value = easeOut(seg(dt, q.glow[0], q.glow[1])) * 0.95;
        ren.domElement.style.display = "block"; ren.render(T.scene, cam);
        const pb = screenOf(T, F.places.fastest[1], F.places.fastest[0], ve, sinkKm), pr = screenOf(T, F.places.rafsanjan[1], F.places.rafsanjan[0], ve, sinkKm);
        const aB = easeOut(seg(dt, q.chips[0], q.chips[0] + 0.4)), aR = easeOut(seg(dt, q.chips[1], q.chips[1] + 0.4));
        if (pb.on) { css(dotB, { display: "block", left: pb.x - 9, top: pb.y - 9, opacity: aB }); css(chipB, { display: "block", left: pb.x + 20, top: pb.y - 60, opacity: aB }); }
        if (pr.on) { css(dotR, { display: "block", left: pr.x - 8, top: pr.y - 8, opacity: aR }); css(chipR, { display: "block", left: pr.x - chipR.w - 20, top: pr.y - 26, opacity: aR }); }
        css(leg, { display: "block", right: 60, top: 1300, opacity: easeOut(seg(dt, q.legend, q.legend + 0.4)) });
        css(xnote, { display: "block", right: 60, top: 1450, opacity: easeOut(seg(dt, q.pole[0] - 0.4, q.pole[0])) });
        const pa = easeOut(seg(dt, q.pole[0] - 0.4, q.pole[0])), gy = G0 + drop * pp;
        [pc, sv].forEach(e => css(e, { display: "block", opacity: pa }));
        soil.setAttribute("y", gy); soil.setAttribute("height", BOT - gy + 10); soilLine.setAttribute("y1", gy); soilLine.setAttribute("y2", gy);
        person.setAttribute("transform", `translate(${X0 + 70},${gy})`);
        bracket.setAttribute("d", pp > 0.02 ? `M${POLE + 30},${G0} h16 V${gy} h-16` : "");
        css(tOld, { display: "block", left: X0 + 150, top: G0 - 50, opacity: pa });
        year.textContent = Y[Math.min(Y.length - 1, Math.floor(pp * (Y.length - 1) + 1e-6))]; css(year, { display: "block", left: X0 + 150, top: gy + 8, opacity: pa * (pp > 0.04 ? 1 : 0) });
        const ta = easeOut(seg(dt, q.tag, q.tag + 0.45));
        css(tag, { display: "block", left: POLE + 46, top: (G0 + gy) / 2 - 37, opacity: ta, transform: `scale(${(0.85 + 0.15 * ta + 0.07 * bump(seg(dt, q.tag, q.tag + 0.6))).toFixed(3)})` });
        css(pers, { display: "block", left: X0 + 4, top: gy - man - 46, opacity: pa * seg(dt, q.pole[0] + 0.6, q.pole[0] + 1.0) });
      }
      src.textContent = S.source + " · SRTM";
    } else if (key === "qanat") {
      const sw = easeInOut(seg(dt, q.swap[0], q.swap[1]));
      PHOTO.flow.show(1 - sw, seg(dt, 0, q.swap[1])); PHOTO.dry.show(sw, seg(dt, q.swap[0], S.length));
      const cur = sw < 0.5 ? PHOTO.flow : PHOTO.dry; photoLine.textContent = cur.P.what + "  ·  " + cur.P.credit.replace("Photo: ", ""); css(photoLine, { display: "block" });
      if (dt < q.turn) { words = [S.before, S.before_small, "qanat_before"]; smallAt = null; } else lt0 = dt - q.turn;
      low = true; src.textContent = S.source;
    } else if (key === "wells") {
      const v = keyed(CAM.wells, dt), T = TER.plain, ve = look(T, v), p = easeInOut(seg(dt, q.wipe[0], q.wipe[1]));
      T.mat.uniforms.uSink.value = 0; T.mat.uniforms.uDrape.value = 0; T.mat.uniforms.uWipe.value = p <= 0 ? 1.0001 : 1 - p;   // 1987 to the left of the line
      ren.domElement.style.display = "block"; ren.render(T.scene, cam);
      const lonW = F.stage.west + (1 - p) * (F.stage.east - F.stage.west), sw = screenOf(T, lonW, 30.95, ve, 0);
      css(cThen, { display: p < 0.97 && sw.x > cThen.w + 60 ? "block" : "none", left: clamp(sw.x - cThen.w - 30, 40, 1000 - cThen.w), top: 890 });
      css(cNow, { display: p > 0.02 && sw.x + 30 + cNow.w < 1040 ? "block" : (p >= 1 ? "block" : "none"), left: clamp(sw.x + 30, 40, 1040 - cNow.w), top: 960 });
      const pr = screenOf(T, F.places.rafsanjan[1], F.places.rafsanjan[0], ve, 0);
      if (pr.on) { css(dotR, { display: "block", left: pr.x - 8, top: pr.y - 8 }); css(chipR, { display: "block", left: pr.x - chipR.w - 20, top: pr.y - 26 }); }
      src.textContent = S.source + " · SRTM";
    } else if (key === "warm") {
      PHOTO.nuts.show(easeOut(seg(dt, 0, 0.5)), seg(dt, 0, S.length));
      [wc, cv, wFirst, wLast, wUnit].forEach(e => { e.style.display = "block"; });
      const d = easeInOut(seg(dt, q.draw[0], q.draw[1])), n = Math.max(2, Math.round(d * PTS.length)), s2 = SM.slice(0, Math.max(2, Math.round(d * SM.length)));
      thin.setAttribute("d", pathOf(PTS.slice(0, n))); bold.setAttribute("d", pathOf(s2));
      const e = s2[s2.length - 1]; tip.setAttribute("cx", e[0]); tip.setAttribute("cy", e[1]);
      m1.setAttribute("opacity", seg(dt, q.draw[0] + 0.6, q.draw[0] + 1.0)); m2.setAttribute("opacity", seg(dt, q.draw[1] - 0.3, q.draw[1]));
      const ga = easeOut(seg(dt, q.gap, q.gap + 0.45)); css(gapT, { display: "block", opacity: ga });
      photoLine.textContent = PHOTO.nuts.P.what + "  ·  " + PHOTO.nuts.P.credit.replace("Photo: ", ""); css(photoLine, { display: "block", top: 1446 });
      src.textContent = S.source;
    } else if (key === "city") {
      PHOTO.city.show(easeOut(seg(dt, 0, 0.5)), seg(dt, 0, S.length)); low = true;
      const c = easeOut(seg(dt, q.small[0] - 0.6, q.small[0] + 0.9)); css(ck, { display: "block" });
      open.setAttribute("x", (1100 - 1140 * c).toFixed(1)); open.setAttribute("width", (1140 * c + 20).toFixed(1));
      photoLine.textContent = PHOTO.city.P.what + "  ·  " + PHOTO.city.P.credit.replace("Photo: ", ""); css(photoLine, { display: "block" });
      src.textContent = S.source;
    }
    const Wd = setWords(words[0], words[1], words[2] + ":" + i, low);
    Wd.lines.forEach((ln, k) => { const p = i === 0 ? 1 : easeOut(seg(lt0, 0.08 * k, 0.30 + 0.08 * k)); css(ln, { opacity: (0.15 + 0.85 * p).toFixed(3), transform: `translateY(${(22 * (1 - p)).toFixed(1)}px)` }); });
    Wd.smalls.forEach((ln, k) => { const at = smallAt ? smallAt[Math.min(k, smallAt.length - 1)] : 0.3 + 0.12 * k, p = easeOut(seg(dt, at, at + 0.4));
      css(ln, { opacity: p.toFixed(3), transform: `translateY(${(14 * (1 - p)).toFixed(1)}px)` }); });
    smc.style.opacity = Wd.smalls.length && Math.max(...Wd.smalls.map(e => +e.style.opacity)) > 0 ? "1" : "0";
    return i;
  };
  window.renderAt(0);
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
