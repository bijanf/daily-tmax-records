"""THE SWEEP of the Arctic paper film (arctic_fa): the page is stepped every 0.25 s in headless Chromium (rest frames
alone do not show what slides through a transition) and two things are asserted:

    1. every visible piece of text is inside the safe area: x 96-984 above y 1000, x 96-924 below it (Instagram's own
       buttons stand right of that), and nothing below y 1540 (Instagram's caption);
    2. no two pieces of text lie on each other (the parts of one block, such as a card or one headline, apart).

A text box is measured by its own box (every word of this film stands on a plate, a chip or a card). Run it after
every change of words, clock or layout, before rendering:

    python -I src/onebit_arctic_sweep.py          # exit code 1 if anything is found
    python -I src/onebit_arctic_sweep.py 0.1      # a finer step (transitions shorter than 0.25 s)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit_arctic as film  # noqa: E402  (mounts the page, the build and the data folders)
from playwright.sync_api import sync_playwright  # noqa: E402

base = film.base
STEP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25        # seconds between the frames looked at
JS = """(t) => { window.renderAt(t); const out = [];
 const sel = '.head .line, .plate, .chip, .card, .page, .sources, #tag';
 document.querySelectorAll(sel).forEach(e => { let o = 1, v = true;
   for (let n = e; n && n.id !== 'stage'; n = n.parentElement) { const cs = getComputedStyle(n); o *= parseFloat(cs.opacity); if (cs.visibility === 'hidden' || cs.display === 'none') v = false; }
   if (!v || o < 0.5) return; const r = e.getBoundingClientRect();
   if (r.width < 1) return;
   const group = e.closest('.head') ? 'head' + [...document.querySelectorAll('.head')].indexOf(e.closest('.head')) : '';
   out.push([String(e.className || e.id), e.textContent.trim().slice(0, 30), Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom), +o.toFixed(2), parseFloat(getComputedStyle(e).fontSize), group]); });
 return out; }"""
end = json.loads((film.BUILD / "film.json").read_text(encoding="utf-8"))["end"]
srv = base.serve(); port = srv.server_address[1]
with sync_playwright() as pw:
    browser, page = base.open_page(pw, port, "a")
    bad, over, n, small = [], {}, 0, {}
    k = 0
    while k * STEP <= end + 1e-9:
        t = round(min(k * STEP, end - 0.01), 2); k += 1
        boxes = page.evaluate(JS, t)
        for cls, txt, l, tp, r, b, o, fs, grp in boxes:
            n += 1
            right = 984 if b <= 1000 else 924
            if l < 96 - 1 or r > right + 1 or b > 1540 + 1:
                bad.append((t, cls, txt, l, tp, r, b))
            small[cls] = min(small.get(cls, 999), fs)
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, c = boxes[i], boxes[j]
                if a[8] and a[8] == c[8]:
                    continue                          # the plates of one headline
                w = min(a[4], c[4]) - max(a[2], c[2]); h = min(a[5], c[5]) - max(a[3], c[3])
                if w > 6 and h > 6:
                    key = (a[0] + ":" + a[1], c[0] + ":" + c[1])
                    over.setdefault(key, [t, t, w, h])
                    over[key][1] = t; over[key][2] = max(over[key][2], w); over[key][3] = max(over[key][3], h)
    browser.close()
print(f"\n{n} visible text boxes in {k} steps of {STEP} s; outside the safe area: {len(bad)}; text on text: {len(over)}")
seen = set()
for x in bad:
    if (x[1], x[2]) not in seen:
        seen.add((x[1], x[2])); print("   outside", x)
for (a, c), (t0, t1, w, h) in sorted(over.items(), key=lambda kv: kv[1][0]):
    print(f"   overlap {t0:5.2f}-{t1:5.2f} s  {w}x{h} px  «{a}» on «{c}»")
print("   smallest font size per kind (px):", {a: v for a, v in sorted(small.items())})
fail = len(bad) + len(over)
print("\nSWEEP", "CLEAN" if not fail else f"NOT CLEAN ({fail})")
sys.exit(1 if fail else 0)
