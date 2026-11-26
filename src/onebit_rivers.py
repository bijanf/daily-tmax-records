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


FPS = 25
CRF = 16
DISSOLVE = 9                                           # frames (0.36 s) of each scene that dissolve from the scene before


def shoot(page, frame: str, prev: str | None, mix: float, t: float, pins: dict, out: Path) -> None:
    page.evaluate("async ([f, p, m, t, pins]) => { await window.setFrame(f, p, m); window.renderAt(t, pins); }", [frame, prev, mix, t, pins])
    page.screenshot(path=str(out), type="jpeg", quality=95)


def encode(folder: Path, n: int, out: Path, fps: int = FPS, crf: int = 12) -> None:
    import subprocess
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(folder / "%05d.jpg"), "-frames:v", str(n),
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
           "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)]
    subprocess.run(cmd, check=True)


def composite(page, film: dict, key: str, src: str, every: int, out: Path) -> int:
    """The scene's frames (every `every`th) with the paper over them, numbered from 0 in out; asserts no two labels touch."""
    scenes = film["scenes"]
    i = next(j for j, s in enumerate(scenes) if s["key"] == key)
    S = scenes[i]
    n = round(S["length"] * FPS)
    fr = BUILD / src / key
    ks = list(range(0, n, every))
    missing = [k for k in ks if not (fr / f"{k:05d}.jpg").exists()]
    assert not missing, (key, f"{len(missing)} frames not rendered, first {missing[0]}")
    prev = None
    if i > 0 and every == 1:
        pk = scenes[i - 1]["key"]
        prev = f"/build/{src}/{pk}/{round(scenes[i - 1]['length'] * FPS) - 1:05d}.jpg"
    out.mkdir(parents=True, exist_ok=True)
    page.evaluate("window.OVERLAP = 0")
    for m, k in enumerate(ks):
        pins = json.loads((fr / f"{k:05d}.json").read_text())
        mix = (k + 1) / (DISSOLVE + 1) if (prev and k < DISSOLVE) else 1.0
        shoot(page, f"/build/{src}/{key}/{k:05d}.jpg", prev, mix, S["start"] + k / FPS, pins, out / f"{m:05d}.jpg")
    overlaps = page.evaluate("window.OVERLAP || 0")
    assert overlaps == 0, (key, f"labels touched in {overlaps} checks")
    return len(ks)


def film(preview: bool, keys: list[str] | None, look: str = "day") -> None:
    import shutil
    film = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    src, every = ("preview", 5) if preview else (f"frames_{look}", 1)
    parts_dir = BUILD / ("parts_preview" if preview else f"parts_{look}")
    parts_dir.mkdir(parents=True, exist_ok=True)
    keys = keys or [s["key"] for s in film["scenes"]]
    with sync_playwright() as pw:
        browser, page = open_page(pw, srv.server_address[1])
        page.evaluate(f"window.LOOK = '{look}'")
        for key in keys:
            tmp = BUILD / "comp" / key
            n = composite(page, film, key, src, every, tmp)
            encode(tmp, n, parts_dir / f"{key}.mp4", fps=FPS // every if preview else FPS)
            shutil.rmtree(tmp)
            print(f"scene {key}: {n} frames, encoded", flush=True)
        browser.close()
    parts = [parts_dir / f"{s['key']}.mp4" for s in film["scenes"] if (parts_dir / f"{s['key']}.mp4").exists()]
    lst = parts_dir / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    import subprocess
    out = BUILD / ("preview.mp4" if preview else f"silent_{look}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    print("saved", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--looks", action="store_true")
    ap.add_argument("--preview", action="store_true", help="the preview frames (every 5th, 5 frames a second)")
    ap.add_argument("--film", action="store_true")
    ap.add_argument("--scenes", nargs="*")
    ap.add_argument("--look", default="day", choices=["day", "dark"])
    a = ap.parse_args()
    if a.looks:
        looks()
    if a.preview or a.film:
        film(a.preview, a.scenes, a.look)


if __name__ == "__main__":
    main()
