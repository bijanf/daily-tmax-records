/* «ایران، سرزمینِ آفتاب و باد» in daylight 3D (energy_fa, version 3): real relief (GMT) with the satellite picture (EOX)
   and the year's sun or wind draped on it, the Alborz reel's paper cards. Everything comes from /build/film.json
   (src/energy3d.py, which carries version 2's asserted words and numbers). Design stills: renderAt(0, {still: name}). */
import * as THREE from "/vendor/three.module.min.js";
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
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
const KM = 6371.0;

// the stills: terrain, drape, view [lon, lat, distance km, azimuth from north towards the camera, elevation, VE, fov],
// the scene whose words are shown, the places pinned
const STILLS = {
  sun:     { ter: "iran", drape: "sun", view: [55.4, 31.8, 3000, 128, 34, 6, 38], words: "sun", pins: [] },
  wind:    { ter: "iran", drape: "wind", view: [56.6, 32.6, 3000, 145, 34, 6, 40], words: "wind_before", pins: ["manjil", "khaf", "zabol"] },
  manjil:  { ter: "manjil", drape: "manjil", view: [49.42, 36.72, 62, 352, 20, 2.0, 42], words: "wind_before", pins: ["manjil"] },
  square:  { ter: "iran", drape: null, view: [55.2, 34.0, 1900, 188, 46, 4, 40], words: "square", pins: ["tehran"], square: true },
  sabalan: { ter: "sabalan", drape: null, view: [47.76, 38.33, 44, 318, 19, 2.0, 44], words: "sabalan", pins: ["meshkinshahr", "sabalan"] },
};

