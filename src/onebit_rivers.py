"""«آبِ رودهای ایران کجا می‌رود؟» (rivers_fa): puts the Persian paper (src/rivers_page) over Blender's frames
(src/rivers_blender.py, outputs/onebit/rivers) in headless Chromium.

    python -I src/onebit_rivers.py --looks          # the two look stills (day, dark): outputs/onebit/rivers/stills_comp
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit_elnino26i as base  # noqa: E402  (the server)

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "src" / "rivers_page"
BUILD = ROOT / "outputs" / "onebit" / "rivers"
base.Handler.mount = dict(page=PAGE, build=BUILD, fonts=base.FONTS)
WALL = dict(day="#1F5A8C", dark=None)                  # the look stills' wall colours (dark: each destination's own)


def open_page(pw, port: int):
    browser = pw.chromium.launch(args=["--force-color-profile=srgb", "--font-render-hinting=none"])
    page = browser.new_page(viewport=dict(width=1080, height=1920), device_scale_factor=1)
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{port}/page/film.html")
    page.wait_for_function("window.READY === true || window.FAILED", timeout=60000)
    failed = page.evaluate("window.FAILED || ''")
    assert not failed and not errors, (failed, errors)
    return browser, page


def looks() -> None:
    P = json.loads((BUILD / "packs.json").read_text(encoding="utf-8"))
    out = BUILD / "stills_comp"
    out.mkdir(parents=True, exist_ok=True)
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = open_page(pw, srv.server_address[1])
        for look in ("day", "dark"):
            cols = {k: v[0 if look == "day" else 1] for k, v in P["colours"].items()}
            page.evaluate("async (f) => { await window.setFrame(f); }", f"/build/stills/look_{look}.jpg")
            bad = page.evaluate("([t, c, w]) => window.renderStill(t, c, w)", [look, cols, WALL[look] or cols["gulf"]])
            assert bad == 0, f"{bad} lines run out of their cards"
            page.screenshot(path=str(out / f"look_{look}.jpg"), type="jpeg", quality=93)
            print("saved", out / f"look_{look}.jpg")
        browser.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--looks", action="store_true")
    a = ap.parse_args()
    if a.looks:
        looks()


if __name__ == "__main__":
    main()
