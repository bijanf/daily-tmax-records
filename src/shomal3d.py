"""The Caspian rain reel in daylight 3D (shomal_fa, «یک کوه، دو دنیا»): the terrains, masks, lines and paths the page
src/shomal_page/ draws, and its film.json. The owner asked on 26 Nov 2026 for "a 3D high quality like BBC documentation on
the rain system in Gilan and Mazandaran ... sea breeze, wind and topographical uplifting of the warm and humid air and
condensation and rain ... also showing the line between the green tree area and the almost desert area".

    region   the south Caspian from Astara to Gorgan and the plateau to Tehran and Semnan: GMT @earth_relief_15s (SRTM15+,
             about 450 m), EOX Sentinel-2 cloudless 2016 at about 120 m
    chalus   the Chalus road from Nowshahr over Kandovan to Tehran (the cutaway): @earth_relief_03s (SRTM, about 90 m),
             EOX at about 25 m

Heights are taken above the Caspian's surface (CASPIAN m), not clamped at the ocean's level: the coastal plain lies below
ocean level. Water is GSHHG's (full resolution, by GMT) at each picture's own pixels; the sea's colour is smoothed there
(the EOX mosaic has seams on open water). Each terrain also carries one RGBA picture of effects (fx.png):
    R  water (1) or land (0)
    G  the cloud belt: from just off the coast to the forest's upper edge, feathered (where the page may draw cloud)
    B  the rain belt: the coastal plain and the forest belt evenly, thinning above the forest, none past the crest
       (the stations: the coast is the wettest; Siahbisheh and Kiasar on the upper slope are drier; Tehran, Qazvin and
       Semnan behind the mountains get a fifth to a tenth of the coast's)
    A  the forest: tree cover (ESA WorldCover 2021, class 10) as a fraction, smoothed

    python -I src/shomal3d.py      # outputs/onebit/shomal: the terrains and film.json
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "shomal"
BUILD = ROOT / "outputs" / "onebit" / "shomal"
CASPIAN = -28.0                                     # m, the sea's surface (about -28 in 2016, the pictures' year)
TERRAINS = dict(
    region=dict(dem="dem_15s.nc", pic="s2_region.jpg", box=(48.3, 34.8, 56.8, 39.0), step=1, deg_px=0.0011),
    chalus=dict(dem="dem_chalus_03s.nc", pic="s2_chalus.jpg", box=(50.85, 35.55, 51.95, 36.85), step=2, deg_px=0.00025),
)


def relief(path: Path):
    import xarray as xr
    z = xr.open_dataset(path)["z"]
    lat, lon, h = z["lat"].values, z["lon"].values, z.values.astype(np.float64)
    if lat[0] < lat[-1]:
        lat, h = lat[::-1], h[::-1]
    return h, lat, lon


def water_mask(box, w: int, h: int, name: str) -> np.ndarray:
    """GSHHG water (1) at the centres of a w x h picture over box, by GMT (full-resolution shorelines; lakes count as
    water, the Caspian is one)."""
    W, S, E, N = box
    out = DATA / "terrain" / f"water_{name}_{w}x{h}.nc"
    if not out.exists():
        subprocess.run(["gmt", "grdlandmask", f"-R{W}/{E}/{S}/{N}", f"-I{w}+n/{h}+n", "-r", "-Df", "-N1/0/1/0/1",
                        f"-G{out}"], check=True)
    import xarray as xr
    m = xr.open_dataset(out)["z"]
    v = m.values
    if m["lat"].values[0] < m["lat"].values[-1]:
        v = v[::-1]
    assert v.shape == (h, w), (v.shape, (h, w))
    return v > 0.5


def sample(h, lat, lon, box, w: int, hgt: int, order: int = 1) -> np.ndarray:
    """A lat/lon grid (rows north to south) sampled at the centres of a w x hgt picture over box."""
    from scipy import ndimage
    W, S, E, N = box
    yy = (N - (np.arange(hgt) + 0.5) * (N - S) / hgt - lat[0]) / (lat[1] - lat[0])
    xx = (W + (np.arange(w) + 0.5) * (E - W) / w - lon[0]) / (lon[1] - lon[0])
    return ndimage.map_coordinates(h, np.meshgrid(yy, xx, indexing="ij"), order=order, mode="nearest")


def sea_colour(im: np.ndarray, water: np.ndarray, px_km: float) -> np.ndarray:
    """The picture with open water smoothed (normalised convolution over water only, about 6 km), kept as it is within
    about 1.5 km of the shore so the turquoise shallows stay."""
    from scipy import ndimage
    sig = 6.0 / px_km
    wf = water.astype(np.float64)
    num = np.stack([ndimage.gaussian_filter(im[..., c] * wf, sig) for c in range(3)], -1)
    den = ndimage.gaussian_filter(wf, sig)[..., None]
    smooth = num / np.maximum(den, 1e-6)
    d = ndimage.distance_transform_edt(water) * px_km               # km from the shore, over water
    k = np.clip((d - 1.5) / 3.0, 0, 1)[..., None] * water[..., None]
    return im * (1 - k) + smooth * k


def hillshade(z: np.ndarray, box, w: int, hgt: int, shade_x: float = 6.0, sun=(225.0, 35.0)) -> np.ndarray:
    """A factor for the picture's light and shade from the relief (sun from the south-west, as the other 3D reels)."""
    from scipy import ndimage
    W, S, E, N = box
    dy = (N - S) / hgt * 110574.0
    dx = (E - W) / w * 111320.0 * math.cos(math.radians((S + N) / 2))
    gy, gx = np.gradient(ndimage.gaussian_filter(z, 1.2), dy, dx)
    gx, gy = shade_x * gx, -shade_x * gy
    az, alt = math.radians(sun[0]), math.radians(sun[1])
    lx, ly, lz = math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)
    shade = np.clip((-gx * lx - gy * ly + lz) / np.sqrt(gx * gx + gy * gy + 1.0), 0, 1)
    flat = math.sin(alt)
    return np.clip(0.62 + 0.55 * (shade - flat) / (1 - flat), 0.45, 1.35)