async function main() {
  const stage = document.getElementById("stage");
  const F = await (await fetch("/build/film.json")).json();
  async function image(file) { const im = new Image(); im.src = "/build/" + file; await im.decode(); return im; }
  function texture(im) { const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; }
  const empty = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); empty.needsUpdate = true;

  const ren = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  ren.setPixelRatio(1); ren.setSize(1080, 1920); ren.setClearColor(0x000000, 0); ren.outputColorSpace = THREE.LinearSRGBColorSpace;
  css(ren.domElement, { position: "absolute", left: 0, top: 0 }); stage.appendChild(ren.domElement);
  const cam = new THREE.PerspectiveCamera(36, 1080 / 1920, 0.1, 30000); cam.up.set(0, 0, 1);

  // ── one mesh per terrain, in km about its own centre; the satellite picture and a drape in one shader ──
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
    const mesh = new THREE.Mesh(geo, mat), scene = new THREE.Scene(); scene.add(mesh);
    const heightAt = (lon, lat) => { const i = Math.round((lon - H.lon0) / (H.lon1 - H.lon0) * (H.nx - 1)), j = Math.round((lat - H.lat0) / (H.lat1 - H.lat0) * (H.ny - 1));
      return hts[clamp(j, 0, H.ny - 1) * H.nx + clamp(i, 0, H.nx - 1)] / 1000; };
    TER[name] = { mat, scene, xy, heightAt };
  }
  const DR = {}; for (const [k, d] of Object.entries(F.drapes)) DR[k] = texture(await image(d.file));

  // the squares of panels: a grid that follows the ground, a little above it, on the Iran terrain
  const SQ = new THREE.Group(); TER.iran.scene.add(SQ);
  function squareMesh(at, km, colour, opacity) {
    const T = TER.iran, N = 24, g = new THREE.PlaneGeometry(1, 1, N, N), p = g.attributes.position;
    const half = km / 2, dlat = half / 110.574, dlon = half / (111.32 * Math.cos(at[0] * Math.PI / 180));
    for (let k = 0; k < p.count; k++) {
      const lon = at[1] + 2 * dlon * p.getX(k), lat = at[0] + 2 * dlat * p.getY(k), [x, y] = T.xy(lon, lat);
      p.setXYZ(k, x, y, 0); p.setZ(k, 0);
      p.array[3 * k + 2] = T.heightAt(lon, lat);                // raw height (km); VE applied below
    }
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity, depthTest: true, side: THREE.DoubleSide }));
    m.userData.raw = Float32Array.from(p.array); SQ.add(m); return m;
  }
  const sqI = squareMesh(F.squares.at.iran, F.squares.iran_km, "#ffffff", 1.0), sqM = squareMesh(F.squares.at.mideast, F.squares.me_km, "#F2B544", 0.40);
  { const cv = document.createElement("canvas"); cv.width = cv.height = 512; const g = cv.getContext("2d");
    g.fillStyle = "#1d2f4f"; g.fillRect(0, 0, 512, 512); g.strokeStyle = "rgba(190,210,235,.55)"; g.lineWidth = 2;
    for (let k = 0; k <= 512; k += 16) { g.beginPath(); g.moveTo(0, k); g.lineTo(512, k); g.stroke(); }
    for (let k = 0; k <= 512; k += 64) { g.beginPath(); g.moveTo(k, 0); g.lineTo(k, 512); g.stroke(); }
    g.strokeStyle = "#F2B544"; g.lineWidth = 10; g.strokeRect(5, 5, 502, 502);
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.NoColorSpace; sqI.material.map = tx; sqI.material.needsUpdate = true; }
  function placeSquares(ve) { [sqI, sqM].forEach(m => { const p = m.geometry.attributes.position, r = m.userData.raw;
    for (let k = 0; k < p.count; k++) { const x = r[3 * k], y = r[3 * k + 1]; p.array[3 * k + 2] = r[3 * k + 2] * ve - (x * x + y * y) / (2 * KM) + 0.4 * ve; }
    p.needsUpdate = true; }); }

  // ── the words: the progress, the tag, the headline card, the small lines on paper ──
  const prog = el("div", null, stage); prog.id = "progress"; for (let k = 0; k < 6; k++) el("i", null, el("div", "seg", prog));
  el("div", "tagbar", stage, "انرژیِ ایران");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  const smc = el("div", "smallcard", stage), sc = el("div", "sc", smc);
  const pins = {}; for (const k of ["manjil", "khaf", "zabol", "tehran", "meshkinshahr", "sabalan"]) pins[k] = { chip: el("div", "pin", stage, ""), dot: css(el("div", "abs", stage), { width: 16, height: 16, borderRadius: "50%", background: "#2E2118", boxShadow: "0 0 0 3px #FBF7F0", zIndex: 3 }) };
  const PIN = { manjil: "منجیل", khaf: "خواف", zabol: "زابل", tehran: "تهران", meshkinshahr: "مشکین‌شهر", sabalan: "قله‌ی سبلان" };
  const src = el("div", "sources", stage, "");

  await document.fonts.ready;
  window.renderAt = function (t, opts = {}) {
    const S = STILLS[opts.still || "sun"], T = TER[S.ter], [lon, lat, d, az, elv, ve, fov] = S.view;
    const [x, y] = T.xy(lon, lat), A = az * Math.PI / 180, E = elv * Math.PI / 180;
    cam.fov = fov; cam.updateProjectionMatrix();
    cam.position.set(x + d * Math.sin(A) * Math.cos(E), y + d * Math.cos(A) * Math.cos(E), T.heightAt(lon, lat) * ve + d * Math.sin(E)); cam.lookAt(x, y, T.heightAt(lon, lat) * ve);
    T.mat.uniforms.uVE.value = ve; T.mat.uniforms.uFogNear.value = 0.9 * d; T.mat.uniforms.uFogFar.value = 3.0 * d;
    T.mat.uniforms.tDrape.value = S.drape ? DR[S.drape] : empty; T.mat.uniforms.uDrape.value = S.drape ? 1 : 0;
    SQ.visible = !!S.square; if (S.square) placeSquares(ve);
    ren.render(T.scene, cam);
    // the words of the scene (version 2's, asserted there)
    const W = F.words, pair = S.words === "wind_before" ? W.wind_before : W.scenes[S.words];
    hc.innerHTML = ""; pair[0].split(" // ").forEach(s => marked(el("span", "line", hc), s));
    sc.innerHTML = ""; const ss = (pair[1] ? pair[1].split(" // ") : []).map(s => decimals(el("span", "s", sc), s));
    let fs = 40; while (fs > 28 && Math.max(0, ...ss.map(e => e.scrollWidth)) > 768) { fs -= 1; ss.forEach(e => { e.style.fontSize = fs + "px"; e.style.lineHeight = Math.round(fs * 1.45) + "px"; }); }
    css(smc, { top: 256 + hc.offsetHeight + 18, display: pair[1] ? "flex" : "none" });
    const s0 = S.words === "wind_before" ? W.sources.wind : W.sources[S.words];
    src.textContent = s0 + (s0.includes("EOX") ? "" : " · EOX Sentinel-2") + " · GMT relief";
    for (const [k, P] of Object.entries(pins)) {
      const on = S.pins.includes(k);
      if (!on) { P.chip.style.display = P.dot.style.display = "none"; continue; }
      const pl = F.places[k], gz = T.heightAt(pl[1], pl[0]) * ve, [px, py] = T.xy(pl[1], pl[0]);
      const v = new THREE.Vector3(px, py, gz - (px * px + py * py) / (2 * KM)).project(cam), sx = (v.x + 1) / 2 * 1080, sy = (1 - v.y) / 2 * 1920;
      P.chip.textContent = PIN[k];
      css(P.dot, { left: sx - 8, top: sy - 8, display: "block" }); css(P.chip, { left: sx + 12, top: sy - 52, display: "block" });
    }
    document.querySelectorAll("#progress .seg i").forEach((e, k) => { e.style.width = k < 1 ? "100%" : "0"; });
    return 0;
  };
  window.renderAt(0);
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
