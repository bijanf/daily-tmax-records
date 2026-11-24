/* «ایران، سرزمینِ آفتاب و باد» in daylight 3D (energy_fa, version 3): version 2's audited timeline (words, numbers, clock and
   cues, all from /build/film.json, which src/energy3d.py copies from src/energy.py's film) drawn on real relief (GMT) with
   the satellite picture (EOX), the year's sun or wind draped on it, the summer flow as streamlines (ERA5-Land), the
   photographs moving with their depth, and the Alborz reel's paper cards. Every frame is a pure function of t. */
import * as THREE from "/vendor/three.module.min.js";
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const easeOut = p => 1 - Math.pow(1 - p, 3);
const easeInOut = p => p * p * (3 - 2 * p);
const lerp = (a, b, p) => a + (b - a) * p;
const fa = s => String(s).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function css(e, o) { for (const k in o) e.style[k] = typeof o[k] === "number" && k !== "zIndex" && k !== "opacity" ? o[k] + "px" : String(o[k]); return e; }
function marked(parent, s) {
  s.split(/(\{[^}]*\})/).forEach(part => { if (!part) return; if (part[0] === "{") el("span", "key", parent, part.slice(1, -1)); else parent.appendChild(document.createTextNode(part)); });
}
function decimals(parent, s) {                       // a decimal in the display face (Vazirmatn draws «٫» like «/»)
  s.split(/([۰-۹]+٫[۰-۹]+)/).forEach((part, k) => { if (!part) return; if (k % 2) el("span", "dec", parent, part); else parent.appendChild(document.createTextNode(part)); });
  return parent;
}
function keyed(keys, t) {                            // keyframes [t, ...values], eased between neighbours
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 0; i + 1 < keys.length; i++) { const a = keys[i], b = keys[i + 1];
    if (t <= b[0]) { const p = easeInOut(seg(t, a[0], b[0])); return a.slice(1).map((v, k) => lerp(v, b[k + 1], p)); } }
  return keys[keys.length - 1].slice(1);
}
const KM = 6371.0;

// the cameras: [t (s into the scene), lon, lat, distance km, azimuth from north towards the camera, elevation, VE, fov];
// the camera is moving from frame 0 of every scene. VE: the heights' exaggeration (stated in the first comment)
const CAM = {
  sun: [[0, 55.0, 31.6, 4300, 150, 56, 6, 38], [6, 55.4, 31.8, 3050, 130, 36, 6, 38], [14, 55.6, 31.9, 2800, 122, 32, 6, 38]],
  manjil: [[0, 49.42, 36.95, 70, 356, 26, 2.0, 44], [3.6, 49.42, 36.74, 46, 352, 17, 2.0, 46]],
  corridor: [[3.6, 60.6, 33.4, 1500, 168, 40, 6, 40], [8.4, 60.9, 32.6, 1100, 176, 30, 6, 40]],
  square: [[0, 54.8, 33.6, 3200, 175, 58, 4, 40], [2.4, 55.2, 34.0, 1950, 188, 46, 4, 40], [11, 55.3, 34.0, 1800, 194, 44, 4, 40]],
  sabalan: [[0, 47.80, 38.31, 58, 300, 24, 2.0, 44], [9.5, 47.78, 38.32, 42, 330, 18, 2.0, 44]],
};
const KEY_SCENES = ["sun", "heat", "wind", "square", "sabalan", "today"];

