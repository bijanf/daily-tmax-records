"""The satellite pictures of the drying-lakes reel (lakes_fa), page-ready: ONE tone curve for every lake and year
(clip(rgb / 0.55, 0, 1) ** (1 / 1.8), as the Urmia 2 reel), each picture resampled so that a kilometre east is as
long as a kilometre north (cos latitude), pixels a year never saw clear filled from the other year of its pair.

    Bakhtegan and Tashk   data/lakes/bakhtegan/colour_<year>.npz (src/get_lakes.py), 20 Aug-10 Oct, every path
    Urmia                 data/urmia/colour_<year>.npz (src/get_urmia.py), late summer, the median of its layers
    Hamun                 data/hamoun/colour_<year>.npz (src/get_hamoun.py), late spring

    outputs/onebit/lakes/pics/<lake>_<year>.jpg
    python -I src/lakes_pictures.py
"""

from __future__ import annotations

import json
import math
import warnings
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs" / "onebit" / "lakes" / "pics"
# lake: (source folder, key, years, latitude for the aspect)
SETS = dict(bakhtegan=("lakes/bakhtegan", "rgb", (1996, 1998, 2025, 2026), 29.5),   # 1998 fills 1996 (P1)
            urmia=("urmia", "strict", (1998, 2025, 2026), 37.7),
            hamoun=("hamoun", "strict", (1998, 2025, 2026), 31.0))
WIDTH = 1080                                                         # pixels across, the frame's width


def load(folder: str, key: str, year: int) -> np.ndarray:
    d = np.load(DATA / folder / f"colour_{year}.npz")
    a = d[key].astype(np.float32)
    if a.ndim == 4:                                                  # layers (paths or scenes): their median
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            a = np.nanmedian(a, axis=0)
    return a


def tone(a: np.ndarray) -> np.ndarray:
    return np.clip(a / 0.55, 0, 1) ** (1 / 1.8)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for lake, (folder, key, years, lat) in SETS.items():
        pics = {y: load(folder, key, y) for y in years}
        shapes = {p.shape for p in pics.values()}
        assert len(shapes) == 1, (lake, shapes)
        for y in years:
            a = pics[y].copy()
            unseen = np.isnan(a[0])
            for other in sorted((o for o in years if o != y), key=lambda o: abs(o - y)):   # the nearest year first
                fill = np.isnan(a[0]) & ~np.isnan(pics[other][0])
                a[:, fill] = pics[other][:, fill]
            rgb = (np.moveaxis(tone(np.nan_to_num(a, nan=0.25)), 0, -1) * 255).round().astype(np.uint8)
            h, w = rgb.shape[:2]
            w2 = int(round(w * math.cos(math.radians(lat))))         # a degree east is shorter than a degree north
            scale = WIDTH / w2
            im = Image.fromarray(rgb).resize((WIDTH, int(round(h * scale))), Image.LANCZOS)
            f = OUT / f"{lake}_{y}.jpg"
            im.save(f, quality=92)
            meta[f"{lake}_{y}"] = dict(file=f"pics/{f.name}", w=im.width, h=im.height, filled_pct=round(100 * float(unseen.mean()), 2))
            print(f"{lake} {y}: {im.width} x {im.height}, filled from another year {100 * unseen.mean():.1f} %")
    (OUT / "pics.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
