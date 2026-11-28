"""«برف و یخِ سبلان کجا رفت؟» (zagrosice_fa): puts the Persian paper (src/zagrosice_page) over Blender's frames
(src/zagrosice_blender.py) and the GMT maps (src/zagrosice_maps.py), in headless Chromium.

    python -I src/onebit_zagrosice.py --stills 0.5 2.0 12 21 30 40 50 60    # design stills: outputs/onebit/zagrosice/stills
    python -I src/onebit_zagrosice.py --film                                # the silent reel: outputs/onebit/zagrosice/silent.mp4
    python -I src/onebit_zagrosice.py --cover 1.4                           # the cover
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
PAGE = ROOT / "src" / "zagrosice_page"
BUILD = ROOT / "outputs" / "onebit" / "zagrosice"
BLENDER = Path.home() / "opt" / "blender-4.5.17-linux-x64" / "blender"
FPS = 25
DISSOLVE = 9
base.Handler.mount = dict(page=PAGE, build=BUILD, fonts=base.FONTS)


def frame_of(S: dict, k: int) -> str:
    """The 3D frame under the paper at the scene's k-th frame ("" for a map scene)."""
    if not S.get("shot"):
        return ""
    return f"/build/frames_day/{S['key']}/{k:05d}.jpg"


def shoot(page, frame: str, prev: str | None, mix: float, t: float, out: Path) -> None:
    page.evaluate("async ([f, p, m, t]) => { await window.setFrame(f, p, m); window.renderAt(t); }", [frame, prev, mix, t])
    page.wait_for_function("[...document.images].every(i => !i.getAttribute('src') || i.complete)")
    page.screenshot(path=str(out), type="jpeg", quality=95)


def still3d(S: dict, t: float) -> str:
    """For a design still: one Blender frame at film time t (rendered if missing), as a /build path."""
    f = BUILD / "stills3d" / f"{S['shot']}_{t:05.2f}.jpg"
    if not f.exists():
        subprocess.run([str(BLENDER), "-b", "--python", str(ROOT / "src" / "zagrosice_blender.py"), "--", "--shot", S["shot"],
                        "--still", str(t)], check=True, capture_output=True)
    return f"/build/stills3d/{f.name}"


def stills(times: list[float]) -> None:
    F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    out = BUILD / "stills"
    out.mkdir(parents=True, exist_ok=True)
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = rv.open_page(pw, srv.server_address[1])
        page.evaluate("async () => { await window.preload(); }")
        for t in times:
            S = [s for s in F["scenes"] if s["start"] <= t][-1]
            frame = still3d(S, t) if S.get("shot") else ""
            f = out / f"still_{t:05.2f}.jpg"
            page.evaluate("window.OVERLAP = 0")
            shoot(page, frame, None, 1.0, t, f)
            print("saved", f, "| labels touching:", page.evaluate("window.OVERLAP || 0"), flush=True)
        browser.close()


def cover(t: float) -> None:
    F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = rv.open_page(pw, srv.server_address[1])
        page.evaluate("async () => { await window.preload(); }")
        S = [s for s in F["scenes"] if s["start"] <= t][-1]
        assert S.get("wipe"), "the cover is the hook's wipe"
        page.evaluate("async ([f, t]) => { await window.setFrame(f, null, 1.0); window.renderAt(t); }", [still3d(S, t), t])
        # a still of the wipe halfway: the two years on their sides of the line (older left, newer right: the line runs
        # right to left), the date line of the film hidden (in the film it flips here)
        yb, ya = F["examples"][S["shot"]]["before_fa"].split()[-1], F["examples"][S["shot"]]["after_fa"].split()[-1]
        page.evaluate("""([yb, ya]) => {
            document.querySelector('.sub').style.display = 'none';
            const ys = document.querySelectorAll('.year');
            ys[0].textContent = yb; ys[1].textContent = ya;
            for (const [e, side] of [[ys[0], 'left'], [ys[1], 'right']]) {
                e.style.display = 'block'; e.style.opacity = '1'; e.style.top = '1240px'; e.style[side] = '70px'; } }""", [yb, ya])
        page.wait_for_function("[...document.images].every(i => !i.getAttribute('src') || i.complete)")
        o = BUILD / "zagrosice_fa_cover.png"
        page.screenshot(path=str(o), type="png")
        print("saved", o)
        browser.close()


def film(only: list | None = None) -> None:
    """All scenes, or only the named ones (the others' encoded parts are reused), then the whole film joined again."""
    F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
    srv = base.serve()
    from playwright.sync_api import sync_playwright
    parts = BUILD / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser, page = rv.open_page(pw, srv.server_address[1])
        page.evaluate("async () => { await window.preload(); }")
        for i, S in enumerate(F["scenes"]):
            n = round(S["length"] * FPS)
            if only and S["key"] not in only and (parts / f"{S['key']}.mp4").exists():
                continue
            if S.get("shot"):
                have = len(list((BUILD / "frames_day" / S["key"]).glob("*.jpg")))
                assert have >= n, (S["key"], f"{have} of {n} Blender frames")
            tmp = BUILD / "comp" / S["key"]
            tmp.mkdir(parents=True, exist_ok=True)
            prev = None
            if i > 0 and F["scenes"][i - 1].get("shot"):
                P = F["scenes"][i - 1]
                prev = frame_of(P, round(P["length"] * FPS) - 1) or None
            page.evaluate("window.OVERLAP = 0")
            for k in range(n):
                frame = frame_of(S, k)
                # a new shot or a map after a 3D scene: the last 3D frame dissolves under the new picture (a map after a
                # 3D scene opened on bare paper for a few frames, 28 Nov 2026); the same shot running on: no dissolve
                mix = (k + 1) / (DISSOLVE + 1) if (prev and k < DISSOLVE) else 1.0
                if prev and F["scenes"][i - 1].get("shot") == S.get("shot"):
                    mix = 1.0
                shoot(page, frame, prev if mix < 1 else None, mix, S["start"] + k / FPS, tmp / f"{k:05d}.jpg")
            overlaps = page.evaluate("window.OVERLAP || 0")
            assert overlaps == 0, (S["key"], f"labels touched in {overlaps} checks")
            rv.encode(tmp, n, parts / f"{S['key']}.mp4")
            shutil.rmtree(tmp)
            print(f"scene {S['key']}: {n} frames, encoded", flush=True)
        browser.close()
    lst = parts / "list.txt"
    lst.write_text("".join(f"file '{parts / (s['key'] + '.mp4')}'\n" for s in F["scenes"]))
    out = BUILD / "silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    print("saved", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stills", nargs="*", type=float)
    ap.add_argument("--film", action="store_true")
    ap.add_argument("--only", nargs="*", help="with --film: redo only these scenes")
    ap.add_argument("--cover", type=float, default=None)
    a = ap.parse_args()
    if a.stills:
        stills(a.stills)
    if a.cover is not None:
        cover(a.cover)
    if a.film:
        film(a.only)


if __name__ == "__main__":
    main()
