"""Real terrain for the 3D reels (the look of the Alborz ice reel, the owner's reference of 24 Nov 2026): the pieces a
three.js page needs to draw a box of the Earth in daylight, all in plain files.

    heights   a relief grid (GMT @earth_relief_*), metres, sea at 0, rows north to south, as float32 (heights.bin)
    ground    the box's satellite picture (EOX Sentinel-2 cloudless 2016, CC BY 4.0) with a hillshade of the relief
              baked in (sun from the south-west): the page needs no lights
    drape     any field on a lon/lat grid as an RGBA picture over the same box: a one-hue ramp, light to dark, and an
              opacity that grows with the value (the dataviz rule: sequential = one hue)

Each piece records its box, so the page places them with the same numbers.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np


def relief(path: Path):
    """(heights in m, lat north to south, lon) from a GMT grid file."""
    import xarray as xr
    ds = xr.open_dataset(path)
    z = ds["z"]
    lat, lon = z["lat"].values, z["lon"].values
    h = z.values.astype(np.float64)
    if lat[0] < lat[-1]:
        lat, h = lat[::-1], h[::-1]
    return h, lat, lon


def heights(h, lat, lon, out: Path, step: int = 1) -> dict:
    g = np.maximum(h[::step, ::step], 0.0).astype(np.float32)
    out.write_bytes(g.tobytes())
    return dict(file=out.name, nx=int(g.shape[1]), ny=int(g.shape[0]), lat0=float(lat[::step][0]), lat1=float(lat[::step][-1]),
                lon0=float(lon[::step][0]), lon1=float(lon[::step][-1]), max_m=float(g.max()))


def ground(h, lat, lon, picture: Path, box, out: Path, shade_x: float = 6.0, sun=(225.0, 35.0)) -> dict:
    """The satellite picture of box (W, S, E, N) with the relief's light and shade baked in over land."""
    from PIL import Image
    from scipy import ndimage
    im = np.asarray(Image.open(picture).convert("RGB"), np.float64)
    H, W = im.shape[:2]
    W0, S0, E0, N0 = box
    yy = (N0 - (np.arange(H) + 0.5) * (N0 - S0) / H - lat[0]) / (lat[1] - lat[0])
    xx = (W0 + (np.arange(W) + 0.5) * (E0 - W0) / W - lon[0]) / (lon[1] - lon[0])
    z = ndimage.map_coordinates(np.maximum(h, 0), np.meshgrid(yy, xx, indexing="ij"), order=1, mode="nearest")
    dy = (N0 - S0) / H * 110574.0
    dx = (E0 - W0) / W * 111320.0 * math.cos(math.radians((S0 + N0) / 2))
    gy, gx = np.gradient(ndimage.gaussian_filter(z, 1.2), dy, dx)
    gx, gy = shade_x * gx, -shade_x * gy
    az, alt = math.radians(sun[0]), math.radians(sun[1])
    lx, ly, lz = math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)
    shade = np.clip((-gx * lx - gy * ly + lz) / np.sqrt(gx * gx + gy * gy + 1.0), 0, 1)
    flat = math.sin(alt)
    k = np.clip(0.62 + 0.55 * (shade - flat) / (1 - flat), 0.45, 1.35)
    out_im = np.clip(im * np.where(z > 0.5, k, 1.0)[..., None] * 1.06 + 6, 0, 255)
    Image.fromarray(out_im.round().astype(np.uint8), "RGB").save(out, quality=90)
    return dict(file=out.name, w=W, h=H, box=list(box))


def ramp_colour(u, ramp):
    xs = np.array([r[0] for r in ramp]); cs = np.array([r[1] for r in ramp], float)
    return np.stack([np.interp(u, xs, cs[:, i]) for i in range(3)], -1)


def drape(field, lat, lon, box, out: Path, pxd: float, ramp, lo: float, hi: float, alpha=(0.0, 0.8, 1.7), log: bool = False,
          start: float | None = None, blur: float = 1.2) -> dict:
    """field (lat, lon; nan = no value) as an RGBA picture over box at pxd pixels a degree. u runs 0..1 from lo to hi
    (log if asked); the opacity is a0 + a1 * u ** a2, zero below `start` and where there is no value."""
    from PIL import Image
    from scipy import ndimage
    lat = np.asarray(lat, float); lon = np.asarray(lon, float); f = np.asarray(field, float)
    if lat[0] < lat[-1]:
        lat, f = lat[::-1], f[::-1]
    W0, S0, E0, N0 = box
    w, hgt = round((E0 - W0) * pxd), round((N0 - S0) * pxd)
    la = N0 - (np.arange(hgt) + 0.5) / pxd
    lo_ = W0 + (np.arange(w) + 0.5) / pxd
    fy = (la - lat[0]) / (lat[1] - lat[0]); fx = (lo_ - lon[0]) / (lon[1] - lon[0])
    ok = np.isfinite(f)
    g = np.log(np.maximum(f, 1e-6)) if log else f
    num = ndimage.map_coordinates(np.where(ok, g, 0.0), np.meshgrid(fy, fx, indexing="ij"), order=1, mode="constant", cval=0.0)
    den = ndimage.map_coordinates(ok.astype(float), np.meshgrid(fy, fx, indexing="ij"), order=1, mode="constant", cval=0.0)
    v = num / np.maximum(den, 1e-6)
    v = np.exp(v) if log else v
    u = np.clip((np.log(v / lo) / math.log(hi / lo)) if log else (v - lo) / (hi - lo), 0, 1)
    a0, a1, a2 = alpha
    a = a0 + a1 * u ** a2
    if start is not None:
        a = np.where(v > start, a, 0.0)
    a *= np.clip((den - 0.25) / 0.6, 0, 1)
    if blur:
        a = ndimage.gaussian_filter(a, blur)
    img = np.dstack([ramp_colour(u, ramp), 255 * np.clip(a, 0, 1)]).round().astype(np.uint8)
    Image.fromarray(img, "RGBA").save(out, optimize=True)
    return dict(file=out.name, box=list(box), w=w, h=hgt)
