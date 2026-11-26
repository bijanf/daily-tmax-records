/* «آبِ رودهای ایران کجا می‌رود؟» (rivers_fa): the Persian paper over Blender's frames. For now the look stills only:
   window.renderStill(theme, colours) draws the title, the six destinations and the sources over the frame set by
   window.setFrame. No numbers on these stills. */
function el(tag, cls, parent, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function marked(parent, s) { s.split(/(\{[^}]*\})/).forEach(p => { if (!p) return; if (p[0] === "{") el("span", "key", parent, p.slice(1, -1)); else parent.appendChild(document.createTextNode(p)); }); }
const SVGNS = "http://www.w3.org/2000/svg";
function svg(tag, attrs, parent) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }

const NAMES = { gulf: "خلیج فارس و دریای عمان", caspian: "دریای خزر", urmia: "دریاچهٔ ارومیه",
  central: "کویرهای فلات مرکزی", east: "هامون‌های مرزِ شرق", karakum: "قره‌قوم (ترکمنستان)" };
const ORDER = ["gulf", "central", "caspian", "east", "urmia", "karakum"];

async function main() {
  const stage = document.getElementById("stage"), bg = document.getElementById("bg"), bgp = document.getElementById("bgprev");
  const prog = el("div", null, stage); prog.id = "progress"; const segs = [0, 1, 2, 3, 4].map(() => el("i", null, el("div", "seg", prog)));
  el("div", "tagbar", stage, "ایران");
  const head = el("div", "head", stage), hc = el("div", "hc", head);
  ["آبِ رودهای ایران", "به کجا {می‌رود}؟"].forEach(x => marked(el("span", "line", hc), x));
  const sub = el("div", "sub", stage); el("div", "sc", sub, "زمین، به رنگِ جایی که آبش به آن می‌رسد");
  const leg = el("div", "legend", stage);
  const grid = el("div", "grid", leg);
  const sw = {};
  ORDER.forEach(k => { const it = el("div", "it", grid); sw[k] = el("span", "sw", it); el("span", null, it, NAMES[k]); });
  const wall = el("div", "wall", leg);
  const icon = svg("svg", { width: 70, height: 40, viewBox: "0 0 70 40" }, wall);
  svg("path", { d: "M4 36 L22 30 L40 33 L66 26 L66 8 L40 14 L22 6 L4 14 Z", fill: "#1F5A8C", opacity: 0.9 }, icon);
  const wl = el("span", null, wall, "ارتفاعِ دیواره‌ها: آبِ رود");
  const src = el("div", "sources", stage, "HydroSHEDS (WWF) · SRTM15+ · Sentinel-2 cloudless (EOX) · Natural Earth");
  await document.fonts.ready;

  window.setFrame = async function (srcUrl) {
    if (bg.dataset.src !== srcUrl) { bg.src = srcUrl; bg.dataset.src = srcUrl; await bg.decode(); }
  };
  window.renderStill = function (theme, colours, wallColour) {
    document.documentElement.className = theme === "dark" ? "dark" : "";
    segs.forEach((e, k) => { e.style.width = k === 0 ? "62%" : "0"; });
    ORDER.forEach(k => { sw[k].style.background = colours[k]; });
    icon.querySelector("path").setAttribute("fill", wallColour);
    const top = 262 + hc.offsetHeight + 18;
    sub.style.top = top + "px";
    // no text may run out of its card: every line's box (its text's own extent) inside the card's padding box
    const inside = (e, card, pad) => { const r = document.createRange(); r.selectNodeContents(e); const a = r.getBoundingClientRect(), b = card.getBoundingClientRect();
      return a.left >= b.left + pad - 1 && a.right <= b.right - pad + 1; };
    const bad = [...leg.querySelectorAll(".it, .wall")].filter(e => !inside(e, leg, 20)).length
      + [...hc.querySelectorAll(".line")].filter(e => !inside(e, hc, 20)).length;
    return bad;
  };
  window.READY = true;
}
main().catch(e => { window.FAILED = String(e && e.stack || e); });
