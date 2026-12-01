"""HIRMAND (hirmand_fa): Sentinel-2 L2A true colour (ESA Copernicus, from the Microsoft Planetary Computer) of Kamal
Khan, the canal and Gowd-e Zereh on every date in a window, ~40 m (the TCI 'visual' asset read at a quarter of its
resolution), to see where the water comes into the basin between two Landsat passes (advisor, 1 Dec 2026). Alcis's
canal line (feas_hirmand/src/alcis/New_Canal_System.geojson) and the old filling route (Previous_Filling_System) are
drawn thin in red and blue.

    python -I src/hirmand_s2.py 2024-04-14 2024-05-01     # data/hirmand/s2/<date>.jpg and a contact sheet
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.env import Env
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from get_urmia import ENV, STAC, get  # noqa: E402

_TOK = {}


def signed(href: str) -> str:
    """The Sentinel-2 token (get_urmia.signed signs for the Landsat collection only)."""
    import time
    if not _TOK or _TOK["exp"] - time.time() < 300:
        _TOK.update(tok=get("https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a")["token"],
                    exp=time.time() + 1800)
    return "/vsicurl/" + href + "?" + _TOK["tok"]

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "hirmand" / "s2"
ALCIS = Path.home() / "Documents/instagram_research/feasibility/feas_hirmand/src/alcis"
BOX = (61.55, 29.70, 62.50, 30.40)
G = 0.0004
K = 4                                            # read the TCI at 1/K of its resolution
WGS = "EPSG:4326"


def items(a: str, b: str) -> dict:
    body = {"collections": ["sentinel-2-l2a"], "bbox": list(BOX), "limit": 200,
            "datetime": f"{a}T00:00:00Z/{b}T23:59:59Z", "query": {"eo:cloud_cover": {"lt": 40}}}
    by = {}
    for f in get(STAC, body).get("features", []):
        by.setdefault(f["properties"]["datetime"][:10], []).append(f)
    return by


def tci(f, T, shape):
    W, S, E, N = BOX
    with Env(**ENV):
        with rasterio.open(signed(f["assets"]["visual"]["href"])) as src:
            b = transform_bounds(WGS, src.crs, W, S, E, N)
            win = from_bounds(*b, transform=src.transform).round_offsets(op="floor").round_lengths(op="ceil")
            win = win.intersection(Window(0, 0, src.width, src.height))
            k = K
            h, w = max(1, int(win.height) // k), max(1, int(win.width) // k)
            arr = src.read(window=win, out_shape=(3, h, w), resampling=Resampling.average).astype(np.float32)
            st = src.window_transform(win) * rasterio.Affine.scale(win.width / w, win.height / h)
            crs = src.crs
    arr[:, (arr == 0).all(0)] = np.nan
    out = []
    for i in range(3):
        dst = np.full(shape, np.nan, np.float32)
        reproject(source=arr[i], destination=dst, src_transform=st, src_crs=crs, dst_transform=T, dst_crs=WGS,
                  src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.bilinear)
        out.append(dst)
    return np.stack(out, -1)


def lines(d: ImageDraw.ImageDraw, W: float, N: float) -> None:
    for fn, col in (("New_Canal_System.geojson", (230, 40, 40)), ("Previous_Filling_System.geojson", (40, 90, 230))):
        for ft in json.load(open(ALCIS / fn))["features"]:
            pts = [((x - W) / G, (N - y) / G) for x, y in ft["geometry"]["coordinates"]]
            d.line(pts, fill=col, width=1)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    W, S, E, N = BOX
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    thumbs = []
    for date, feats in sorted(items(sys.argv[1], sys.argv[2]).items()):
        img = np.full((ny, nx, 3), np.nan, np.float32)
        for f in feats:
            im = tci(f, T, (ny, nx))
            take = np.isnan(img[..., 0]) & np.isfinite(im).all(-1)
            img[take] = im[take]
        cover = float(np.isfinite(img[..., 0]).mean())
        rgb = np.clip(np.nan_to_num(img), 0, 255).astype(np.uint8)
        pic = Image.fromarray(rgb)
        d = ImageDraw.Draw(pic)
        lines(d, W, N)
        cc = ", ".join(f"{f['properties']['s2:mgrs_tile']} cc{f['properties']['eo:cloud_cover']:.0f}" for f in feats)
        d.text((8, 8), f"{date}  cover {cover:.2f}  {cc}", fill=(255, 255, 0))
        pic.save(OUT / f"{date}.jpg", quality=88)
        thumbs.append(pic.resize((nx // 3, ny // 3)))
        print("saved", date, f"cover {cover:.2f}", cc, flush=True)
    if thumbs:
        cols = 3
        rows = (len(thumbs) + cols - 1) // cols
        w, h = thumbs[0].size
        sheet = Image.new("RGB", (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), "white")
        for i, t in enumerate(thumbs):
            sheet.paste(t, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
        sheet.save(OUT / f"sheet_{sys.argv[1]}_{sys.argv[2]}.jpg", quality=85)
        print("sheet", sheet.size)


if __name__ == "__main__":
    main()
