"""CASPIAN COAST (coastline_fa): true-colour pictures of a segment, the clearest late-summer Landsat pass of 1995 and of
2026, for the eye check of the measure (src/get_coastline.py) and later the reel. Writes data/coastline/pics/<seg>_<year>.jpg
(2 % - 98 % stretch, the same for both years) and <seg>_pair.jpg (side by side, the 1995 sea edge drawn on both).

    python -I src/coastline_pics.py gomishan
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.env import Env
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from get_coastline import G, NORTH_LIMIT, OFFSET, OUT, SCALE, SEGMENTS, WGS, YEARS, sea_of, search, water  # noqa: E402
from get_urmia import ENV, signed  # noqa: E402


def clear_share(feat, box) -> float:
    W, S, E, N = box
    with Env(**ENV):
        with rasterio.open(signed(feat["assets"]["qa_pixel"]["href"])) as q:
            b = transform_bounds(WGS, q.crs, W, S, E, N)
            win = from_bounds(*b, transform=q.transform).round_offsets(op="floor").round_lengths(op="ceil")
            qa = q.read(1, window=win.intersection(Window(0, 0, q.width, q.height)))
    return float((((qa & 1) == 0) & ((qa & 0b11110) == 0)).mean())


def rgb_of(feat, box, T, shape):
    a = feat["assets"]
    W, S, E, N = box
    with Env(**ENV):
        with rasterio.open(signed(a["qa_pixel"]["href"])) as q:
            b = transform_bounds(WGS, q.crs, W, S, E, N)
            win = from_bounds(*b, transform=q.transform).round_offsets(op="floor").round_lengths(op="ceil")
            win = win.intersection(Window(0, 0, q.width, q.height))
            st, crs = q.window_transform(win), q.crs
            qa = q.read(1, window=win)
        out = []
        for band in ("red", "green", "blue"):
            with rasterio.open(signed(a[band]["href"])) as src:
                arr = src.read(1, window=win).astype(np.float32)[: qa.shape[0], : qa.shape[1]]
            arr = np.where(arr == 0, np.nan, arr * SCALE + OFFSET)
            dst = np.full(shape, np.nan, np.float32)
            reproject(source=arr, destination=dst, src_transform=st, src_crs=crs, dst_transform=T, dst_crs=WGS,
                      src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.bilinear)
            out.append(dst)
    return np.stack(out, -1)


def main() -> None:
    seg = sys.argv[1]
    box, prs, side = SEGMENTS[seg]
    W, S, E, N = box
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    d = OUT / "pics"
    d.mkdir(parents=True, exist_ok=True)
    pics, edges = {}, {}
    for year in (1995, 2026):
        feats = search(box, year, prs, YEARS[year])
        best, score = None, -1
        for f in feats:                                   # the clearest pass over the box itself (QA: no fill, cloud, shadow,
            sc = clear_share(f, box)                      # cirrus), not the scene-wide cloud cover
            print(f"   {f['id']}  clear {sc:.3f}", flush=True)
            if sc > score:
                best, score = f, sc
        img = rgb_of(best, box, T, (ny, nx))
        pics[year] = (img, best["id"])
        z = dict(np.load(OUT / f"{seg}_{year}.npz"))
        edges[year] = sea_of(water(z, "half"), side)
        print(year, best["id"], flush=True)
    allv = np.concatenate([p[0][np.isfinite(p[0])] for p in pics.values()])
    lo, hi = np.percentile(allv, 2), np.percentile(allv, 98)
    lat = (N - (np.arange(ny) + 0.5) * G)[:, None]
    iran = (lat <= NORTH_LIMIT.get(seg, 90.0)) & np.ones((1, nx), bool)
    line = edges[1995] & ~ndimage.binary_erosion(edges[1995], iterations=2) & iran
    tiles = []
    for year in (1995, 2026):
        img = np.clip((pics[year][0] - lo) / (hi - lo), 0, 1) ** 0.8
        img = np.nan_to_num(img, nan=0.0)
        rgb = (img * 255).astype(np.uint8)
        Image.fromarray(rgb).save(d / f"{seg}_{year}.jpg", quality=92)
        over = rgb.copy()
        over[line] = (255, 200, 0)
        im = Image.fromarray(over)
        ImageDraw.Draw(im).text((10, 10), f"{year}  {pics[year][1]}", fill=(255, 255, 255))
        tiles.append(im)
    w, h = tiles[0].size
    pair = Image.new("RGB", (2 * w + 10, h), (255, 255, 255))
    pair.paste(tiles[0], (0, 0)); pair.paste(tiles[1], (w + 10, 0))
    pair.save(d / f"{seg}_pair.jpg", quality=88)
    print("saved", d / f"{seg}_pair.jpg", pair.size)


if __name__ == "__main__":
    main()
