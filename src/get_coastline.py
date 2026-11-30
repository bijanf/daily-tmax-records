"""CASPIAN COAST THEN AND NOW (coastline_fa, 1374 vs 1405): where Iran's coast gained land as the sea fell about 2.5 m from
its 1374 peak (src/coastline_level.py). Every late-summer (1 Aug - 30 Sep) Landsat Collection 2 Level-2 pass of 1995
(Landsat 5, the year of the peak), 2025 and 2026 (Landsat 8/9; 2026 = 1405) over seven segments of the coast, read keylessly
from Microsoft's Planetary Computer (the helpers of get_urmia.py / get_gorgan.py), on one 0.0003-degree grid per segment.

Per pass: clear pixels (QA bits 1-4 off); wet = MNDWI > t and NIR < 0.10 (the Gorgan Bay reel's rule), t = 0 (base),
-0.1 and +0.1 (the variants). Per year and rule, a pixel is water when its wet share of clear passes (>= 2 needed) is
    half    >= 1/2 (base)        strict  > 1/2        all     every clear pass wet
(1995 has 3-7 passes against 4-10 later, so a lenient rule would favour 1995: the range over the rules is reported.)

The SEA is the water connected to the open Caspian: the water mask opened by a disk of 5 pixels (~150 m, breaking port and
lagoon channels), its components touching the segment's seaward edge, grown back by 5 pixels inside the water. Per
segment, against 1995:
    gained      sea in 1995, no water of any kind later (km2)
    cut off     sea in 1995, water later but no longer sea (lagoons such as Gomishan's; km2, reported apart)
    shift       per transect (rows for a north-south coast, columns for an east-west one) the sea's first edge from the
                seaward side, 1995 minus later, in km (east-west pixels ~26.6 m, north-south ~33.2 m); median and 90th
                percentile over transects where both years are known
    coverage    the share of pixels within ~1 km of the later sea edge with >= 2 clear passes in both years
Iran's side only: the Atrek border meets the sea at about 37.34 N, the Astara river at about 38.44 N.

    python -I src/get_coastline.py              # data/coastline/<seg>_<year>.npz (cached), summary.csv
    python -I src/get_coastline.py gomishan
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
OUT = ROOT / "data" / "coastline"
WGS = CRS.from_epsg(4326)
G = 0.0003
SCALE, OFFSET = 0.0000275, -0.2
# segment: (W, S, E, N), allowed WRS-2 path/rows, the seaward edge
SEGMENTS = dict(
    astara=((48.80, 38.15, 49.05, 38.50), ("166033",), "east"),
    anzali=((49.15, 37.33, 49.75, 37.62), ("166034",), "north"),
    sefidrud=((49.75, 37.18, 50.30, 37.50), ("166034", "165034"), "north"),
    ramsar=((50.45, 36.60, 51.80, 37.00), ("165034",), "north"),
    babolsar=((52.20, 36.62, 53.10, 36.95), ("164034",), "north"),
    miankaleh=((53.25, 36.75, 54.05, 37.00), ("163034",), "north"),
    gomishan=((53.75, 36.95, 54.10, 37.55), ("163034", "163033"), "west"),
)
YEARS = {1995: ("LT05",), 2025: ("LC08", "LC09"), 2026: ("LC08", "LC09")}
NORTH_LIMIT = dict(gomishan=37.335, astara=38.435)
THRESH = dict(base=0.0, m=-0.1, p=0.1)
R_OPEN = 5


def search(box, year: int, pathrows, sensors) -> list:
    body = {"collections": ["landsat-c2-l2"], "bbox": list(box), "limit": 500,
            "datetime": f"{year}-08-01T00:00:00Z/{year}-09-30T23:59:59Z"}
    feats = get(STAC, body).get("features", [])
    keep = [f for f in feats if any(f"_{pr}_" in f["id"] for pr in pathrows) and f["id"][:4] in sensors
            and (f["properties"].get("eo:cloud_cover") or 0) <= 70]
    return sorted(keep, key=lambda f: f["properties"]["datetime"])


def read(feat, box, T, shape) -> dict | None:
    a = feat["assets"]
    W, S, E, N = box
    err = ""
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
            with np.errstate(all="ignore"):
                mndwi = (r["green"] - r["swir16"]) / (r["green"] + r["swir16"])
            out = dict(clear=clear)
            for k, t in THRESH.items():
                out["wet_" + k] = clear & (mndwi > t) & (r["nir08"] < 0.10)
            return out
        except Exception as ex:                      # network hiccups
            err = repr(ex)[:160]
            time.sleep(6 * (attempt + 1))
    print("  failed", feat["id"], err, flush=True)
    return None


def fetch(seg: str) -> dict:
    box, prs, side = SEGMENTS[seg]
    W, S, E, N = box
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    res = {}
    for year, sensors in YEARS.items():
        f = OUT / f"{seg}_{year}.npz"
        if f.exists() and "seacheck" in np.load(f).files:
            res[year] = dict(np.load(f))
            continue
        feats = search(box, year, prs, sensors)
        with ThreadPoolExecutor(4) as ex:
            got = [g for g in ex.map(lambda ft: read(ft, box, T, (ny, nx)), feats) if g is not None]
        # a pass that does not see the open sea as water (glint, thin cloud the QA missed) is dropped: the seaward tenth of
        # the box must be wet in >= 90 % of its clear pixels (30 Nov: Ramsar's and Anzali's 2026 passes)
        k = max(1, (nx if side in ("west", "east") else ny) // 10)
        strip = dict(north=np.s_[:k, :], south=np.s_[-k:, :], west=np.s_[:, :k], east=np.s_[:, -k:])[side]
        keep = []
        for g in got:
            c = g["clear"][strip]
            share = g["wet_base"][strip][c].mean() if c.sum() > 100 else np.nan
            if np.isfinite(share) and share >= 0.9:
                keep.append(g)
        print(f"  {seg} {year}: {len(got) - len(keep)} of {len(got)} passes dropped (open sea not read as water)", flush=True)
        got = keep
        z = dict(nclear=np.sum([g["clear"] for g in got], axis=0).astype(np.int16) if got else np.zeros((ny, nx), np.int16),
                 passes=len(got), ids=np.array([ft["id"] for ft in feats]), seacheck=1)
        for k in THRESH:
            z["nwet_" + k] = np.sum([g["wet_" + k] for g in got], axis=0).astype(np.int16) if got else np.zeros((ny, nx), np.int16)
        np.savez_compressed(f, **z)
        res[year] = z
        print(f"  {seg} {year}: {len(feats)} passes found, {len(got)} read", flush=True)
    return res


def water(z: dict, rule: str, thr: str = "base") -> np.ndarray:
    n, w = z["nclear"], z["nwet_" + thr]
    ok = n >= 2
    if rule == "half":
        return ok & (2 * w >= n)
    if rule == "strict":
        return ok & (2 * w > n)
    return ok & (w == n)


def sea_of(wat: np.ndarray, side: str) -> np.ndarray:
    disk = ndimage.generate_binary_structure(2, 1)
    opened = ndimage.binary_opening(wat, structure=disk, iterations=R_OPEN)
    lab, _ = ndimage.label(opened)
    edge = dict(north=lab[0, :], south=lab[-1, :], west=lab[:, 0], east=lab[:, -1])[side]
    ids = np.unique(edge[edge > 0])
    seed = np.isin(lab, ids)
    return ndimage.binary_dilation(seed, structure=disk, iterations=R_OPEN) & wat


def shift_km(sea0: np.ndarray, sea1: np.ndarray, known: np.ndarray, side: str, lat_mid: float) -> np.ndarray:
    """Per transect, how far the sea's first edge (scanning in from the seaward side) moved back, km."""
    a, b, k = sea0, sea1, known
    if side == "east":
        a, b, k = a[:, ::-1], b[:, ::-1], k[:, ::-1]
    if side in ("north", "south"):
        a, b, k = a.T, b.T, k.T
        if side == "south":
            a, b, k = a[:, ::-1], b[:, ::-1], k[:, ::-1]
        px = G * 110.574
    else:
        px = G * 111.32 * np.cos(np.radians(lat_mid))
    out = []
    for i in range(a.shape[0]):
        if not (a[i, 0] and b[i, 0]):
            continue                                  # the transect must start in the sea in both years
        e0 = np.argmin(a[i]) if not a[i].all() else None
        e1 = np.argmin(b[i]) if not b[i].all() else None
        if e0 is None or e1 is None or not k[i, min(e0, e1):max(e0, e1) + 1].all():
            continue
        out.append((e0 - e1) * px)
    return np.array(out)


