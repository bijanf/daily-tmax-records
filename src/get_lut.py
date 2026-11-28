"""THE LUT'S HOT GROUND (lut_fa, «گرم‌ترین نقطه‌ی زمین واقعاً در ایران است؟»): one clear summer Landsat 8/9 pass over the
western Lut (Gandom Beryan's black lava plateau, about 70 km north of Shahdad, and the yardangs, the kaluts, east of Shahdad)
in true colour and in surface temperature, on one 30 m grid, with the Copernicus GLO-30 heights.

Surface temperature: Landsat Collection 2 Level-2 ST band (lwir11), Kelvin = DN x 0.00341802 + 149.0 (the STAC item's own
scale and offset); the pass is a morning one (about 10:30 local), so the film says the date and the hour. The published
records (MODIS, 70.7 and 80.8 C) are NASA's and Zhao et al.'s, never ours. A second method for the picture's numbers: MODIS
Terra MOD11A1 LST_Day_1km of the same morning (src/get_lut.py --modis <date>).

    python -I src/get_lut.py --list 2021 2025                # clear July-August passes over the square, with their ST
    python -I src/get_lut.py --pass 2023-07-16               # data/lut/{tc_<date>.jpg, st_<date>.npy, dem.npy, grid.json}
    python -I src/get_lut.py --modis 2023-07-16              # data/lut/modis_<date>.npy on the same grid (1 km, nearest)
"""
from __future__ import annotations

import argparse
import json
import urllib.parse
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageFilter
from rasterio.env import Env
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling

sys.path.insert(0, str(Path(__file__).resolve().parent))
import get_alborzice as g  # noqa: E402  (search, sign, site_grid, dem_on_grid, read_win, ENVOPT)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "lut"
SITE = dict(lon=57.90, lat=30.80, half_m=55000.0, epsg=32640)       # UTM 40N
STRETCH = (0.02, 0.45)


def items(date0: str, date1: str) -> list:
    its = g.search("landsat-c2-l2", date0, date1, lon=SITE["lon"], lat=SITE["lat"])
    return [it for it in its if it["properties"].get("platform") in ("landsat-8", "landsat-9")
            and it["properties"].get("landsat:collection_category") == "T1"]


def overpass(date: str) -> list:
    """Every Tier 1 scene of that date on the path that covers the square's centre (rows mosaicked)."""
    its = items(date, date)
    if not its:
        raise SystemExit(f"no Landsat 8/9 scene on {date}")
    path = its[0]["properties"]["landsat:wrs_path"]
    w = 0.7
    box = g.search("landsat-c2-l2", date, date, bbox=[SITE["lon"] - w, SITE["lat"] - w, SITE["lon"] + w, SITE["lat"] + w])
    return sorted((it for it in box if it["properties"].get("landsat:wrs_path") == path
                   and it["properties"].get("landsat:collection_category") == "T1"), key=lambda it: it["id"])


