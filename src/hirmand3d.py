"""«امسال هامون بیشتر آب داشت یا گودِ زره؟» (hirmand_fa): the terrains, pictures and lines the 3D (src/hirmand_blender.py)
draws, and outputs/onebit/hirmand/film.json. Story and title A approved by the owner on 1 Dec 2026
(feas_hirmand/findings_2026-12-01.md).

    sistan     the Hamoun to Gowd-e Zereh, GMT @earth_relief_15s (~450 m); Landsat true colour of spring 1399 (13 May 2020:
               the Hamoun near its largest of the decade, Gowd-e Zereh dry) and spring 1405 (6 May 2026), path 157 with the
               nearest path-156 overpass filling the east; one 2-98 % stretch for both
    gowd       Gowd-e Zereh and Kamal Khan, @earth_relief_03s (~90 m); Landsat of 4 Apr 2026 and 28 Apr 2026 (before and
               after the 1405 rise: the clean case, little local rain; audit round 1); Alcis's line of the southern route from Kamal Khan (feas_hirmand/src/alcis)
    chahnimeh  Iran's four reservoirs, 03s; Landsat of spring 1398 (27 May 2019) and spring 1404 (19 May 2025)
    outer      the two-coasts reel's horizon (outputs/onebit/coasts, linked); all heights on its base (-28 m)

    python -I src/hirmand3d.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import get_shomal as GS                                  # noqa: E402  (relief fetcher)
import shomal3d as S3                                    # noqa: E402  (relief reader, water mask)
from coastline_pics import rgb_of                        # noqa: E402
from get_urmia import STAC, get                          # noqa: E402

DATA = ROOT / "data" / "hirmand"
BUILD = ROOT / "outputs" / "onebit" / "hirmand"
GS.OUT = DATA
S3.DATA = DATA
BASE = -28.0                                             # the horizon terrain's base (outputs/onebit/coasts)
ALCIS = Path.home() / "Documents/instagram_research/feasibility/feas_hirmand/src/alcis"
# pack: box (W, S, E, N), relief resolution, picture grid (deg), the two dates (path 157; path 156 fills the rest)
PACKS = dict(
    sistan=((60.55, 28.80, 62.95, 32.10), "15s", 0.0006, ("2020-05-13", "2026-05-06")),
    gowd=((61.15, 29.45, 62.65, 30.72), "03s", 0.0003, ("2026-04-04", "2026-04-28")),
    chahnimeh=((61.25, 30.55, 62.05, 31.05), "03s", 0.0003, ("2019-05-27", "2025-05-19")),   # clear Landsat 8/9 path-157 passes
)


def mosaic(date: str, box, T, shape) -> tuple:
    """Path 157 on the date, then the nearest path-156 overpass (<= 8 days) where 157 has no data."""
    d = dt.date.fromisoformat(date)
    body = {"collections": ["landsat-c2-l2"], "bbox": list(box), "limit": 200,
            "datetime": f"{d - dt.timedelta(days=8)}T00:00:00Z/{d + dt.timedelta(days=8)}T23:59:59Z"}
    feats = [f for f in get(STAC, body).get("features", []) if f["id"][:4] in ("LC08", "LC09")]
    f157 = [f for f in feats if f["id"][10:13] == "157" and f["properties"]["datetime"][:10] == date]
    assert f157, (date, "no path-157 scene")
    f156 = sorted([f for f in feats if f["id"][10:13] == "156"],
                  key=lambda f: abs((dt.date.fromisoformat(f["properties"]["datetime"][:10]) - d).days))
    near = [f for f in f156 if f["properties"]["datetime"][:10] == f156[0]["properties"]["datetime"][:10]] if f156 else []
    img = np.full(shape + (3,), np.nan, np.float32)
    used = []
    for f in f157 + near:
        im = rgb_of(f, box, T, shape)
        take = np.isnan(img[..., 0]) & np.isfinite(im).all(-1)
        if take.any():
            img[take] = im[take]
            used.append(f["id"])
    return img, used


def fill_gaps(im: np.ndarray) -> np.ndarray:
    """The few pixels no overpass saw (the swath's edge in a corner) take the nearest seen colour, blurred."""
    from scipy import ndimage
    bad = ~np.isfinite(im).all(-1)
    if not bad.any():
        return im
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    near = im[idx[0], idx[1]]
    soft = np.stack([ndimage.gaussian_filter(near[..., c], 20) for c in range(3)], -1)
    w = np.clip(ndimage.distance_transform_edt(bad) / 30.0, 0, 1)[..., None]
    out = im.copy()
    out[bad] = ((1 - w) * near + w * soft)[bad]
    return out


def route_line() -> list:
    g = json.load(open(ALCIS / "New_Canal_System.geojson"))["features"][0]["geometry"]["coordinates"]
    return [np.round(np.asarray(g, float), 5).tolist()]


def pack(name: str) -> dict:
    from PIL import Image
    from rasterio.transform import from_origin
    box, res, G, dates = PACKS[name]
    W, S, E, N = box
    d = BUILD / name
    d.mkdir(parents=True, exist_ok=True)
    dem = GS.relief(box, res, f"dem_{name}_{res}.nc")
    h, lat, lon = S3.relief(dem)
    assert abs(lon[0] - W) < 0.01 and abs(lon[-1] - E) < 0.01 and abs(min(lat) - S) < 0.01 and abs(max(lat) - N) < 0.01, \
        (name, "stale relief: delete", dem, (lon[0], lon[-1], min(lat), max(lat)), box)
    z = (np.maximum(h, BASE) - BASE).astype(np.float32)
    (d / "heights_full.bin").write_bytes(z.tobytes())
    full = dict(file=f"{name}/heights_full.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(lat[0]), lat1=float(lat[-1]),
                lon0=float(lon[0]), lon1=float(lon[-1]))
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    imgs, used = [], []
    for date in dates:
        im, ids = mosaic(date, box, T, (ny, nx))
        print(f"  {name} {date}: {ids}, seen {np.isfinite(im[..., 0]).mean():.3f}", flush=True)
        imgs.append(fill_gaps(im))
        used.append(ids)
    v = np.concatenate([im[np.isfinite(im)] for im in imgs])
    lo, hi = np.percentile(v, 2), np.percentile(v, 98)
    pics = {}
    for key, date, im, ids in zip(("a", "b"), dates, imgs, used):
        rgb = (np.clip(np.nan_to_num((im - lo) / (hi - lo)), 0, 1) ** 0.85 * 255).round().astype(np.uint8)
        Image.fromarray(rgb, "RGB").save(d / f"pic_{key}.jpg", quality=92)
        pics[key] = dict(file=f"{name}/pic_{key}.jpg", date=date, ids=ids)
    P = dict(box=list(box), caspian=BASE, heights_full=full, ground_raw=pics["b"] | dict(w=nx, h=ny), pics=pics,
             route=route_line() if name == "gowd" else [], dates=list(dates))
    (d / "pack.json").write_text(json.dumps(P, ensure_ascii=False), encoding="utf-8")       # reused unless named again
    return P


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    sh = json.loads((ROOT / "outputs" / "onebit" / "coasts" / "film.json").read_text(encoding="utf-8"))
    link = BUILD / "outer"
    if not link.exists():
        link.symlink_to(ROOT / "outputs" / "onebit" / "coasts" / "outer", target_is_directory=True)
    F = dict(fps=25, terrains=dict(outer=sh["terrains"]["outer"]))
    names = sys.argv[1:]                                 # packs to rebuild even when cached
    for k in PACKS:
        cached = BUILD / k / "pack.json"
        if k not in names and cached.exists() and json.loads(cached.read_text())["dates"] == list(PACKS[k][3]) \
                and json.loads(cached.read_text())["box"] == list(PACKS[k][0]):
            F["terrains"][k] = json.loads(cached.read_text(encoding="utf-8"))
            continue
        print("==", k, flush=True)
        F["terrains"][k] = pack(k)
    import hirmand_texts
    F = hirmand_texts.apply(F)
    (BUILD / "film.json").write_text(json.dumps(F, ensure_ascii=False), encoding="utf-8")
    print("film.json", (BUILD / "film.json").stat().st_size // 1000, "kB")


if __name__ == "__main__":
    main()
