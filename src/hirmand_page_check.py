"""hirmand_fa: the page's widths, scene by scene, without the 3D (the composite stops on any flag; this says which line).

    python -I src/hirmand_page_check.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import onebit_hirmand as H  # noqa: E402

film = json.loads((H.BUILD / "film.json").read_text(encoding="utf-8"))
srv = H.base.serve()
from playwright.sync_api import sync_playwright  # noqa: E402
with sync_playwright() as pw:
    browser, page = H.open_page(pw, srv.server_address[1])
    for s in film["scenes"]:
        t = s["start"] + s["length"] - 0.5
        page.evaluate("window.OVERLAP = 0")
        page.evaluate("([t]) => window.renderAt(t, {})", [t])
        r = page.evaluate("""() => ({ heads: [...document.querySelectorAll('.head .line')].map(e => [e.textContent, e.scrollWidth, getComputedStyle(e).fontSize]),
                                    smalls: [...document.querySelectorAll('.smallcard .sc span')].map(e => [e.textContent, e.scrollWidth, getComputedStyle(e).fontSize]),
                                    overlap: window.OVERLAP || 0 })""")
        wide = [x for x in r["heads"] + r["smalls"] if x[1] > 776]
        print(f"{s['key']:9s} overlap {r['overlap']}  widest {max(x[1] for x in r['heads'] + r['smalls'])}px  font {r['smalls'][0][2] if r['smalls'] else ''}")
        for x in wide:
            print("   TOO WIDE", x[1], x[2], x[0])
    browser.close()
