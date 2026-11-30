"""«ساحلِ کاسپین» (coastline_fa): puts the Persian paper (src/coastline_page) over Blender's frames (src/coastline_blender.py,
outputs/onebit/coastline/frames/<scene>/) in headless Chromium and encodes the silent reel, scene by scene (each scene's
composited frames are encoded and deleted before the next: the laptop has little free disk). No sound here: the score is
src/onebit_score_coastline.py.

    python -I src/onebit_coastline.py --stills          # the cover and a still of each scene from the rendered frames/stills
    python -I src/onebit_coastline.py                   # the silent reel: outputs/onebit/social/coastline_fa_reel.mp4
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

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "src" / "coastline_page"
BUILD = ROOT / "outputs" / "onebit" / "coastline"
STEM = "coastline_fa"
FPS = 25
CRF = 16
DISSOLVE = 9                                           # frames (0.3 s) of each scene that dissolve from the scene before
base.Handler.mount = dict(page=PAGE, build=BUILD, fonts=base.FONTS)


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


def shoot(page, frame: str, prev: str | None, mix: float, t: float, pins: dict, out: Path) -> None:
    page.evaluate("async ([f, p, m, t, pins]) => { await window.setFrame(f, p, m); window.renderAt(t, pins); }", [frame, prev, mix, t, pins])
    page.screenshot(path=str(out), type="jpeg", quality=95)


def scene_frames(film: dict, key: str) -> int:
    s = next(s for s in film["scenes"] if s["key"] == key)
    return round(s["length"] * FPS)


def composite(page, film: dict, key: str, out: Path) -> int:
    scenes = film["scenes"]
    i = next(j for j, s in enumerate(scenes) if s["key"] == key)
    S = scenes[i]
    n = scene_frames(film, key)
    fr = BUILD / "frames" / key
    missing = [k for k in range(n) if not (fr / f"{k:05d}.jpg").exists()]
    assert not missing, (key, f"{len(missing)} frames not rendered, first {missing[0]}")
    prev = None
    if i > 0:
        pk = scenes[i - 1]["key"]
        prev = f"/build/frames/{pk}/{scene_frames(film, pk) - 1:05d}.jpg"
    out.mkdir(parents=True, exist_ok=True)
    page.evaluate("window.OVERLAP = 0")
    for k in range(n):
        pins = json.loads((fr / f"{k:05d}.json").read_text())
        mix = (k + 1) / (DISSOLVE + 1) if (prev and k < DISSOLVE) else 1.0
        shoot(page, f"/build/frames/{key}/{k:05d}.jpg", prev, mix, S["start"] + k / FPS, pins, out / f"{k:05d}.jpg")
    overlaps = page.evaluate("window.OVERLAP || 0")
    assert overlaps == 0, (key, f"labels touched in {overlaps} checks")             # names and values (30 Nov 2026)
    return n


def encode(folder: Path, n: int, out: Path, crf: int = 12) -> None:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(folder / "%05d.jpg"), "-frames:v", str(n),
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
           "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(out)]
    subprocess.run(cmd, check=True)


def join(parts: list[Path], out: Path) -> None:
    """The scenes into the silent reel, re-encoded once at the social CRF, with an empty stereo track (as onebit.video)."""
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
           "-shortest", "-c:a", "aac", "-b:a", "192k", "-c:v", "libx264", "-preset", "slow", "-crf", str(CRF), "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    lst.unlink()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stills", action="store_true", help="composite the Blender stills (outputs/onebit/coastline/stills)")
    ap.add_argument("--scenes", nargs="*", help="only these scenes (their parts are kept for the join)")
    args = ap.parse_args()
    film = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    srv = base.serve()
    port = srv.server_address[1]
    from playwright.sync_api import sync_playwright
    if args.stills:
        out = BUILD / "stills_comp"
        out.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            browser, page = open_page(pw, port)
            for j in sorted((BUILD / "stills").glob("*.json")):
                key, t = j.stem.rsplit("_", 1)
                S = next(s for s in film["scenes"] if s["key"] == key)
                shoot(page, f"/build/stills/{j.stem}.jpg", None, 1.0, S["start"] + float(t), json.loads(j.read_text()), out / f"{j.stem}.jpg")
                print("saved", out / f"{j.stem}.jpg")
            browser.close()
        return
    parts_dir = BUILD / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    keys = args.scenes or [s["key"] for s in film["scenes"]]
    with sync_playwright() as pw:
        browser, page = open_page(pw, port)
        for key in keys:
            tmp = BUILD / "comp" / key
            n = composite(page, film, key, tmp)
            encode(tmp, n, parts_dir / f"{key}.mp4")
            shutil.rmtree(tmp)
            free = shutil.disk_usage(BUILD).free / 1e9
            print(f"scene {key}: {n} frames, encoded; {free:.1f} GB free", flush=True)
            assert free > 1.5, "under 1.5 GB free: stopped"            # the disk had 3.9 GB free on 30 Nov
        browser.close()
    parts = [parts_dir / f"{s['key']}.mp4" for s in film["scenes"]]
    if all(p.exists() for p in parts):
        base.SOCIAL.mkdir(parents=True, exist_ok=True)
        join(parts, base.SOCIAL / f"{STEM}_reel.mp4")
        print("saved", base.SOCIAL / f"{STEM}_reel.mp4")


if __name__ == "__main__":
    main()
