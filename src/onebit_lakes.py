"""«آبِ بختگان کجا رفت؟» (lakes_fa, the drying-lakes version of the rivers reel): puts the Persian paper
(src/lakes_page) over Blender's map frames (src/rivers_blender.py --film-dir outputs/onebit/lakes) and draws the
satellite scenes on the paper alone, in headless Chromium.

    python -I src/onebit_lakes.py --stills 0 2.4 8.5 18 30 40     # stills at these film times: outputs/onebit/lakes/stills
    python -I src/onebit_lakes.py --film                            # the silent reel: outputs/onebit/lakes/silent_day.mp4
    python -I src/onebit_lakes.py --cover 1.17                      # the cover: outputs/onebit/lakes/lakes_fa_cover.png
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit_elnino26i as base  # noqa: E402  (the server)
import onebit_rivers as rv  # noqa: E402  (open_page, encode)

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "src" / "lakes_page"
BUILD = ROOT / "outputs" / "onebit" / "lakes"
FPS = 25
DISSOLVE = 9
base.Handler.mount = dict(page=PAGE, build=BUILD, fonts=base.FONTS)


def frame_of(F: dict, S: dict, k: int, look: str) -> tuple[str, dict]:
    """The 3D frame under the paper at the scene's k-th frame ("" for a satellite scene) and its pins."""
    if S.get("sat"):
        return "", {}
    fr = BUILD / f"frames_{look}" / S["key"]
    pins = json.loads((fr / f"{k:05d}.json").read_text()) if (fr / f"{k:05d}.json").exists() else {}
    return f"/build/frames_{look}/{S['key']}/{k:05d}.jpg", pins


def shoot(page, frame: str, prev: str | None, mix: float, t: float, pins: dict, out: Path) -> None:
    page.evaluate("async ([f, p, m, t, pins]) => { await window.setFrame(f, p, m); window.renderAt(t, pins); }", [frame, prev, mix, t, pins])
    page.wait_for_function("[...document.images].every(i => !i.src || i.complete)")
    page.screenshot(path=str(out), type="jpeg", quality=95)


def stills(times: list[float], look: str) -> None:
    F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    out = BUILD / "stills"
    out.mkdir(parents=True, exist_ok=True)
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = rv.open_page(pw, srv.server_address[1])
        page.evaluate(f"window.LOOK = '{look}'")
        page.evaluate("async () => { await window.preloadSat(); }")
        for t in times:
            S = [s for s in F["scenes"] if s["start"] <= t][-1]
            k = int(round((t - S["start"]) * FPS))
            frame, pins = frame_of(F, S, k, look)
            if frame and not (BUILD / frame[len("/build/"):]).exists():          # stills use the scene's first frame
                frame, pins = frame_of(F, S, 0, look)
            f = out / f"still_{t:05.2f}.jpg"
            page.evaluate("window.OVERLAP = 0")
            shoot(page, frame, None, 1.0, t, pins, f)
            print("saved", f, "| labels touching / off the page:", page.evaluate("window.OVERLAP || 0"))
        browser.close()


def cover(t: float, look: str) -> None:
    """The cover: the hook with the wipe halfway (1 - (1 - x)^3 = 0.5 at 1.17 s), both years' labels and both lines
    at full strength (in the film they cross-fade), so the still says which side is which year."""
    F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = rv.open_page(pw, srv.server_address[1])
        page.evaluate(f"window.LOOK = '{look}'")
        page.evaluate("async () => { await window.preloadSat(); }")
        S = [s for s in F["scenes"] if s["start"] <= t][-1]
        assert S.get("sat"), "the cover is a satellite scene's wipe"
        page.evaluate("async ([t]) => { await window.setFrame('', null, 1.0); window.renderAt(t, {}); }", [t])
        page.evaluate("""() => {
            document.querySelectorAll('.satlab').forEach(e => { if (e.textContent && e.style.display !== 'none') e.style.opacity = '1'; });
            document.querySelectorAll('.s').forEach(s => { s.style.opacity = '1'; s.style.transform = 'none'; }); }""")
        page.wait_for_function("[...document.images].every(i => !i.src || i.complete)")
        out = BUILD / "lakes_fa_cover.png"
        page.screenshot(path=str(out), type="png")
        print("saved", out)
        browser.close()


def film(look: str) -> None:
    F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    parts = BUILD / f"parts_{look}"
    parts.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser, page = rv.open_page(pw, srv.server_address[1])
        page.evaluate(f"window.LOOK = '{look}'")
        page.evaluate("async () => { await window.preloadSat(); }")
        page.evaluate("window.OVERLAP = 0")
        for i, S in enumerate(F["scenes"]):
            n = round(S["length"] * FPS)
            tmp = BUILD / "comp" / S["key"]
            tmp.mkdir(parents=True, exist_ok=True)
            prev = None
            if i > 0:
                P = F["scenes"][i - 1]
                prev = frame_of(F, P, round(P["length"] * FPS) - 1, look)[0] or None
            for k in range(n):
                frame, pins = frame_of(F, S, k, look)
                mix = (k + 1) / (DISSOLVE + 1) if (prev and frame and k < DISSOLVE) else 1.0
                shoot(page, frame, prev, mix, S["start"] + k / FPS, pins, tmp / f"{k:05d}.jpg")
            overlaps = page.evaluate("window.OVERLAP || 0")
            assert overlaps == 0, (S["key"], f"labels touched in {overlaps} checks")
            rv.encode(tmp, n, parts / f"{S['key']}.mp4")
            shutil.rmtree(tmp)
            print(f"scene {S['key']}: {n} frames, encoded", flush=True)
        browser.close()
    lst = parts / "list.txt"
    lst.write_text("".join(f"file '{parts / (s['key'] + '.mp4')}'\n" for s in F["scenes"]))
    out = BUILD / f"silent_{look}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    print("saved", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stills", nargs="*", type=float)
    ap.add_argument("--film", action="store_true")
    ap.add_argument("--cover", type=float, default=None, help="the cover at this film time (1.17: the wipe halfway)")
    ap.add_argument("--look", default="day", choices=["day", "dark"])
    a = ap.parse_args()
    if a.stills:
        stills(a.stills, a.look)
    if a.cover is not None:
        cover(a.cover, a.look)
    if a.film:
        film(a.look)


if __name__ == "__main__":
    main()
