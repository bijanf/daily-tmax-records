"""Look test, step 1: terrain grids and ground pictures for the Damavand box (UTM 39N), from Copernicus GLO-30 and
Sentinel-2 L2A of 17 Mar 2025. Two levels: the whole box (heights 80 m, picture 40 m) and a fine patch around the
summit (heights 30 m, picture 10 m). The picture is surface reflectance with part of the scene's own sun shading taken
out (Minnaert, k), so that Blender can light it again.

    src/get_peaks.sh                                         # the ten source files, about 1.3 GB, into data/peaks/raw
    python -I src/peaks_ground.py data/peaks/raw data/peaks  # needs rasterio, scipy, pillow
"""
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from PIL import Image
from rasterio.enums import Resampling
from rasterio.warp import reproject
from rasterio.windows import from_bounds
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
CRS = "EPSG:32639"
BOXES = dict(coarse=dict(w=500_000, e=660_000, s=3_890_400, n=4_000_000, dem=80, pic=40),
             fine=dict(w=572_000, e=632_000, s=3_952_000, n=4_000_000, dem=30, pic=10))
SUN_AZ, SUN_EL, K = 151.6, 49.5, 0.55          # the scene's sun (STAC metadata); Minnaert exponent


def dem(b):
    nx, ny = (b["e"] - b["w"]) // b["dem"] + 1, (b["n"] - b["s"]) // b["dem"] + 1
    tr = Affine(b["dem"], 0, b["w"] - b["dem"] / 2, 0, -b["dem"], b["n"] + b["dem"] / 2)      # cell centres on the box lines
    out = np.full((ny, nx), np.nan, np.float32)
    for f in sorted(RAW.glob("dem_*.tif")):
        with rasterio.open(f) as src:
            part = np.full((ny, nx), np.nan, np.float32)
            reproject(rasterio.band(src, 1), part, dst_transform=tr, dst_crs=CRS, dst_nodata=np.nan, resampling=Resampling.cubic)
            out = np.where(np.isnan(out), part, out)
    assert not np.isnan(out).any(), int(np.isnan(out).sum())
    return out


def bands(b):
    step = b["pic"] // 10
    nx, ny = (b["e"] - b["w"]) // b["pic"], (b["n"] - b["s"]) // b["pic"]
    rgb = np.zeros((ny, nx, 3), np.float32)
    for tile in ("WV", "XV"):
        for i, band in enumerate(("B04", "B03", "B02")):
            with rasterio.open(RAW / f"{tile}_{band}.tif") as src:
                l, btm, r, top = src.bounds
                w, e, s, n = max(b["w"], l), min(b["e"], r), max(b["s"], btm), min(b["n"], top)
                if e <= w:
                    continue
                win = from_bounds(w, s, e, n, src.transform)
                h, wd = round((n - s) / b["pic"]), round((e - w) / b["pic"])
                a = src.read(1, window=win, out_shape=(h, wd), resampling=Resampling.average if step > 1 else Resampling.nearest).astype(np.float32)
                r0, c0 = round((b["n"] - n) / b["pic"]), round((w - b["w"]) / b["pic"])
                tgt = rgb[r0:r0 + h, c0:c0 + wd, i]
                tgt[...] = np.where((tgt == 0) & (a > 0), a, tgt)
    return rgb


def cos_incidence(h, cell):
    gy, gx = np.gradient(h.astype(np.float64), cell)           # rows run north to south: gy is d/d(south)
    nxv, nyv, nzv = -gx, gy, np.ones_like(gx)                   # east, north, up
    norm = np.sqrt(nxv ** 2 + nyv ** 2 + 1)
    az, el = math.radians(SUN_AZ), math.radians(SUN_EL)
    s = (math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))
    return ((nxv * s[0] + nyv * s[1] + nzv * s[2]) / norm).astype(np.float32)


for name, b in BOXES.items():
    h = dem(b)
    np.save(OUT / f"{name}_dem.npy", h)
    raw = bands(b)
    off = 1000.0 if np.percentile(raw[raw > 0], 1) > 900 else 0.0
    refl = np.clip((raw - off) / 10000.0, 0, 1.3)
    ci = cos_incidence(h, b["dem"])
    ci = ndimage.zoom(ci, (refl.shape[0] / ci.shape[0], refl.shape[1] / ci.shape[1]), order=1)
    gain = (math.sin(math.radians(SUN_EL)) / np.clip(ci, 0.22, None)) ** K
    alb = refl * np.clip(gain, 0.6, 1.9)[..., None]
    lum = alb.mean(axis=2, keepdims=True)
    alb = np.clip(lum + (alb - lum) * 1.25, 0, None)            # a little more colour
    alb = np.where(alb > 0.7, 0.7 + (alb - 0.7) * 0.45, alb)    # shoulder: snow keeps its modelling
    alb = np.clip(alb, 0, 0.93)
    srgb = np.where(alb <= 0.0031308, alb * 12.92, 1.055 * np.power(alb, 1 / 2.4) - 0.055)
    Image.fromarray((srgb * 255 + 0.5).astype(np.uint8)).save(OUT / f"{name}_ground.jpg", quality=94, subsampling=0)
    np.save(OUT / f"{name}_box.npy", np.array([b["w"], b["e"], b["s"], b["n"], b["dem"]], np.float64))
    print(name, "dem", h.shape, f"{h.min():.0f}..{h.max():.0f} m", "| picture", refl.shape[:2], "offset", off,
          "| empty px", int((raw.sum(axis=2) == 0).sum()), "| median albedo", np.round(np.median(alb, axis=(0, 1)), 3))