def forest_fraction(box, w: int, hgt: int) -> np.ndarray:
    """Tree cover (WorldCover class 10) as a fraction at the centres of a w x hgt grid over box, from the 100-m classes."""
    from scipy import ndimage
    wc = np.load(DATA / "worldcover" / "worldcover_100m.npz")
    tree = (wc["cls"] == 10).astype(np.float32)
    f = sample(ndimage.uniform_filter(tree, 3), wc["lat"], wc["lon"], box, w, hgt)
    return np.clip(f, 0, 1)


def belts(water: np.ndarray, forest: np.ndarray, z: np.ndarray, box, w: int, hgt: int):
    """The cloud belt and the rain belt (0..1) on a w x hgt grid, and the forest's upper edge as lines of (column, row).

    The belt is the Caspian side's wet land: the forest body (smoothed tree cover above 0.2, the large connected parts:
    the Hyrcanian belt, not the parks of Tehran) together with the coastal plain (land under 100 m above the sea, within
    35 km of it and joined to it), closed over 3 km and with its holes filled. The cloud belt is the belt and 4 km of sea,
    feathered over 3 km; the rain belt is the belt and 10 km of sea, thinning to nothing over 5 km past the belt (the
    stations: the coast and the forest are wet, the upper slope drier, the far side dry). The forest's upper edge is the
    belt's outline wherever it is not the shore. Works whatever way the coast runs (Talesh runs north-south)."""
    from scipy import ndimage
    W, S, E, N = box
    px_km = (N - S) / hgt * 110.574
    land = ~water
    d_sea = ndimage.distance_transform_edt(land) * px_km            # km from the water, on land
    d_land = ndimage.distance_transform_edt(water) * px_km          # km from the land, on water
    fs = ndimage.gaussian_filter(forest, 1.5 / px_km)
    body, n = ndimage.label(fs > 0.2)
    if n:
        sizes = ndimage.sum(np.ones_like(fs), body, range(1, n + 1))
        body = np.isin(body, 1 + np.flatnonzero(sizes > 0.02 * sizes.max()))
    else:
        body = np.zeros_like(fs, bool)
    d_forest = ndimage.distance_transform_edt(~body) * px_km        # km from the forest body
    low = land & (z < 100.0) & (d_sea <= 35.0) & (d_forest <= 30.0)  # not the desert shore of Turkmenistan
    lab, m = ndimage.label(low)
    touch = np.unique(lab[(d_sea <= 1.5) & low])
    plain = np.isin(lab, touch[touch > 0])
    disk = int(round(3.0 / px_km))
    yy, xx = np.mgrid[-disk:disk + 1, -disk:disk + 1]
    st = (xx * xx + yy * yy) <= disk * disk
    belt = ndimage.binary_closing(body | plain, st) & land
    belt = ndimage.binary_fill_holes(belt | water) & land
    soft = ndimage.gaussian_filter(belt.astype(np.float64), 1.0 / px_km)
    out_km = ndimage.distance_transform_edt(~belt) * px_km           # km outside the belt
    sea_c = water & (d_land <= 4.0)
    sea_r = water & (d_land <= 10.0)
    cloud = np.clip(np.maximum(soft, ndimage.gaussian_filter(sea_c.astype(float), 3.0 / px_km) * 1.4), 0, 1) * np.clip(1 - out_km / 3.0, 0, 1)
    rain = np.maximum(np.where(belt, 1.0, np.clip(1 - out_km / 5.0, 0, 1)), np.clip(ndimage.gaussian_filter(sea_r.astype(float), 3.0 / px_km) * 1.4, 0, 1))
    rain = np.where(land | (d_land <= 12.0), rain, 0.0)
    # the upper edge: the belt's outline (smoothed over about 1 km), away from the shore and the box's sides
    import contourpy
    gen = contourpy.contour_generator(z=ndimage.gaussian_filter(belt.astype(np.float64), 1.0 / px_km))
    lines = []
    margin = 2.0 / px_km
    for L in gen.lines(0.5):
        c, r = L[:, 0], L[:, 1]
        ci, ri = np.clip(c.round().astype(int), 0, w - 1), np.clip(r.round().astype(int), 0, hgt - 1)
        ok = (d_sea[ri, ci] > 2.0) & (c > margin) & (c < w - 1 - margin) & (r > margin) & (r < hgt - 1 - margin)
        # split where the outline meets the shore or the box
        idx = np.flatnonzero(ok)
        if not len(idx):
            continue
        runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
        for run in runs:
            seg = L[run]
            if len(seg) > 1 and np.hypot(*np.diff(seg, axis=0).T).sum() * px_km > 15.0:
                lines.append(seg)
    return cloud, rain, lines


