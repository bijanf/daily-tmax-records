"""HIRMAND (hirmand_fa, «آبِ هیرمند کجا می‌رود؟»): the open water of the lower Helmand's water bodies, every clear Landsat 8/9
pass of 2013-2026 (Collection 2 Level-2, Microsoft Planetary Computer, keyless; the helpers of get_urmia.py), per body
(an overpass = the rows of one path and date, mosaicked: Gowd-e Zereh lies across two rows):

    gowd       Gowd-e Zereh (Afghanistan), the terminal depression: JRC extent piece centred 29.85 N 61.89 E
    chahnimeh  Iran's Chah-nimeh reservoirs near Zabol: the JRC pieces about 30.77-30.82 N, 61.56-61.70 E
    kamalkhan  Kamal Khan's reservoir (the dam at 30.322 N 61.873 E; the box 61.74-62.02 E, 30.22-30.36 N, filled from 2021)
The Hamoun's late-spring series is the reviewed one of the Hamoun reels (data/hamoun/area_spring.csv).

A body's footprint: JRC Global Surface Water's extent of any water 1984-2021 (Pekel et al. 2016) on ~30 m, the piece(s)
named above, grown by 300 m (a reservoir filled after 2021 may reach past the 1984-2021 extent). Per overpass: the
footprint's clear share (QA bits 1-4 off) must be >= 0.9; open water = MNDWI > 0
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
    # the two basins apart (pictures of 1 Dec 2026): the west one at the Shela's mouth (water in summer 2025), the east one
    # at the end of Alcis's canal (the April 2024 fill); split at 61.80 E
    gowd_west=((61.25, 29.60, 61.80, 30.05), [(29.800, 61.450), (29.780, 61.520)]),
    gowd_east=((61.80, 29.65, 62.56, 30.15), [(29.920, 62.250), (29.870, 62.100)]),
    chahnimeh=((61.50, 30.72, 61.76, 30.87), [(30.780, 61.567), (30.819, 61.702), (30.777, 61.659), (30.766, 61.696)]),
    # the dam at 30.322 N 61.873 E (OpenStreetMap; feas_hirmand/literature.md), the reservoir's two basins about
    # 30.25-30.33 N, 61.77-61.99 E (Alcis 2022 polygons); filled from 2021, so not in JRC's 1984-2021 extent: the
    # footprint is the whole box (desert around; the Helmand's channel inside it counts too)
    kamalkhan=((61.74, 30.22, 62.02, 30.36), "box"),
    # validation only: the whole Hamoun on path 157, against the reviewed spring series (data/hamoun/area_spring.csv)
    hamoun=((60.90, 30.40, 62.15, 31.66), [(31.413, 61.784), (30.859, 61.236)]),     # Puzak, Hirmand (the centroid is land)
    # the routes (advisor, 1 Dec 2026): 1-km strips along Alcis's lines (feas_hirmand/src/alcis; StoryMap 2022), their ends
    # in the reservoir and the basin left out: is the corridor wet before a fill?
    canal=((61.75, 29.95, 62.10, 30.27), ("line", "New_Canal_System.geojson", 0)),
    shela=((60.95, 29.86, 61.60, 30.66), ("line", "Previous_Filling_System.geojson", 0)),
)
ALCIS = Path.home() / "Documents/instagram_research/feasibility/feas_hirmand/src/alcis"
PATHS = {"hamoun": {"157"}}
YEARS = range(2013, 2027)
if "--years" in sys.argv:                              # e.g. --years 2024 2026 (validation runs)
    YEARS = [int(x) for x in sys.argv[sys.argv.index("--years") + 1:]]
    sys.argv = sys.argv[:sys.argv.index("--years")]
PAIRED = {"gowd", "gowd_west", "gowd_east"}                                    # bodies wider than one path: two paths' overpasses <= 8 days apart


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
    if seeds == "box":
        return np.ones((ny, nx), bool), T, (ny, nx)
    if isinstance(seeds, tuple) and seeds[0] == "line":
        import json
        g = json.load(open(ALCIS / seeds[1]))["features"][seeds[2]]["geometry"]["coordinates"]
        pts = np.array(g, float)
        line = np.zeros((ny, nx), bool)
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):           # dense samples along each segment
            n = int(max(abs(x1 - x0), abs(y1 - y0)) / (G / 3)) + 2
            xs, ys = np.linspace(x0, x1, n), np.linspace(y0, y1, n)
            ii, jj = ((xs - W) / G).astype(int), ((N - ys) / G).astype(int)
            ok = (ii >= 0) & (ii < nx) & (jj >= 0) & (jj < ny)
            line[jj[ok], ii[ok]] = True
        return ndimage.binary_dilation(line, iterations=17), T, (ny, nx)          # ~500 m each side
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


def read_scene(feat, box, T, shape):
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
            with np.errstate(all="ignore"):               # the Hamoun reels' WATERLIKE (get_hamoun.py): water QA calls cloud
                waterlike = (r["swir16"] < 0.10) & ((r["green"] - r["swir16"]) / (r["green"] + r["swir16"]) > 0.3)
            clear |= ((qi & 1) == 0) & waterlike
            return clear, r
        except Exception as ex:                       # network hiccups
            err = repr(ex)[:160]
            time.sleep(6 * (attempt + 1))
    print("  failed", feat["id"], err, flush=True)
    return None


def measure(group, box, T, shape, fp) -> dict | None:
    """One overpass: its rows (same path, same date) mosaicked (the first row with a clear pixel wins), then the
    footprint's clear share and its open water."""
    W, S, E, N = box
    clear = np.zeros(shape, bool)
    r = {k: np.full(shape, np.nan, np.float32) for k in ("green", "nir08", "swir16")}
    for feat in group:
        got = read_scene(feat, box, T, shape)
        if got is None:
            continue
        c, rr = got
        take = c & ~clear
        for k in r:
            r[k][take] = rr[k][take]
        clear |= c
    ids = "+".join(f["id"] for f in group)
    share = float(clear[fp].mean())
    out = dict(id=ids, date=group[0]["properties"]["datetime"][:10], clear=round(share, 3))
    if share < 0.9:
        return out
    with np.errstate(all="ignore"):
        mndwi = (r["green"] - r["swir16"]) / (r["green"] + r["swir16"])
    lat = N - (np.arange(shape[0]) + 0.5) * G
    px = (G * 110.574) * (G * 111.32 * np.cos(np.radians(lat)))[:, None] * np.ones((1, shape[1]))
    for k, cond in (("base", mndwi > 0), ("m", mndwi > -0.1), ("p", mndwi > 0.1), ("nir", (mndwi > 0) & (r["nir08"] < 0.15))):
        w = cond & clear & fp
        out["km2_" + k] = round(float((px * w).sum() / share), 2)          # scaled to the whole footprint
    return out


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
            if name in PATHS:
                feats = [f for f in feats if f["id"][10:13] in PATHS[name]]
            groups = {}
            for f in feats:                               # the rows of one overpass: same path, same date
                groups.setdefault((f["id"][10:13], f["properties"]["datetime"][:10]), []).append(f)
            if name in PAIRED:                            # Gowd-e Zereh: path 157 sees ~70 %, 156 ~60 %: each 157 overpass
                import datetime as dt                     # with the nearest 156 one within 8 days, 157 first
                d = lambda k: dt.date.fromisoformat(k[1])                                             # noqa: E731
                k156 = [k for k in groups if k[0] == "156"]
                paired = {}
                for k in groups:
                    if k[0] != "157" or not k156:
                        continue
                    near = min(k156, key=lambda j: abs((d(j) - d(k)).days))
                    if abs((d(near) - d(k)).days) <= 8:
                        paired[k] = groups[k] + groups[near]
                groups = paired
            with ThreadPoolExecutor(3) as ex:
                got = [g for g in ex.map(lambda gr: measure(gr, box, T, shape, fp), groups.values()) if g]
            ok = [g for g in got if "km2_base" in g]
            for g in got:
                rows.append(dict(body=name, **g))
            spring = [g["km2_base"] for g in ok if "05-01" <= g["date"][5:] <= "06-15"]
            print(f"  {y}: {len(feats)} scenes, {len(ok)} clear; late spring median "
                  f"{np.median(spring) if spring else float('nan'):.1f} km2 ({len(spring)}), year max {max([g['km2_base'] for g in ok], default=float('nan')):.1f}", flush=True)
    keys = ["body", "id", "date", "clear", "km2_base", "km2_m", "km2_p", "km2_nir"]
    old = []
    if (OUT / "passes.csv").exists():                 # keep the other bodies' rows when only some are run
        old = [r for r in csv.DictReader(open(OUT / "passes.csv")) if r["body"] not in names]
    rows = old + rows
    with open(OUT / "passes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})


if __name__ == "__main__":
    main()