def fetch(date: str) -> None:
    tr, shape = g.site_grid(SITE)
    crs = g.site_crs(SITE)
    DATA.mkdir(parents=True, exist_ok=True)
    if not (DATA / "dem.npy").exists():
        np.save(DATA / "dem.npy", g.dem_on_grid(SITE, tr, shape))
        (DATA / "grid.json").write_text(json.dumps(dict(crs=f"EPSG:{SITE['epsg']}", x0=tr.c, y1=tr.f, res=30.0, n=shape[0],
                                                         lon=SITE["lon"], lat=SITE["lat"])))
    bands = None
    its = overpass(date)
    with Env(**g.ENVOPT):
        for it in its:
            a = it["assets"]
            b = [g.read_win(g.sign("landsat-c2-l2", a[k]["href"]), tr, shape, crs) for k in ("red", "green", "blue", "lwir11", "qa_pixel")]
            if bands is None:
                bands = b
            else:
                fill = bands[1] == 0
                bands = [np.where(fill, y, x) for x, y in zip(bands, b)]
    r, gr, bl = (x.astype(np.float32) * 2.75e-5 - 0.2 for x in bands[:3])
    valid = (bands[1] > 0) & (bands[3] > 0)
    cloud = (((bands[4] >> 3) & 1) == 1) | (((bands[4] >> 1) & 1) == 1)
    st = np.where(valid & ~cloud, bands[3].astype(np.float32) * 0.00341802 + 149.0 - 273.15, np.nan).astype(np.float32)
    np.save(DATA / f"st_{date}.npy", st)
    rgb = np.stack([np.clip((x - STRETCH[0]) / (STRETCH[1] - STRETCH[0]), 0, 1) ** 0.85 for x in (r, gr, bl)], -1)
    rgb[~valid] = 0
    im = Image.fromarray((rgb * 255).astype(np.uint8))
    im.save(DATA / f"tc_{date}.jpg", quality=93)
    im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=60, threshold=2)).save(DATA / f"tcs_{date}.jpg", quality=93)
    p = it["properties"]
    q = np.nanpercentile(st, [1, 50, 99, 99.9])
    print(f"{date}: {len(its)} scenes ({', '.join(x['id'] for x in its)}), valid {valid.mean():.3f}, cloud {cloud[valid].mean():.4f}; "
          f"ST C p1 {q[0]:.1f}, median {q[1]:.1f}, p99 {q[2]:.1f}, p99.9 {q[3]:.1f}, max {np.nanmax(st):.1f}; "
          f"time {p['datetime']}", flush=True)


def listing(y0: int, y1: int) -> None:
    for y in range(y0, y1 + 1):
        for it in sorted(items(f"{y}-06-20", f"{y}-08-31"), key=lambda it: it["properties"]["datetime"]):
            p = it["properties"]
            if float(p.get("eo:cloud_cover", 100)) < 2:
                print(y, p["datetime"][:16], p["platform"], p["landsat:wrs_path"], p["landsat:wrs_row"], p.get("eo:cloud_cover"),
                      round(p.get("view:sun_elevation", 0), 1))


def modis(date: str) -> None:
    """MODIS Terra LST of the same morning on the Landsat grid (nearest; 1 km cells), Celsius, QC-good only."""
    tr, shape = g.site_grid(SITE)
    crs = g.site_crs(SITE)
    its = [it for it in g.search("modis-11A1-061", date, date, lon=SITE["lon"], lat=SITE["lat"]) if it["id"].startswith("MOD11A1")]
    if not its:
        raise SystemExit(f"no MOD11A1 on {date}")
    a = its[0]["assets"]
    with Env(**g.ENVOPT):
        out = []
        for k in ("LST_Day_1km", "QC_Day", "Day_view_time"):
            # per-file signing (the collection token gave HTTP 403 for the MODIS COGs, 28 Nov 2026)
            signed = g.http_json("https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
                                 + urllib.parse.quote(a[k]["href"], safe=""))["href"]
            with rasterio.open("/vsicurl/" + signed) as src:
                with WarpedVRT(src, crs=crs, transform=tr, width=shape[1], height=shape[0], resampling=Resampling.nearest) as v:
                    out.append(v.read(1).astype(np.float32))
    lst, qc, vt = out
    good = (lst > 0) & ((qc.astype(np.int32) & 3) == 0)
    c = np.where(good, lst * 0.02 - 273.15, np.nan).astype(np.float32)
    np.save(DATA / f"modis_{date}.npy", c)
    hours = vt[good] * 0.1
    print(f"MOD11A1 {date}: good {good.mean():.3f}; LST C median {np.nanmedian(c):.1f}, max {np.nanmax(c):.1f}; "
          f"view time (local solar) median {np.median(hours):.1f} h", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", type=int, nargs=2)
    ap.add_argument("--pass", dest="date")
    ap.add_argument("--modis")
    a = ap.parse_args()
    if a.list:
        listing(*a.list)
    if a.date:
        fetch(a.date)
    if a.modis:
        modis(a.modis)


if __name__ == "__main__":
    main()
