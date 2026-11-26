"""The rivers reel in 3D (rivers_fa, «آبِ رودهای ایران کجا می‌رود؟»): the packs src/rivers_blender.py renders. The owner
sent on 26 Nov 2026 a reel of Germany's rivers (ground coloured by the sea each basin drains to, river flow through a year)
and asked "Could we make something similar for Iran? In movie? Nicely?".

Units are km on a flat map (x east, y north; longitude scaled at 32.25 N), heights in metres in the packs.

    iran/heights.bin       SRTM15+ (GMT @earth_relief_30s) every second point (about 1.8 km), m above sea, water at 0
    iran/ground_<look>.jpg the ground picture: EOX Sentinel-2 cloudless 2016 (CC BY 4.0) inside Iran tinted by where its
                           water ends (HydroBASINS level 12 sinks, src/get_rivers.py), the neighbours faded, the seas
                           flat, every HydroRIVERS reach over 100 km2 of upstream area drawn in its destination's colour
    walls.npz              the reaches drawn as walls: points (lon, lat), the reach of each point, the destination of each
                           reach, and a height per reach (for the look stills: HydroRIVERS' long-term natural discharge,
                           WaterGAP 1971-2000; the film takes GloFAS v4's day by day)

    python -I src/rivers3d.py          # outputs/onebit/rivers
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "rivers"
BUILD = ROOT / "outputs" / "onebit" / "rivers"
BOX = (43.0, 24.0, 64.5, 40.5)                                  # W, S, E, N (src/get_rivers.py)
LON0, LAT0 = 53.75, 32.25                                        # the map's origin
KX, KY = 111.32 * math.cos(math.radians(LAT0)), 110.574          # km a degree
DEST = ["gulf", "caspian", "urmia", "central", "east", "karakum"]
# the destinations' colours: (daylight, dark)
COLOURS = dict(gulf=("#2F6E99", "#4F8FE0"), caspian=("#23897C", "#2EC4B0"), urmia=("#7B5EA7", "#B08AE8"),
               central=("#C98A12", "#E8A93A"), east=("#B5532F", "#E8714A"), karakum=("#6E7A2E", "#B9C15A"))
SHATT_KM2 = 500_000                                              # reaches below the Tigris and Euphrates' meeting


def rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float64)


def relief():
    import xarray as xr
    z = xr.open_dataset(DATA / "terrain" / "dem_30s.nc")["z"]
    lat, lon, h = z["lat"].values, z["lon"].values, z.values.astype(np.float64)
    if lat[0] < lat[-1]:
        lat, h = lat[::-1], h[::-1]
    return h, lat, lon


def water_mask(w: int, h: int) -> np.ndarray:
    """GSHHG water (lakes and the Caspian count) at the centres of a w x h picture over BOX, by GMT."""
    W, S, E, N = BOX
    out = DATA / "terrain" / f"water_{w}x{h}.nc"
    if not out.exists():
        subprocess.run(["gmt", "grdlandmask", f"-R{W}/{E}/{S}/{N}", f"-I{w}+n/{h}+n", "-r", "-Df", "-N1/0/1/0/1", f"-G{out}"],
                       check=True)
    import xarray as xr
    m = xr.open_dataset(out)["z"]
    v = m.values
    if m["lat"].values[0] < m["lat"].values[-1]:
        v = v[::-1]
    assert v.shape == (h, w), (v.shape, (h, w))
    return v > 0.5


def raster(geoms_values, w: int, h: int, fill: int = 0) -> np.ndarray:
    from rasterio import features
    from rasterio.transform import from_bounds
    W, S, E, N = BOX
    return features.rasterize(geoms_values, out_shape=(h, w), transform=from_bounds(W, S, E, N, w, h), fill=fill,
                              dtype="uint8", all_touched=False)


def heights() -> dict:
    d = BUILD / "iran"
    d.mkdir(parents=True, exist_ok=True)
    h, lat, lon = relief()
    z = np.maximum(h, 0.0)[::2, ::2].astype(np.float32)
    la, lo = lat[::2], lon[::2]
    (d / "heights.bin").write_bytes(z.tobytes())
    return dict(file="iran/heights.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(la[0]), lat1=float(la[-1]),
                lon0=float(lo[0]), lon1=float(lo[-1]), max_m=float(z.max()))


def ground() -> dict:
    """The two ground pictures (daylight and dark) at the EOX picture's pixels."""
    import geopandas as gpd
    from PIL import Image, ImageDraw
    from scipy import ndimage

    Image.MAX_IMAGE_PIXELS = None
    d = BUILD / "iran"
    pic = np.asarray(Image.open(DATA / "terrain" / "s2_iran.jpg").convert("RGB"), np.float64)
    H, Wd = pic.shape[:2]
    W, S, E, N = BOX
    water = water_mask(Wd, H)
    ne = gpd.read_file(ROOT / "data" / "khazar" / "ne" / "ne_10m_admin_0_countries.shp")
    iran = ne[ne["ADM0_A3"] == "IRN"].geometry.union_all()
    inside = raster([(iran, 1)], Wd, H).astype(bool) & ~water
    B = gpd.read_file(DATA / "hybas12_iran.gpkg")
    code = raster([(g, DEST.index(k) + 1) for g, k in zip(B.geometry, B["dest"])], Wd, H)
    # a unit's polygon can leave a pixel of Iran unclaimed along the border: give it the nearest unit's code
    miss = inside & (code == 0)
    if miss.any():
        idx = ndimage.distance_transform_edt(code == 0, return_distances=False, return_indices=True)
        code[miss] = code[idx[0][miss], idx[1][miss]]
    # the border, a soft line of about 1.2 km
    edge = inside ^ ndimage.binary_erosion(inside, iterations=3)
    R = gpd.read_file(DATA / "rivers_iran.gpkg")
    R = R[(R["UPLAND_SKM"] >= 100) & (R["UPLAND_SKM"] < SHATT_KM2)]
    grey = pic.mean(-1, keepdims=True)
    out = {}
    for look in ("day", "dark"):
        if look == "day":
            base = 0.50 * pic + 0.50 * grey                              # Sentinel-2, less colour
            base = 255 - 0.80 * (255 - base)                              # and a little lighter
            paper = rgb("#EFE7DA")
            outside = 0.28 * base + 0.72 * paper                          # the neighbours: faded towards paper
            sea = np.broadcast_to(rgb("#B9CFDD"), pic.shape)
            k_tint, line_dark = 0.55, 0.62
        else:
            base = 0.45 * pic + 0.55 * grey
            base = 0.62 * base
            outside = 0.10 * base + np.broadcast_to(rgb("#1B1F26"), pic.shape) * 0.90
            sea = np.broadcast_to(rgb("#10151C"), pic.shape)
            k_tint, line_dark = 0.58, 1.0
        img = np.where(water[..., None], sea, outside).copy()
        tint = np.zeros_like(pic)
        for i, k in enumerate(DEST):
            m = code == i + 1
            tint[m] = rgb(COLOURS[k][0 if look == "day" else 1])
        if look == "day":
            mixed = base * (1 - k_tint) + (base / 255.0) * tint * k_tint * 1.15   # tint as a glaze over the picture
        else:
            mixed = base * (1 - k_tint) + tint * k_tint * (0.35 + 0.65 * base / 255.0)
        img[inside] = mixed[inside]
        img[edge] = img[edge] * 0.55 + (rgb("#3A2E25") if look == "day" else rgb("#E9E2D6")) * 0.45
        im = Image.fromarray(np.clip(img, 0, 255).round().astype(np.uint8), "RGB")
        draw = ImageDraw.Draw(im)
        for g, k, up in zip(R.geometry, R["dest"], R["UPLAND_SKM"]):
            c = rgb(COLOURS[k][0 if look == "day" else 1])
            c = tuple(int(v) for v in np.clip(c * line_dark if look == "day" else 0.55 * c + 0.45 * 255, 0, 255))
            wpx = int(round(1 + 2.4 * min(1.0, math.log10(up / 100.0) / 3.0)))
            for part in getattr(g, "geoms", [g]):
                xy = [((x - W) / (E - W) * Wd, (N - y) / (N - S) * H) for x, y in part.coords]
                if len(xy) > 1:
                    draw.line(xy, fill=c, width=wpx, joint="curve")
        # lakes and seas over the lines (the reaches HydroSHEDS runs through Urmia, the Hamuns, the reservoirs)
        a = np.asarray(im, np.float64)
        a[water] = np.asarray(sea)[water] if np.ndim(sea) == 3 else sea
        im = Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), "RGB")
        im.save(d / f"ground_{look}.jpg", quality=92)
        out[look] = dict(file=f"iran/ground_{look}.jpg", w=Wd, h=H)
        print("saved", d / f"ground_{look}.jpg", flush=True)
    np.save(d / "dest_code.npy", code[::4, ::4])
    return out


