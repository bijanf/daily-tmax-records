"""HIRMAND (hirmand_fa): the second method for Gowd-e Zereh's open water (the double-check rule): Sentinel-2 L2A (ESA,
Planetary Computer), a different satellite from the Landsat measure (src/get_hirmand.py), on the same footprints.
MNDWI = (B03 - B11) / (B03 + B11) > 0 at 20 m on the Landsat measure's 30 m grid (bilinear); reflectance DN / 10000,
minus 0.1 from processing baseline 04.00 (25 Jan 2022) on; clouds and shadow from the SCL layer (classes 3, 8, 9, 10);
a date counts when >= 90 % of the footprint is seen. Prints km2 per date for each body.

    python -I src/hirmand_s2_area.py 2024-04-15 2024-05-10 gowd_east gowd_west
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.env import Env
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from get_hirmand import BODIES, G, footprint  # noqa: E402
from get_urmia import ENV, STAC, get  # noqa: E402
from hirmand_s2 import signed  # noqa: E402

WGS = "EPSG:4326"


def band(f, key, box, T, shape, res, nearest=False):
    W, S, E, N = box
    with Env(**ENV):
        with rasterio.open(signed(f["assets"][key]["href"])) as src:
            b = transform_bounds(WGS, src.crs, W, S, E, N)
            win = from_bounds(*b, transform=src.transform).round_offsets(op="floor").round_lengths(op="ceil")
            win = win.intersection(Window(0, 0, src.width, src.height))
            k = max(1, int(round(res / src.res[0])))
            h, w = max(1, int(win.height) // k), max(1, int(win.width) // k)
            arr = src.read(1, window=win, out_shape=(h, w),
                           resampling=Resampling.nearest if nearest else Resampling.average).astype(np.float32)
            st = src.window_transform(win) * rasterio.Affine.scale(win.width / w, win.height / h)
            crs = src.crs
    arr[arr == 0] = np.nan
    dst = np.full(shape, np.nan, np.float32)
    reproject(source=arr, destination=dst, src_transform=st, src_crs=crs, dst_transform=T, dst_crs=WGS,
              src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.nearest if nearest else Resampling.bilinear)
    return dst


def main() -> None:
    a, b, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    for name in names:
        fp, T, shape = footprint(name)
        box = BODIES[name][0]
        W, S, E, N = box
        lat = N - (np.arange(shape[0]) + 0.5) * G
        px = (G * 110.574) * (G * 111.32 * np.cos(np.radians(lat)))[:, None] * np.ones((1, shape[1]))
        body = {"collections": ["sentinel-2-l2a"], "bbox": list(box), "limit": 300,
                "datetime": f"{a}T00:00:00Z/{b}T23:59:59Z", "query": {"eo:cloud_cover": {"lt": 50}}}
        by = {}
        for f in get(STAC, body).get("features", []):
            by.setdefault(f["properties"]["datetime"][:10], []).append(f)
        print(f"== {name}: footprint {float((px * fp).sum()):.1f} km2; {len(by)} dates", flush=True)
        for date, feats in sorted(by.items()):
            g = np.full(shape, np.nan, np.float32)
            s = np.full(shape, np.nan, np.float32)
            ok = np.zeros(shape, bool)
            for f in feats:
                off = 0.1 if f["properties"].get("s2:processing_baseline", "00.00") >= "04.00" else 0.0
                try:
                    gg = band(f, "B03", box, T, shape, 20) / 10000.0 - off
                    ss = band(f, "B11", box, T, shape, 20) / 10000.0 - off
                    scl = band(f, "SCL", box, T, shape, 20, nearest=True)
                except Exception as e:                                       # noqa: BLE001
                    print("  skip", f["id"], str(e)[:60], flush=True)
                    continue
                seen = np.isfinite(gg) & np.isfinite(ss) & np.isfinite(scl) & ~np.isin(scl, [0, 1, 3, 8, 9, 10])
                take = seen & ~ok
                g[take], s[take] = gg[take], ss[take]
                ok |= take
            share = float((px * (fp & ok)).sum() / (px * fp).sum())
            if share < 0.9:
                print(f"  {date}: seen {share:.2f} (not counted)", flush=True)
                continue
            with np.errstate(all="ignore"):
                m = (g - s) / (g + s)
            wet = fp & ok & (m > 0)
            print(f"  {date}: seen {share:.2f}  open water {float((px * wet).sum()):7.1f} km2", flush=True)


if __name__ == "__main__":
    main()
