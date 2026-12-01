"""HIRMAND (hirmand_fa, «آبِ هیرمند کجا می‌رود؟»): the open water of the lower Helmand's water bodies, every clear Landsat 8/9
pass of 2013-2026 (Collection 2 Level-2, Microsoft Planetary Computer, keyless; the helpers of get_urmia.py), per body:

    gowd       Gowd-e Zereh (Afghanistan), the terminal depression: JRC extent piece centred 29.85 N 61.89 E
    chahnimeh  Iran's Chah-nimeh reservoirs near Zabol: the JRC pieces about 30.77-30.82 N, 61.56-61.70 E
    kamalkhan  the reservoir by 30.52 N 61.83 E (Kamal Khan, to be confirmed against the literature's coordinates)
The Hamoun's late-spring series is the reviewed one of the Hamoun reels (data/hamoun/area_spring.csv).

A body's footprint: JRC Global Surface Water's extent of any water 1984-2021 (Pekel et al. 2016) on ~30 m, the piece(s)
named above, grown by 300 m (a reservoir filled after 2021 may reach past the 1984-2021 extent). Per scene (each WRS
path/row separately, no mosaics): the footprint's clear share (QA bits 1-4 off) must be >= 0.9; open water = MNDWI > 0
(variants -0.1, +0.1, and with NIR < 0.15) inside the footprint; area in km2. Per year: the late-spring value (median of
the passes of 1 May - 15 June, the Hamoun series' window) and the year's maximum.

    python -I src/get_hirmand.py           # data/hirmand/passes.csv, years.csv
"""
from __future__ import annotations

import csv
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.env import Env
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from get_urmia import ENV, STAC, get, signed  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "hirmand"
WGS = CRS.from_epsg(4326)
G = 0.0003
SCALE, OFFSET = 0.0000275, -0.2
JRC = "/vsicurl/https://storage.googleapis.com/global-surface-water/downloads2021/extent/extent_{}v1_4_2021.tif"
# body: box (W, S, E, N), seed points (lat, lon) of its JRC pieces
BODIES = dict(
    gowd=((61.25, 29.60, 62.56, 30.15), [(29.846, 61.887)]),
    chahnimeh=((61.50, 30.72, 61.76, 30.87), [(30.780, 61.567), (30.819, 61.702), (30.777, 61.659), (30.766, 61.696)]),
    kamalkhan=((61.76, 30.42, 61.90, 30.62), [(30.515, 61.827)]),
)
YEARS = range(2013, 2027)


def footprint(name: str) -> tuple:
    box, seeds = BODIES[name]
    W, S, E, N = box
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    out = np.zeros((ny, nx), np.uint8)
    env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")
    for tile, lo, hi in (("60E_40N", 30.0, 40.0), ("60E_30N", 20.0, 30.0)):
        s, n = max(S, lo), min(N, hi)
        if s >= n:
            continue
        with rasterio.Env(**env):
            with rasterio.open(JRC.format(tile)) as src:
                win = from_bounds(W, s, E, n, transform=src.transform).round_offsets().round_lengths()
                a = src.read(1, window=win).astype(np.float32)
                st = src.window_transform(win)
        dst = np.zeros((ny, nx), np.float32)
        reproject(a, dst, src_transform=st, src_crs=WGS, dst_transform=T, dst_crs=WGS, resampling=Resampling.max)
        out = np.maximum(out, (dst > 0).astype(np.uint8))
    lab, _ = ndimage.label(out)
    keep = np.zeros_like(out, bool)
    for la, lo_ in seeds:
        j, i = int((N - la) / G), int((lo_ - W) / G)
        win = lab[max(0, j - 5):j + 6, max(0, i - 5):i + 6]
        ids = np.unique(win[win > 0])
        keep |= np.isin(lab, ids)
    keep = ndimage.binary_dilation(keep, iterations=10)                  # 300 m
    return keep, T, (ny, nx)


def search(box, year: int) -> list:
    body = {"collections": ["landsat-c2-l2"], "bbox": list(box), "limit": 500,
            "datetime": f"{year}-01-01T00:00:00Z/{year}-12-31T23:59:59Z"}
    feats = get(STAC, body).get("features", [])
    return [f for f in feats if f["id"][:4] in ("LC08", "LC09") and (f["properties"].get("eo:cloud_cover") or 0) <= 60]