def pack(name: str, spec: dict) -> dict:
    """heights.bin (float32, m above the Caspian, rows north to south), ground.jpg (EOX with relief light, smoothed sea),
    fx.png (water, cloud belt, rain belt, forest) and the forest's upper edge as a line of lon, lat."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    d = BUILD / name
    d.mkdir(parents=True, exist_ok=True)
    box, step = spec["box"], spec["step"]
    W, S, E, N = box
    h, lat, lon = relief(DATA / "terrain" / spec["dem"])
    z = np.maximum(h, CASPIAN) - CASPIAN
    g = z[::step, ::step].astype(np.float32)
    la, lo = lat[::step], lon[::step]
    (d / "heights.bin").write_bytes(g.tobytes())
    (d / "heights_full.bin").write_bytes(z.astype(np.float32).tobytes())       # for Blender, which lights the relief itself
    full = dict(file=f"{name}/heights_full.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(lat[0]), lat1=float(lat[-1]),
                lon0=float(lon[0]), lon1=float(lon[-1]))
    im = np.asarray(Image.open(DATA / "terrain" / spec["pic"]).convert("RGB"), np.float64)
    H, Wd = im.shape[:2]
    px_km = (N - S) / H * 110.574
    water = water_mask(box, Wd, H, name)
    zp = sample(z, lat, lon, box, Wd, H)
    zp[water] = 0.0
    im = sea_colour(im, water, px_km)
    Image.fromarray(np.clip(im, 0, 255).round().astype(np.uint8), "RGB").save(d / "ground_raw.jpg", quality=92)
    k = hillshade(zp, box, Wd, H)
    out = np.clip(im * np.where(water, 1.0, k)[..., None] * 1.05 + 5, 0, 255)
    Image.fromarray(out.round().astype(np.uint8), "RGB").save(d / "ground.jpg", quality=90)
    # the effects at a quarter of the picture's size
    fw, fh = Wd // 4, H // 4
    wat = water_mask(box, fw, fh, name)
    forest = forest_fraction(box, fw, fh)
    forest[wat] = 0
    zq = sample(z, lat, lon, box, fw, fh)
    cloud, rain, lines = belts(wat, forest, zq, box, fw, fh)
    fx = np.dstack([wat * 255, cloud * 255, rain * 255, forest * 255]).round().astype(np.uint8)
    Image.fromarray(fx, "RGBA").save(d / "fx.png", optimize=True)
    segs = [np.c_[W + (L[:, 0] + 0.5) * (E - W) / fw, N - (L[:, 1] + 0.5) * (N - S) / fh].astype(np.float32) for L in lines]
    (d / "forest_edge.bin").write_bytes(np.concatenate(segs).tobytes() if segs else b"")
    counts = [int(len(s)) for s in segs]
    return dict(box=list(box), caspian=CASPIAN, heights_full=full, ground_raw=dict(file=f"{name}/ground_raw.jpg", w=Wd, h=H),
                heights=dict(file=f"{name}/heights.bin", nx=int(g.shape[1]), ny=int(g.shape[0]), lat0=float(la[0]), lat1=float(la[-1]),
                             lon0=float(lo[0]), lon1=float(lo[-1]), max_m=float(g.max())),
                ground=dict(file=f"{name}/ground.jpg", w=Wd, h=H), fx=dict(file=f"{name}/fx.png", w=fw, h=fh),
                edge=dict(file=f"{name}/forest_edge.bin", counts=counts, n=int(sum(counts))))


def film() -> dict:
    BUILD.mkdir(parents=True, exist_ok=True)
    ter = {k: pack(k, s) for k, s in TERRAINS.items()}
    out = dict(size=[1080, 1920], fps=30, terrains=ter, end=6.0)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> None:
    f = film()
    for k, t in f["terrains"].items():
        H = t["heights"]
        print(f"{k:7s} heights {H['nx']} x {H['ny']}, highest {H['max_m']:.0f} m above the Caspian; ground {t['ground']['w']} x "
              f"{t['ground']['h']}; fx {t['fx']['w']} x {t['fx']['h']}; forest edge {t['edge']['n']} points")


if __name__ == "__main__":
    main()