def walls() -> dict:
    """The reaches drawn as walls: every reach with a natural mean flow of at least 1 m3/s or 1,000 km2 upstream."""
    import geopandas as gpd
    R = gpd.read_file(DATA / "rivers_iran.gpkg")
    R = R[((R["DIS_AV_CMS"] >= 1.0) | (R["UPLAND_SKM"] >= 1000)) & (R["UPLAND_SKM"] < SHATT_KM2)].reset_index(drop=True)
    pts, rid = [], []
    for i, g in enumerate(R.geometry):
        for part in getattr(g, "geoms", [g]):
            c = np.asarray(part.coords)[:, :2]
            if len(c) > 1:
                pts.append(c)
                rid.append(np.full(len(c), i))
    P = np.concatenate(pts).astype(np.float32)
    I = np.concatenate(rid).astype(np.int32)
    # a new piece starts where the reach changes or a multi-part reach jumps
    start = np.r_[True, (I[1:] != I[:-1])]
    k = 0
    for c in pts:
        start[k] = True
        k += len(c)
    np.savez_compressed(BUILD / "walls.npz", lonlat=P, reach=I, start=start, hyriv=R["HYRIV_ID"].values.astype(np.int64),
                        dest=np.array([DEST.index(x) for x in R["dest"]], np.int8),
                        q_nat=R["DIS_AV_CMS"].values.astype(np.float32), upland=R["UPLAND_SKM"].values.astype(np.float32))
    print("walls:", len(R), "reaches,", len(P), "points")
    return dict(file="walls.npz", reaches=int(len(R)), points=int(len(P)))


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    pack = dict(box=list(BOX), origin=[LON0, LAT0], km_deg=[KX, KY], dest=DEST,
                colours={k: list(v) for k, v in COLOURS.items()}, heights=heights(), ground=ground(), walls=walls())
    (BUILD / "packs.json").write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding="utf-8")
    print("saved", BUILD / "packs.json")


if __name__ == "__main__":
    main()