def measure(feat, box, T, shape, fp) -> dict | None:
    a = feat["assets"]
    W, S, E, N = box
    for attempt in range(3):
        try:
            with Env(**ENV):
                with rasterio.open(signed(a["qa_pixel"]["href"])) as q:
                    b = transform_bounds(WGS, q.crs, W, S, E, N)
                    win = from_bounds(*b, transform=q.transform).round_offsets(op="floor").round_lengths(op="ceil")
                    win = win.intersection(Window(0, 0, q.width, q.height))
                    st, crs = q.window_transform(win), q.crs
                    qa = q.read(1, window=win).astype(np.float32)
                dn = {}
                for band in ("green", "nir08", "swir16"):
                    with rasterio.open(signed(a[band]["href"])) as src:
                        dn[band] = src.read(1, window=win).astype(np.float32)[: qa.shape[0], : qa.shape[1]]

            def to_grid(arr):
                dst = np.full(shape, np.nan, np.float32)
                reproject(source=arr, destination=dst, src_transform=st, src_crs=crs, dst_transform=T, dst_crs=WGS,
                          src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.nearest)
                return dst
            qg = to_grid(qa)
            qi = np.where(np.isfinite(qg), qg, 1).astype(np.uint16)
            r = {k: to_grid(np.where(v == 0, np.nan, v * SCALE + OFFSET)) for k, v in dn.items()}
            clear = ((qi & 1) == 0) & ((qi & 0b11110) == 0) & np.isfinite(r["green"]) & np.isfinite(r["swir16"])
            share = float(clear[fp].mean())
            if share < 0.9:
                return dict(id=feat["id"], date=feat["properties"]["datetime"][:10], clear=round(share, 3))
            with np.errstate(all="ignore"):
                mndwi = (r["green"] - r["swir16"]) / (r["green"] + r["swir16"])
            lat = N - (np.arange(shape[0]) + 0.5) * G
            px = (G * 110.574) * (G * 111.32 * np.cos(np.radians(lat)))[:, None] * np.ones((1, shape[1]))
            out = dict(id=feat["id"], date=feat["properties"]["datetime"][:10], clear=round(share, 3))
            for k, cond in (("base", mndwi > 0), ("m", mndwi > -0.1), ("p", mndwi > 0.1), ("nir", (mndwi > 0) & (r["nir08"] < 0.15))):
                w = cond & clear & fp
                out["km2_" + k] = round(float((px * w).sum() / clear[fp].mean()), 2)   # scaled to the whole footprint
            return out
        except Exception as ex:                       # network hiccups
            err = repr(ex)[:160]
            time.sleep(6 * (attempt + 1))
    print("  failed", feat["id"], err, flush=True)
    return None


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or list(BODIES)
    rows = []
    for name in names:
        fp, T, shape = footprint(name)
        box = BODIES[name][0]
        lat = box[3] - (np.arange(shape[0]) + 0.5) * G
        px = (G * 110.574) * (G * 111.32 * np.cos(np.radians(lat)))[:, None]
        print(f"== {name}: footprint {float((px * fp).sum()):.1f} km2", flush=True)
        for y in YEARS:
            feats = search(box, y)
            with ThreadPoolExecutor(4) as ex:
                got = [g for g in ex.map(lambda f: measure(f, box, T, shape, fp), feats) if g]
            ok = [g for g in got if "km2_base" in g]
            for g in got:
                rows.append(dict(body=name, **g))
            spring = [g["km2_base"] for g in ok if "05-01" <= g["date"][5:] <= "06-15"]
            print(f"  {y}: {len(feats)} scenes, {len(ok)} clear; late spring median "
                  f"{np.median(spring) if spring else float('nan'):.1f} km2 ({len(spring)}), year max {max([g['km2_base'] for g in ok], default=float('nan')):.1f}", flush=True)
    keys = ["body", "id", "date", "clear", "km2_base", "km2_m", "km2_p", "km2_nir"]
    with open(OUT / "passes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})


if __name__ == "__main__":
    main()