async function main() {
  const stage = document.getElementById("stage");
  const F = await (await fetch("/build/film.json")).json();
  const END = F.end, Q = F.cues, W = F.words;
  async function image(file) { const im = new Image(); im.src = "/build/" + file; await im.decode(); return im; }
  function texture(im) { const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; }
  const empty = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); empty.needsUpdate = true;

  // ── the 3D: one renderer, one mesh per terrain ──
  const ren = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  ren.setPixelRatio(1); ren.setSize(1080, 1920); ren.setClearColor(0x000000, 0); ren.outputColorSpace = THREE.LinearSRGBColorSpace;
  css(ren.domElement, { position: "absolute", left: 0, top: 0 }); stage.appendChild(ren.domElement);
  const cam = new THREE.PerspectiveCamera(38, 1080 / 1920, 0.1, 30000); cam.up.set(0, 0, 1);
  const TER = {};
  for (const [name, T] of Object.entries(F.terrains)) {
    const H = T.heights, [W0, S0, E0, N0] = T.box, LONC = (W0 + E0) / 2, LATC = (S0 + N0) / 2;
    const KX = 111.32 * Math.cos(LATC * Math.PI / 180), KY = 110.574;
    const xy = (lon, lat) => [(lon - LONC) * KX, (lat - LATC) * KY];
    const hts = new Float32Array(await (await fetch("/build/" + H.file)).arrayBuffer());
    const n = H.nx * H.ny, pos = new Float32Array(3 * n), uv = new Float32Array(2 * n), hh = new Float32Array(n);
    for (let j = 0; j < H.ny; j++) for (let i = 0; i < H.nx; i++) {
      const k = j * H.nx + i, lon = lerp(H.lon0, H.lon1, i / (H.nx - 1)), lat = lerp(H.lat0, H.lat1, j / (H.ny - 1)), [x, y] = xy(lon, lat);
      pos[3 * k] = x; pos[3 * k + 1] = y; hh[k] = hts[k] / 1000; uv[2 * k] = (lon - W0) / (E0 - W0); uv[2 * k + 1] = (N0 - lat) / (N0 - S0);
    }
    const idx = new Uint32Array(6 * (H.nx - 1) * (H.ny - 1)); let q = 0;
    for (let j = 0; j + 1 < H.ny; j++) for (let i = 0; i + 1 < H.nx; i++) { const a = j * H.nx + i, b = a + 1, c = a + H.nx, d = c + 1; idx[q++] = a; idx[q++] = c; idx[q++] = b; idx[q++] = b; idx[q++] = c; idx[q++] = d; }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3)); geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    geo.setAttribute("h", new THREE.BufferAttribute(hh, 1)); geo.setIndex(new THREE.BufferAttribute(idx, 1));
    const mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3,
      uniforms: { tGround: { value: texture(await image(T.ground.file)) }, tDrape: { value: empty }, uDrape: { value: 0 }, uVE: { value: 4 },
                  uFog: { value: new THREE.Color("#E3D7C2") }, uFogNear: { value: 900 }, uFogFar: { value: 4200 } },
      vertexShader: `in float h; out vec2 vUv; out float vDist; uniform float uVE;
        void main() { vUv = uv; vec3 p = position; p.z = h * uVE - (p.x * p.x + p.y * p.y) / (2.0 * ${KM.toFixed(1)});
          vec4 mv = modelViewMatrix * vec4(p, 1.0); vDist = -mv.z; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `precision highp float; uniform sampler2D tGround, tDrape; uniform float uDrape, uFogNear, uFogFar; uniform vec3 uFog;
        in vec2 vUv; in float vDist; out vec4 colour;
        void main() { vec3 c = texture(tGround, vUv).rgb; vec4 o = texture(tDrape, vUv); c = mix(c, o.rgb, o.a * uDrape);
          float f = smoothstep(uFogNear, uFogFar, vDist); colour = vec4(mix(c, uFog, 0.72 * f), 1.0); }` });
    const scene = new THREE.Scene(); scene.add(new THREE.Mesh(geo, mat));
    const heightAt = (lon, lat) => { const i = Math.round((lon - H.lon0) / (H.lon1 - H.lon0) * (H.nx - 1)), j = Math.round((lat - H.lat0) / (H.lat1 - H.lat0) * (H.ny - 1));
      return hts[clamp(j, 0, H.ny - 1) * H.nx + clamp(i, 0, H.nx - 1)] / 1000; };
    TER[name] = { mat, scene, xy, heightAt };
  }
  const DR = {}; for (const [k, d] of Object.entries(F.drapes)) DR[k] = texture(await image(d.file));

  // the squares of panels on the Iran terrain: grids that follow the ground; Iran's drawn as a field of panels
  const SQ = new THREE.Group(); TER.iran.scene.add(SQ);
  function squareMesh(at, km, colour, opacity) {
    const T = TER.iran, N = 24, g = new THREE.PlaneGeometry(1, 1, N, N), p = g.attributes.position;
    const half = km / 2, dlat = half / 110.574, dlon = half / (111.32 * Math.cos(at[0] * Math.PI / 180));
    for (let k = 0; k < p.count; k++) { const lon = at[1] + 2 * dlon * p.getX(k), lat = at[0] + 2 * dlat * p.getY(k), [x, y] = T.xy(lon, lat);
      p.setXYZ(k, x, y, T.heightAt(lon, lat)); }
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity, side: THREE.DoubleSide }));
    m.userData.raw = Float32Array.from(p.array); m.userData.at = at; m.userData.km = km; SQ.add(m); return m;
  }
  const sqI = squareMesh(F.squares.at.iran, F.squares.iran_km, "#ffffff", 1.0), sqM = squareMesh(F.squares.at.mideast, F.squares.me_km, "#F2B544", 0.42);
  { const cv = document.createElement("canvas"); cv.width = cv.height = 512; const g = cv.getContext("2d");
    g.fillStyle = "#1d2f4f"; g.fillRect(0, 0, 512, 512); g.strokeStyle = "rgba(190,210,235,.55)"; g.lineWidth = 2;
    for (let k = 0; k <= 512; k += 16) { g.beginPath(); g.moveTo(0, k); g.lineTo(512, k); g.stroke(); }
    for (let k = 0; k <= 512; k += 64) { g.beginPath(); g.moveTo(k, 0); g.lineTo(k, 512); g.stroke(); }
    g.strokeStyle = "#F2B544"; g.lineWidth = 10; g.strokeRect(5, 5, 502, 502);
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.NoColorSpace; sqI.material.map = tx; sqI.material.needsUpdate = true; }
  function placeSquares(ve, gi, gm) {                // each square grows from its centre (gi, gm: 0 .. 1)
    [[sqI, gi], [sqM, gm]].forEach(([m, g]) => { m.visible = g > 0.001; if (!m.visible) return;
      const p = m.geometry.attributes.position, r = m.userData.raw, [cx, cy] = TER.iran.xy(m.userData.at[1], m.userData.at[0]);
      for (let k = 0; k < p.count; k++) { const x = cx + (r[3 * k] - cx) * g, y = cy + (r[3 * k + 1] - cy) * g;
        p.array[3 * k] = x; p.array[3 * k + 1] = y; p.array[3 * k + 2] = r[3 * k + 2] * ve - (x * x + y * y) / (2 * KM) + 0.4 * ve; }
      p.needsUpdate = true; m.geometry.computeBoundingSphere(); });
  }

  // the summer flow (ERA5-Land, June-September 1991-2020): particles along the traced lines, a pure function of t
  const ST = F.stream, sbuf = new Float32Array(await (await fetch("/build/" + ST.file)).arrayBuffer());
  const LINES = []; { let o = 0; for (const c of ST.counts) { LINES.push([o, c]); o += c; } }
  const HEADS = 2, TAIL = 26, NP = LINES.length * HEADS * TAIL;
  const pp = new Float32Array(3 * NP), pa = new Float32Array(NP), psz = new Float32Array(NP);
  const pgeo = new THREE.BufferGeometry();
  pgeo.setAttribute("position", new THREE.BufferAttribute(pp, 3)); pgeo.setAttribute("a", new THREE.BufferAttribute(pa, 1)); pgeo.setAttribute("sz", new THREE.BufferAttribute(psz, 1));
  const pmat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthTest: true, depthWrite: false, premultipliedAlpha: true,
    vertexShader: `in float a; in float sz; out float vA; void main() { vA = a; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = sz; }`,
    fragmentShader: `precision highp float; in float vA; out vec4 colour; void main() { vec2 q = gl_PointCoord - 0.5; float r = length(q); if (r > 0.5) discard;
      float e = smoothstep(0.5, 0.15, r); colour = vec4(vec3(1.0, 1.0, 0.98) * e * vA, e * vA); }` });
  const pts = new THREE.Points(pgeo, pmat); pts.frustumCulled = false; TER.iran.scene.add(pts);
  let SXYZ = null, SVE = -1;
  function streamAt(t, ve, on, fade) {
    pts.visible = on; if (!on) return;
    if (SVE !== ve) { SVE = ve; const T = TER.iran; SXYZ = new Float32Array(sbuf.length / 2 * 3);
      for (let k = 0; k < sbuf.length / 2; k++) { const lon = sbuf[2 * k], lat = sbuf[2 * k + 1], [x, y] = T.xy(lon, lat);
        SXYZ[3 * k] = x; SXYZ[3 * k + 1] = y; SXYZ[3 * k + 2] = T.heightAt(lon, lat) * ve + 1.2 + 0.25 * ve - (x * x + y * y) / (2 * KM); } }
    const RATE = 13; let q = 0;
    LINES.forEach(([o, n], li) => { for (let h = 0; h < HEADS; h++) {
      const ph = ((li * 0.618034 + h / HEADS) % 1) * n, head = (ph + t * RATE) % n;
      for (let k = 0; k < TAIL; k++) {
        const f = head - 0.28 * k, i0 = Math.max(0, Math.floor(f)), i1 = Math.min(n - 1, i0 + 1), w = clamp(f - i0), A = 3 * (o + i0), B = 3 * (o + i1);
        pp[3 * q] = lerp(SXYZ[A], SXYZ[B], w); pp[3 * q + 1] = lerp(SXYZ[A + 1], SXYZ[B + 1], w); pp[3 * q + 2] = lerp(SXYZ[A + 2], SXYZ[B + 2], w);
        pa[q] = (f < 0 ? 0 : (1 - k / TAIL) ** 1.3) * 0.9 * clamp(Math.min(1, head / 6, (n - head) / 6)) * fade; psz[q] = k === 0 ? 6.5 : 4.6 - 2.6 * k / TAIL; q++;
      } } });
    pgeo.attributes.position.needsUpdate = true; pgeo.attributes.a.needsUpdate = true; pgeo.attributes.sz.needsUpdate = true;
  }
  function look(T, v, ve) {                          // place the camera; return nothing
    const [lon, lat, d, az, elv, , fov] = v, [x, y] = T.xy(lon, lat), A = az * Math.PI / 180, E = elv * Math.PI / 180, gz = T.heightAt(lon, lat) * ve;
    cam.fov = fov; cam.updateProjectionMatrix();
    cam.position.set(x + d * Math.sin(A) * Math.cos(E), y + d * Math.cos(A) * Math.cos(E), gz + d * Math.sin(E)); cam.lookAt(x, y, gz);
    T.mat.uniforms.uVE.value = ve; T.mat.uniforms.uFogNear.value = 0.9 * d; T.mat.uniforms.uFogFar.value = 3.0 * d;
  }
  function screenOf(T, lon, lat, ve) {
    const [x, y] = T.xy(lon, lat), v = new THREE.Vector3(x, y, T.heightAt(lon, lat) * ve - (x * x + y * y) / (2 * KM)).project(cam);
    return { x: (v.x + 1) / 2 * 1080, y: (1 - v.y) / 2 * 1920, on: v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 };
  }
  function draw3d(ter, drape, view, opts = {}) {
    const T = TER[ter], ve = view[5];                // view: lon, lat, distance, azimuth, elevation, VE, fov
    look(T, view, ve);
    T.mat.uniforms.tDrape.value = drape ? DR[drape] : empty; T.mat.uniforms.uDrape.value = drape ? (opts.drapeA ?? 1) : 0;
    SQ.visible = ter === "iran" && !!opts.squares; if (SQ.visible) placeSquares(ve, opts.squares[0], opts.squares[1]);
    streamAt(opts.t || 0, ve, ter === "iran" && !!opts.stream, opts.streamFade ?? 1);
    ren.domElement.style.display = "block"; ren.render(T.scene, cam);
    return { T, ve };
  }

  // ── the photographs: each moves with its depth (its own small WebGL canvas) ──
  const DEPTH_FS = `precision highp float; uniform sampler2D tImg, tDepth; uniform vec2 uShift; uniform float uZoom; out vec4 colour;
    void main() { vec2 uv = vec2(gl_FragCoord.x / 1080.0, 1.0 - gl_FragCoord.y / 1920.0), c = vec2(0.5, 0.44); vec2 p = (uv - c) / uZoom + c;
      float d = texture(tDepth, p).r; vec2 q = p + uShift * (d - 0.45); d = texture(tDepth, q).r; q = p + uShift * (d - 0.45);
      colour = vec4(texture(tImg, clamp(q, 0.002, 0.998)).rgb, 1.0); }`;
  const PHOTO = {};
  for (const key of ["lut", "mills", "manjil"]) {
    const P = F.photos[key], im = await image(P.file), dp = await image(P.file.replace("photo_", "depth_").replace(".jpg", ".png"));
    const r = new THREE.WebGLRenderer({ antialias: false, alpha: false, preserveDrawingBuffer: true }); r.setPixelRatio(1); r.setSize(1080, 1920);
    r.outputColorSpace = THREE.LinearSRGBColorSpace;
    const tx = t => { const x = new THREE.Texture(t); x.flipY = false; x.colorSpace = THREE.NoColorSpace; x.generateMipmaps = false; x.minFilter = x.magFilter = THREE.LinearFilter; x.needsUpdate = true; return x; };
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, fragmentShader: DEPTH_FS, vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }",
      uniforms: { tImg: { value: tx(im) }, tDepth: { value: tx(dp) }, uShift: { value: new THREE.Vector2() }, uZoom: { value: 1 } } });
    const sc = new THREE.Scene(); sc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m));
    css(r.domElement, { position: "absolute", left: 0, top: 0, display: "none" }); stage.appendChild(r.domElement);
    PHOTO[key] = { P, canvas: r.domElement, show(alpha, u) { r.domElement.style.display = alpha > 0 ? "block" : "none"; r.domElement.style.opacity = clamp(alpha).toFixed(3);
      if (alpha > 0) { m.uniforms.uZoom.value = lerp(P.zoom[0], P.zoom[1], clamp(u)) + 0.035; m.uniforms.uShift.value.set(0.03 * (2 * u - 1), -0.01 * (2 * u - 1)); r.render(sc, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); } } };
  }
  const photoLine = el("div", "photoline", stage, "");

  // ── the paper: progress, tag, headline card, small-line card, sources, pins, the scene's panels ──
  const prog = el("div", null, stage); prog.id = "progress"; const segs = KEY_SCENES.map(() => el("i", null, el("div", "seg", prog)));
  el("div", "tagbar", stage, "انرژیِ ایران");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "smallcard", stage), sc = el("div", "sc", smc);
  const src = el("div", "sources", stage, "");
  const PINS = { manjil: "منجیل", khaf: "خواف", zabol: "زابل", tehran: "تهران", meshkinshahr: "مشکین‌شهر", sabalan: "قله‌ی سبلان" };
  const pins = {}; for (const k in PINS) pins[k] = { chip: el("div", "pin", stage, PINS[k]), dot: css(el("div", "abs", stage), { width: 16, height: 16, borderRadius: "50%", background: "#2E2118", boxShadow: "0 0 0 3px #FBF7F0", zIndex: 3 }) };
  const sqLab = { iran: el("div", "pin gold", stage, W.square.iran), me: el("div", "pin", stage, W.square.mideast) };
  const note = el("div", "note", stage, W.square.note);
  // the sun's legend: the drape's own colours and range (kWh/m2 a year)
  const leg = el("div", "legend3d", stage); el("div", "t", leg, W.sun.legend);
  const lbar = css(el("div", "abs", leg), { position: "relative", height: "16px", width: "420px", borderRadius: "8px", margin: "8px 0 4px",
    background: `linear-gradient(90deg, ${F.ramps.gold.map(([p, c]) => `rgb(${c.join(",")}) ${100 * p}%`).join(", ")})` });
  const lt = el("div", "ticks", leg); [[1700, "۱٬۷۰۰"], [2000, "۲٬۰۰۰"], [2300, "۲٬۳۰۰"]].forEach(([v, s]) => { const e = el("span", null, lt, s); e.v = v; });
  // the bars of the heat scene on paper: a year's yield of 1 kW of panels
  const PV = F.pv, sites = PV.sites.slice().sort((a, b) => PV.values[b] - PV.values[a]);
  const panel = el("div", "cardbox", stage), BX1 = 760, MAXW = 470, VMAX = 1800, Y0 = 1000, DY = 76, BHt = 50;
  const bars = {}, bnames = {}, bvals = {};
  sites.forEach((k, i) => { bars[k] = css(el("div", "abs", stage), { top: Y0 + i * DY, height: BHt, borderRadius: "10px", zIndex: 3,
      background: (k === "kerman" || k === "zahedan") ? "#C98A12" : k === "riyadh" ? "#5f86ad" : "#A3968A" });
    bnames[k] = el("div", "bname", stage, W.heat.names[k]); bvals[k] = el("div", "bval", stage, fa(PV.values[k])); });
  const eq = css(el("div", "abs", stage), { width: 0, borderLeft: "4px dashed #A03129", zIndex: 4 });
  const unitH = el("div", "bunit", stage, W.heat.unit);

  await document.fonts.ready;
  [...lt.children].forEach(e => css(e, { left: 420 * (e.v - 1700) / 600 - e.offsetWidth / 2 }));

  function setWords(title, small, k, ask, low) {      // the headline card and the small lines, as the scene's clock says
    if (hc.dataset.k !== k) { hc.dataset.k = k; hc.innerHTML = ""; title.split(" // ").forEach(s => marked(el("span", "line", hc), s));
      sc.innerHTML = ""; (small ? small.split(" // ") : []).forEach((s, i, all) => decimals(el("span", "s" + (ask && i === all.length - 1 ? " ask" : ""), sc), s));
      const ss = [...sc.children]; let fs = 40; ss.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (fs > 28 && Math.max(0, ...ss.map(e => e.scrollWidth)) > 768) { fs -= 1; ss.forEach(e => { e.style.fontSize = fs + "px"; e.style.lineHeight = Math.round(fs * 1.45) + "px"; }); }
      const ls = [...hc.children]; let hf = 62; ls.forEach(e => { e.style.fontSize = ""; e.style.lineHeight = ""; });
      while (hf > 44 && Math.max(...ls.map(e => e.scrollWidth)) > 768) { hf -= 1; ls.forEach(e => { e.style.fontSize = hf + "px"; e.style.lineHeight = Math.round(hf * 1.39) + "px"; }); } }
    css(head, { top: low ? 900 : 256 });
    css(smc, { top: (low ? 900 : 256) + hc.offsetHeight + 16, display: small ? "flex" : "none" });
    return { lines: [...hc.children], smalls: [...sc.children] };
  }
  function pin(k, T, ve, a) {
    const P = pins[k], pl = F.places[k];
    if (!(a > 0)) { P.chip.style.display = P.dot.style.display = "none"; return null; }
    const s = screenOf(T, pl[1], pl[0], ve), vis = s.on && s.y > head.offsetTop + head.offsetHeight + smc.offsetHeight + 40 && s.y < 1460;
    css(P.dot, { left: s.x - 8, top: s.y - 8, display: vis ? "block" : "none", opacity: a }); css(P.chip, { left: s.x + 12, top: s.y - 52, display: vis ? "block" : "none", opacity: a });
    return s;
  }
  const hideAll = () => { Object.values(pins).forEach(P => { P.chip.style.display = P.dot.style.display = "none"; });
    [sqLab.iran, sqLab.me, note, leg, panel, eq, unitH, photoLine, ...Object.values(bars), ...Object.values(bnames), ...Object.values(bvals)].forEach(e => { e.style.display = "none"; });
    Object.values(PHOTO).forEach(P => P.show(0, 0)); ren.domElement.style.display = "none"; };

  window.renderAt = function (t) {
    t = clamp(t, 0, END - 1e-6);
    let i = 0; while (i + 1 < F.scenes.length && t >= F.scenes[i + 1].start) i += 1;
    const S = F.scenes[i], dt = t - S.start, key = S.key, q = Q[key];
    hideAll();
    segs.forEach((e, k) => { e.style.width = k < i ? "100%" : k === i ? (100 * clamp(dt / S.length)).toFixed(1) + "%" : "0"; });
    let words = [S.title, S.small, key], low = false, smallAt = S.small_at, srcText = W.sources[key] || "";
    if (key === "sun") {
      const v = keyed(CAM.sun, dt), r = draw3d("iran", "sun", v, { drapeA: 0.6 + 0.4 * easeOut(seg(dt, q.glow[0], q.glow[1])) });
      css(leg, { display: "block", right: 96, top: 1300, opacity: easeOut(seg(dt, q.legend, q.legend + 0.4)) });
    } else if (key === "heat") {
      const P = PHOTO.lut; P.show(easeOut(seg(dt, 0, 0.5)), seg(dt, 0, S.length));
      css(panel, { display: "block", left: 60, width: 960, top: Y0 - 40, height: 5 * DY + 110 });
      sites.forEach((k, j) => { const p = easeOut(seg(dt, q.bars[0] + 0.18 * j, q.bars[1] + 0.18 * j)), w = MAXW * PV.values[k] / VMAX * p;
        css(bars[k], { display: "block", left: BX1 - w, width: w });
        css(bnames[k], { display: "block", left: BX1 + 24, top: Y0 + j * DY + 2, opacity: easeOut(seg(dt, q.bars[0] + 0.18 * j, q.bars[0] + 0.18 * j + 0.4)) });
        css(bvals[k], { display: "block", left: BX1 - w - bvals[k].offsetWidth - 12, top: Y0 + j * DY + 2, opacity: p > 0.3 ? p : 0 }); });
      const e = easeOut(seg(dt, q.ratio, q.ratio + 0.5)), iR = sites.indexOf("riyadh"), iK = sites.indexOf("kerman"), xr = BX1 - MAXW * PV.values.riyadh / VMAX;
      css(eq, { display: e > 0 ? "block" : "none", left: xr - 2, top: Y0 + iR * DY - 6, height: (iK - iR) * DY * e + BHt + 12 });
      css(unitH, { display: "block", right: 96, top: Y0 + 5 * DY + 18, opacity: easeOut(seg(dt, q.bars[1], q.bars[1] + 0.5)) });
      photoLine.textContent = P.P.what + "  ·  " + P.P.credit.replace("Photo: ", ""); css(photoLine, { display: "block" });
    } else if (key === "wind") {
      const turn = q.turn;
      if (dt < turn) {                                  // the gap flight, then the summer flow down the corridor
        words = [S.before, S.before_small, "wind_before"]; smallAt = null;
        if (dt < q.manjil[1]) {
          const v = keyed(CAM.manjil, dt), r = draw3d("manjil", "manjil", v);
          pin("manjil", r.T, r.ve, easeOut(seg(dt, q.chips[0], q.chips[0] + 0.4)));
          srcText = "Global Wind Atlas 4 (DTU, World Bank) · EOX Sentinel-2 · GMT relief";
        } else {
          const v = keyed(CAM.corridor, dt), r = draw3d("iran", "wind", v, { stream: true, t: dt, streamFade: easeOut(seg(dt, q.manjil[1], q.manjil[1] + 0.8)) });
          pin("khaf", r.T, r.ve, easeOut(seg(dt, q.chips[1], q.chips[1] + 0.4))); pin("zabol", r.T, r.ve, easeOut(seg(dt, q.chips[2], q.chips[2] + 0.4)));
          srcText = W.sources.wind + " · EOX · GMT";
        }
        const sw = easeInOut(seg(dt, q.swap[0], q.swap[1])); if (sw > 0) PHOTO.mills.show(sw, 0);
      } else {
        PHOTO.mills.show(1, seg(dt, q.swap[0], S.length)); low = true;
        photoLine.textContent = PHOTO.mills.P.what + "  ·  " + PHOTO.mills.P.credit.replace("Photo: ", ""); css(photoLine, { display: "block" });
        srcText = "Mohamadi 2021 (Heliyon)";
      }
    } else if (key === "square") {
      const v = keyed(CAM.square, dt), gi = easeOut(seg(dt, q.iran[0], q.iran[1])), gm = easeOut(seg(dt, q.mideast[0], q.mideast[1]));
      const r = draw3d("iran", null, v, { squares: [gi, gm] });
      pin("tehran", r.T, r.ve, 1);
      const si = screenOf(r.T, F.squares.at.iran[1], F.squares.at.iran[0] - 0.5, r.ve), sm = screenOf(r.T, F.squares.at.mideast[1], F.squares.at.mideast[0] - 0.75, r.ve);
      css(sqLab.iran, { display: gi > 0.05 ? "block" : "none", left: si.x - sqLab.iran.offsetWidth / 2, top: si.y + 8, opacity: gi });
      css(sqLab.me, { display: gm > 0.05 ? "block" : "none", left: clamp(sm.x - sqLab.me.offsetWidth / 2, 40, 1040 - sqLab.me.offsetWidth), top: sm.y + 8, opacity: gm });
      css(note, { display: gm > 0.05 ? "block" : "none", right: 96, top: 1440, opacity: gm });
    } else if (key === "sabalan") {
      const v = keyed(CAM.sabalan, dt), r = draw3d("sabalan", null, v);
      pin("sabalan", r.T, r.ve, easeOut(seg(dt, 0.8, 1.2))); pin("meshkinshahr", r.T, r.ve, easeOut(seg(dt, 1.3, 1.7)));
      srcText = W.sources.sabalan + " · EOX Sentinel-2 · GMT relief";
    } else if (key === "today") {
      PHOTO.manjil.show(easeOut(seg(dt, 0, 0.5)), seg(dt, 0, S.length)); low = true;
      photoLine.textContent = PHOTO.manjil.P.what + "  ·  " + PHOTO.manjil.P.credit.replace("Photo: ", ""); css(photoLine, { display: "block" });
    }
    const Wd = setWords(words[0], words[1], words[2] + ":" + i, key === "today", low);
    src.textContent = srcText;
    // the headline arrives line by line (the first scene stands from frame 0); the small lines at their own moments
    const lt0 = key === "wind" && dt >= q.turn ? dt - q.turn : dt;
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