def analyse(seg: str, res: dict, later: int = 2026, rule: str = "half", thr: str = "base") -> dict:
    box, _, side = SEGMENTS[seg]
    W, S, E, N = box
    ny, nx = res[1995]["nclear"].shape
    lat2 = (N - (np.arange(ny) + 0.5) * G)[:, None] + 0 * np.arange(nx)[None, :]
    iran = lat2 <= NORTH_LIMIT.get(seg, 90.0)
    known = (res[1995]["nclear"] >= 2) & (res[later]["nclear"] >= 2)
    w0, w1 = water(res[1995], rule, thr), water(res[later], rule, thr)
    s0, s1 = sea_of(w0, side), sea_of(w1, side)
    px_km2 = (G * 110.574) * (G * 111.32 * np.cos(np.radians((S + N) / 2)))
    gained = s0 & ~w1 & known & iran
    lab, n = ndimage.label(gained)
    sizes = ndimage.sum(gained, lab, range(1, n + 1))
    gained = np.isin(lab, 1 + np.nonzero(sizes * px_km2 >= 0.05)[0])
    cut = s0 & w1 & ~s1 & known & iran
    near = ndimage.binary_dilation(s1 & ~ndimage.binary_erosion(s1), iterations=33) & iran      # ~1 km of the later edge
    sh = shift_km(s0 & iran, s1 & iran, known & iran, side, (S + N) / 2)
    return dict(segment=seg, later=later, rule=rule, thr=thr, passes_1995=int(res[1995]["passes"]),
                passes_later=int(res[later]["passes"]), gained_km2=round(float(gained.sum() * px_km2), 1),
                cutoff_km2=round(float(cut.sum() * px_km2), 1), shift_median_km=round(float(np.median(sh)), 2) if len(sh) else None,
                shift_p90_km=round(float(np.percentile(sh, 90)), 2) if len(sh) else None, transects=len(sh),
                coverage_near_edge=round(float(known[near].mean()), 2) if near.any() else None)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    segs = sys.argv[1:] or list(SEGMENTS)
    rows = []
    for s in segs:
        print("==", s, flush=True)
        res = fetch(s)
        for later in (2026, 2025):
            for rule, thr in (("half", "base"), ("strict", "base"), ("all", "base"), ("half", "m"), ("half", "p")):
                if later == 2025 and (rule, thr) != ("half", "base"):
                    continue
                r = analyse(s, res, later, rule, thr)
                print("  ", r, flush=True)
                rows.append(r)
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
