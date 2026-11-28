"""THE WHITE LEFT AT THE END OF SUMMER ON DAMAVAND AND ALAM-KUH: every Landsat pass of late summer, 1984-2026.

For each pass between 25 July and 20 October over a 12-km square around the summit this script stores the snow
and ice mask pixel by pixel, so that src/alborzice_measure.py can vet the passes, take each year's minimum and
draw each year's white. It measures "snow, firn and clean ice", never glacier extent: debris-covered ice is dark.

Data, keyless Planetary Computer:
- Landsat Collection 2 Level 2 surface reflectance, 30 m (green, nir08, swir16, qa_pixel), Tier 1 only.
  Landsat 7 after 31 May 2003 has scan-line gaps: those passes are stored and flagged (slc_off) and are used only
  to compare the old sensor family (TM, ETM+) with the new one (OLI) on the pixels both see.
- Copernicus DEM GLO-30 on the Landsat grid (the fixed elevation zones).
- Sentinel-2 L2A, 10 m (B04, B03, B02) of one clear late-summer pass: the ground picture under each year's white.

Snow or ice: NDSI = (green - swir1) / (green + swir1) >= 0.40 and nir >= 0.11 (loose: nir >= 0.05).

    python -I src/get_alborzice.py damavand            # data/alborzice/damavand/{scenes.csv, masks/, quick/, dem.npy}
    python -I src/get_alborzice.py takht
    python -I src/get_alborzice.py takht --ground 2025-09-03   # ground_<site>.jpg from Sentinel-2
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from PIL import Image
from rasterio.crs import CRS
from rasterio.enums import Resampling as RS
from rasterio.env import Env
from rasterio.warp import Resampling, reproject
from rasterio.warp import transform as warp_transform
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "alborzice"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/{}"
UTM = CRS.from_epsg(32639)                            # UTM 39N: Damavand, Takht-e Soleyman, Zard-Kuh
SITES = {
    # summit, half-width of the square, the elevation floors of the counted zone (z1) and of a higher zone (z2);
    # epsg = the UTM zone of the site's grid (a pass delivered in another zone is warped onto it, nearest neighbour)
    "damavand": dict(lon=52.1090, lat=35.9553, half_m=6000.0, z=(4000.0, 4500.0), epsg=32639),
    "takht": dict(lon=50.9610, lat=36.3750, half_m=6000.0, z=(3800.0, 4100.0), epsg=32639),
    # Zard-Kuh (Zagros): Copernicus GLO-30 summit 4,177 m at 50.0772 E, 32.3646 N (28 Nov 2026). The square is set by
    # where late-summer white persisted along the whole ridge (50 km scan of cloud-free passes, 1984-1999 and 2013-2026):
    # a 20 km square on the summit held only 65 % of it; the largest patch sits 17 km north-west (49.964 E, 32.505 N,
    # the inventory's second cluster). This 27 km square holds both clusters.
    "zardkuh": dict(lon=50.035, lat=32.41, half_m=13500.0, z=(3600.0, 3800.0), epsg=32639),
    # Sabalan: GLO-30 summit 4,805 m at 47.8365 E, 38.2671 N; UTM 38N (its Landsat paths are delivered in 38N or 39N)
    "sabalan": dict(lon=47.8365, lat=38.2671, half_m=6000.0, z=(3800.0, 4000.0), epsg=32638),
}


def site_crs(site: dict) -> CRS:
    return CRS.from_epsg(site.get("epsg", 32639))
ENVOPT = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".TIF,.tif",
              GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2", VSI_CACHE="TRUE")
_tok: dict = {}
_lock = threading.Lock()


def http_json(url: str, body: dict | None = None) -> dict:
    last = None
    for k in range(5):
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(url, data=data, method="POST" if body is not None else "GET",
                                         headers={"Content-Type": "application/json", "User-Agent": "reel-data"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode())
        except Exception as e:                        # 429 and timeouts: back off and retry
            last = e
            time.sleep(3 * (k + 1))
    raise RuntimeError(f"{url}: {last!r}")


def sign(coll: str, href: str) -> str:
    with _lock:
        if coll not in _tok:
            _tok[coll] = http_json(SAS.format(coll))["token"]
    return "/vsicurl/" + href + "?" + _tok[coll]


def search(coll: str, start: str, end: str, lon: float | None = None, lat: float | None = None,
           bbox: list | None = None) -> list:
    body: dict = {"collections": [coll], "limit": 250, "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z"}
    if bbox is not None:
        body["bbox"] = bbox
    else:
        body["intersects"] = {"type": "Point", "coordinates": [lon, lat]}
    feats: list = []
    url = STAC
    while True:
        js = http_json(url, body)
        feats += js.get("features", [])
        nxt = [ln for ln in js.get("links", []) if ln.get("rel") == "next"]
        if not nxt:
            return feats
        nb = dict(body)
        nb.update(nxt[0].get("body", {}))
        body, url = nb, nxt[0].get("href", STAC)


def site_grid(site: dict, res: float = 30.0) -> tuple:
    """Grid on the Landsat lattice (edges at 15 m + k * 30 m); res 10 gives the same square at 10 m."""
    xs, ys = warp_transform(CRS.from_epsg(4326), site_crs(site), [site["lon"]], [site["lat"]])
    h = site["half_m"]
    x0 = np.floor((xs[0] - h - 15.0) / 30.0) * 30.0 + 15.0
    y1 = np.ceil((ys[0] + h - 15.0) / 30.0) * 30.0 + 15.0
    n = int(round(2 * h / res))
    return Affine(res, 0.0, float(x0), 0.0, -res, float(y1)), (n, n)


def dem_on_grid(site: dict, tr: Affine, shape: tuple) -> np.ndarray:
    # the tiles under the whole square (a fixed +-0.12 deg box left gaps once the square grew past about 10 km)
    dlon = site["half_m"] / (111320.0 * math.cos(math.radians(site["lat"]))) + 0.03
    dlat = site["half_m"] / 110574.0 + 0.03
    box = [site["lon"] - dlon, site["lat"] - dlat, site["lon"] + dlon, site["lat"] + dlat]
    dem = np.full(shape, np.nan, np.float32)
    n_tiles = 0
    # GLO-30 first; GLO-90 only where GLO-30 has no tile (its public release left out the tiles over Azerbaijan and
    # Armenia: N38 E048, east of Sabalan, outside the measured square; 28 Nov 2026)
    for coll in ("cop-dem-glo-30", "cop-dem-glo-90"):
        if not np.isnan(dem).any():
            break
        feats = search(coll, "2000-01-01", "2030-01-01", bbox=box)
        n_tiles += len(feats)
        for f in feats:
            with Env(**ENVOPT), rasterio.open(sign(coll, f["assets"]["data"]["href"])) as src:
                tmp = np.full(shape, np.nan, np.float32)
                reproject(rasterio.band(src, 1), tmp, dst_transform=tr, dst_crs=site_crs(site), dst_nodata=np.nan,
                          resampling=Resampling.bilinear)
                dem = np.where(np.isnan(dem), tmp, dem)
    if np.isnan(dem).any():
        raise RuntimeError(f"DEM gap: {int(np.isnan(dem).sum())} px from {n_tiles} tiles")
    return dem


def read_win(href: str, tr: Affine, shape: tuple, crs: CRS = UTM) -> np.ndarray:
    with rasterio.open(href) as src:
        if src.crs != crs:                            # a pass delivered in the neighbouring UTM zone
            with WarpedVRT(src, crs=crs, transform=tr, width=shape[1], height=shape[0],
                           resampling=Resampling.nearest, nodata=0) as vrt:
                return vrt.read(1)
        c = (tr.c - src.transform.c) / src.transform.a
        r = (tr.f - src.transform.f) / src.transform.e
        if abs(c - round(c)) > 0.01 or abs(r - round(r)) > 0.01:
            raise RuntimeError(f"grid offset {c:.2f} {r:.2f}")
        win = Window(int(round(c)), int(round(r)), shape[1], shape[0])
        return src.read(1, window=win, boundless=True, fill_value=0)


def one_pass(items: list, tr: Affine, shape: tuple, zones: dict, out: Path, crs: CRS = UTM) -> dict:
    """One overpass: the scenes of neighbouring WRS rows of the same date, platform and path are mosaicked (the
    second fills only pixels the first lacks), so one overpass is one file (28 Nov 2026: two rows written to the same
    file by two threads corrupted 12 of Zard-Kuh's files)."""
    item = items[0]
    p = item["properties"]
    coll = "landsat-c2-l2"
    date, plat = p["datetime"][:10], p.get("platform")
    row = dict(id="+".join(it["id"] for it in items), date=date, platform=plat, path=p.get("landsat:wrs_path"),
               slc_off=int(plat == "landsat-7" and date > "2003-05-31"),
               scene_cc=min(float(it["properties"].get("eo:cloud_cover", 100.0)) for it in items),
               sun_elev=p.get("view:sun_elevation"))
    g = n = s = q = None
    with Env(**ENVOPT):
        for it in items:
            a = it["assets"]
            bands = [read_win(sign(coll, a[b]["href"]), tr, shape, crs) for b in ("green", "nir08", "swir16", "qa_pixel")]
            if g is None:
                g, n, s, q = bands
            else:
                fill = g == 0
                g, n, s, q = (np.where(fill, b2, b1) for b1, b2 in zip((g, n, s, q), bands))
    valid = (g > 0) & (n > 0) & (s > 0) & ((q & 1) == 0)
    G = g.astype(np.float32) * 2.75e-5 - 0.2
    N = n.astype(np.float32) * 2.75e-5 - 0.2
    S = s.astype(np.float32) * 2.75e-5 - 0.2
    den = G + S
    ok = np.abs(den) > 1e-6
    ndsi = np.where(ok, (G - S) / np.where(ok, den, 1.0), 0.0)
    snow = valid & (ndsi >= 0.40) & (N >= 0.11)
    loose = valid & (ndsi >= 0.40) & (N >= 0.05)
    bright = valid & (G > 0.30) & (ndsi < 0.40)                    # bright and not snow: cloud
    qcloud = (((q >> 3) & 1) == 1) | (((q >> 2) & 1) == 1)
    qshadow = ((q >> 4) & 1) == 1
    key = f"{date}_{plat}_{row['path']}"
    np.savez_compressed(out / "masks" / f"{key}.npz", snow=snow, loose=loose, valid=valid, bright=bright,
                        qcloud=qcloud, qshadow=qshadow)
    for k, m in zones.items():
        npx = int(m.sum())
        row[f"{k}_valid"] = round(float((valid & m).sum()) / npx, 4)
        row[f"{k}_bright"] = round(float((bright & m).sum()) / npx, 4)
        row[f"{k}_snow_km2"] = round(float((snow & m).sum()) * 9e-4, 4)
        row[f"{k}_loose_km2"] = round(float((loose & m).sum()) * 9e-4, 4)
    fc = np.stack([np.clip(x / 0.7, 0, 1) for x in (S, N, G)], axis=-1)        # swir1, nir, green: snow is cyan
    fc = (fc ** 0.8 * 255).astype(np.uint8)
    fc[~valid] = 0
    Image.fromarray(fc).save(out / "quick" / f"{key}.jpg", quality=88)
    row["key"] = key
    return row


def passes(name: str, y0: int, y1: int) -> None:
    site = SITES[name]
    out = DATA / name
    (out / "masks").mkdir(parents=True, exist_ok=True)
    (out / "quick").mkdir(parents=True, exist_ok=True)
    tr, shape = site_grid(site)
    dem = dem_on_grid(site, tr, shape)
    np.save(out / "dem.npy", dem)
    (out / "grid.json").write_text(json.dumps(dict(crs=f"EPSG:{site.get('epsg', 32639)}", x0=tr.c, y1=tr.f, res=30.0, n=shape[0],
                                                   lon=site["lon"], lat=site["lat"], z=site["z"])))
    zones = {"z1": dem >= site["z"][0], "z2": dem >= site["z"][1]}
    print(f"{name}: grid {shape}, DEM {dem.min():.0f}-{dem.max():.0f} m, "
          + ", ".join(f"{k} {m.sum() * 9e-4:.2f} km2" for k, m in zones.items()), flush=True)
    items: list = []
    with ThreadPoolExecutor(6) as ex:
        for fs in ex.map(lambda y: search("landsat-c2-l2", f"{y}-07-25", f"{y}-10-20", lon=site["lon"],
                                          lat=site["lat"]), range(y0, y1 + 1)):
            items += fs
    keep = [it for it in items if it["properties"].get("landsat:collection_category") == "T1"]
    groups: dict = {}
    for it in sorted(keep, key=lambda it: it["id"]):
        p = it["properties"]
        groups.setdefault((p["datetime"][:10], p.get("platform"), p.get("landsat:wrs_path")), []).append(it)
    print(f"{name}: {len(items)} scenes found, {len(keep)} Tier 1, {len(groups)} overpasses", flush=True)
    rows, errs = [], []
    with ThreadPoolExecutor(10) as ex:
        fut = {ex.submit(one_pass, g, tr, shape, zones, out, site_crs(site)): g[0]["id"] for g in groups.values()}
        for f in as_completed(fut):
            try:
                rows.append(f.result())
            except Exception as e:                    # one failed pass must not stop the others
                errs.append((fut[f], repr(e)[:200]))
    rows.sort(key=lambda r: (r["date"], r["id"]))
    with open(out / "scenes.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (out / "errors.json").write_text(json.dumps(errs, indent=1))
    print(f"{name}: {len(rows)} passes stored, {len(errs)} errors", flush=True)


def ground(name: str, date: str) -> None:
    """True colour of one Sentinel-2 pass on the 10 m grid of the site's square (fixed stretch)."""
    site = SITES[name]
    tr, shape = site_grid(site, 10.0)
    feats = [f for f in search("sentinel-2-l2a", date, date, lon=site["lon"], lat=site["lat"])]
    if not feats:
        raise SystemExit(f"no Sentinel-2 pass on {date}")
    best, arrs = None, None
    for it in feats:
        p, a = it["properties"], it["assets"]
        off = -1000.0 if float(p.get("s2:processing_baseline", "0") or 0) >= 4.0 else 0.0
        with Env(**ENVOPT):
            bands = []
            for b in ("B04", "B03", "B02"):
                with rasterio.open(sign("sentinel-2-l2a", a[b]["href"])) as src:
                    if src.crs != site_crs(site):     # a tile of the neighbouring UTM zone
                        with WarpedVRT(src, crs=site_crs(site), transform=tr, width=shape[1], height=shape[0],
                                       resampling=Resampling.bilinear, nodata=0) as vrt:
                            bands.append(vrt.read(1))
                        continue
                    c = (tr.c - src.transform.c) / src.transform.a
                    r = (tr.f - src.transform.f) / src.transform.e
                    win = Window(int(round(c)), int(round(r)), shape[1], shape[0])
                    bands.append(src.read(1, window=win, boundless=True, fill_value=0, resampling=RS.nearest))
        full = float((bands[0] > 0).mean())
        if best is None or full > best:
            best, arrs = full, [(x.astype(np.float32) + off) / 10000.0 for x in bands]
    rgb = np.stack([np.clip((x - 0.02) / (0.38 - 0.02), 0, 1) for x in arrs], axis=-1)
    rgb = (rgb ** 0.85 * 255).astype(np.uint8)
    out = DATA / name
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(out / f"ground_{date}.jpg", quality=92)
    print(f"{name}: ground_{date}.jpg {rgb.shape[1]} x {rgb.shape[0]} px, {best:.3f} of the square covered")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", choices=sorted(SITES))
    ap.add_argument("--years", type=int, nargs=2, default=(1984, 2026))
    ap.add_argument("--ground", help="date of a clear Sentinel-2 pass: write ground_<date>.jpg and stop")
    args = ap.parse_args()
    if args.ground:
        ground(args.site, args.ground)
    else:
        passes(args.site, *args.years)


if __name__ == "__main__":
    main()
