"""«زمینِ رفسنجان پایین می‌رود» (kerman_fa, version 3, daylight 3D): the Kerman reel.

The words, numbers, pictures and clock come from src/kerman.py; the page src/kerman_page/ draws any moment; this file
steps it through every frame in headless Chromium and encodes the silent reel, with the machinery of
src/onebit_elnino26i.py. No sound is made here: src/onebit_score_kerman.py writes the score.

    outputs/onebit/social/kerman_fa_reel.mp4 (silent), _cover.png, _t<sec>.png (stills)

    python -I src/kerman3d.py                  # film.json and the terrains (after src/kerman.py)
    python -I src/onebit_kerman3d.py --stills    # the cover and stills
    python -I src/onebit_kerman3d.py             # the silent reel
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit_elnino26i as base  # noqa: E402  (the server, the page loader, the frame worker, the encoder)

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "src" / "kerman3d_page"
BUILD = ROOT / "outputs" / "onebit" / "kerman3d"
STEM = "kerman3d_fa"
base.Handler.mount = dict(page=PAGE, build=BUILD, fonts=base.FONTS, vendor=ROOT / "src" / "cycles_page" / "vendor")   # three.js, vendored once


def worker_jpg(args) -> int:
    """As base.worker, but JPEG frames (quality 95): 2,025 PNG frames of the 81 s re-paced reel (about 5 GB) did not fit on
    the disk on 2 Dec 2026."""
    port, cut, frames, folder = args
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = base.open_page(pw, port, cut)
        for k in frames:
            page.evaluate("t => window.renderAt(t)", k / base.FPS)
            page.screenshot(path=str(Path(folder) / f"{k:05d}.jpg"), type="jpeg", quality=95)
        browser.close()
    return len(frames)


def encode_jpg(folder: Path, n: int, out: Path) -> None:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(base.FPS), "-i", str(folder / "%05d.jpg"),
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-frames:v", str(n), "-shortest", "-c:a", "aac",
           "-b:a", "192k", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
           "-preset", "slow", "-crf", str(base.CRF), "-profile:v", "high", "-colorspace", "bt709", "-color_primaries",
           "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stills", action="store_true", help="cover and stills only, no video")
    ap.add_argument("--at", type=float, nargs="*", help="stills at these times only")
    ap.add_argument("--workers", type=int, default=5)      # each browser holds the dive's large pictures: 8 at once ran out of room
    args = ap.parse_args()
    film = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    n = round(film["end"] * base.FPS)
    base.SOCIAL.mkdir(parents=True, exist_ok=True)
    stem = base.SOCIAL / STEM
    q = "d"                                             # open_page asks for film.html?cut=<this>; this page has one cut
    srv = base.serve()
    port = srv.server_address[1]
    if args.stills or args.at:
        from playwright.sync_api import sync_playwright
        times = args.at or sorted({0.0} | {round(s["start"] + f * s["length"], 2) for s in film["scenes"] for f in (0.5, 0.97)})
        with sync_playwright() as pw:
            browser, page = base.open_page(pw, port, q)
            base.shoot(page, film["cover_t"], Path(f"{stem}_cover.png"))
            if not args.at:
                for old in base.SOCIAL.glob(f"{stem.name}_t*.png"):
                    old.unlink()
            for t in times:
                base.shoot(page, t, Path(f"{stem}_t{t:05.2f}.png"))
                print("saved", f"{stem}_t{t:05.2f}.png")
            browser.close()
        return
    folder = Path(tempfile.mkdtemp(prefix="kerman3d_", dir=BUILD))
    try:
        jobs = [(port, q, list(range(k, n, args.workers)), str(folder)) for k in range(args.workers)]
        with mp.get_context("spawn").Pool(args.workers) as pool:
            done = sum(pool.map(worker_jpg, jobs))
        assert done == n and len(list(folder.glob("*.jpg"))) == n, (done, n)
        encode_jpg(folder, n, Path(f"{stem}_reel.mp4"))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("saved", f"{stem}_reel.mp4", f"({n} frames)")


if __name__ == "__main__":
    main()
