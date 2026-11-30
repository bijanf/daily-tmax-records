"""CASPIAN COAST THEN AND NOW (coastline_fa, «ساحلِ کاسپین از ۱۳۷۴ چقدر عقب رفته؟»): the terrains, pictures and measured lines
the 3D (src/coastline_blender.py) draws, and outputs/onebit/coastline/film.json. Story approved by the owner on 30 Nov 2026.

    gomishan, astara   GMT @earth_relief_03s (SRTM, ~90 m); Landsat true colour of the late-summer pass of 1995 (the sea's
                       peak year) and of 2026 (1405) that is clearest over the box, one 2-98 % stretch for both years; the
                       1374 sea edge (src/get_coastline.py: the sea-connected water of 1995, the "half" rule) as lon/lat lines
    iran, outer        the two-coasts reel's wide terrain and horizon (outputs/onebit/coasts, linked)

    python -I src/coastline3d.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import get_shomal as GS                                  # noqa: E402  (relief fetcher)
import shomal3d as S3                                    # noqa: E402  (relief reader, water mask)
from coastline_pics import rgb_of                        # noqa: E402
from get_coastline import G, NORTH_LIMIT, OUT, SEGMENTS, YEARS, sea_of, search, water  # noqa: E402

DATA = ROOT / "data" / "coastline"
BUILD = ROOT / "outputs" / "onebit" / "coastline"
GS.OUT = DATA
S3.DATA = DATA
CASPIAN = -28.0
# pack: box (W, S, E, N), the passes (1995, 2026), the measure's segment for the 1374 edge
PACKS = dict(
    # 2026: the per-pixel median of the clearest passes (small cumulus over the land in every single one; 30 Nov stills)
    gomishan=((53.45, 36.62, 54.20, 37.36), ("LT05_L2SP_163034_19950924_02_T2", "median"), "gomishan"),
    astara=((48.64, 38.26, 49.06, 38.47), (None, None), "astara"),          # south of 38.26 the path 166/033 footprint ends
)


def fill_outside(im: np.ndarray) -> np.ndarray:
    """Pixels outside the pass's footprint (the open sea to the west and south) take the nearest seen colour, then a heavy
    blur, so the sea continues without a black wedge; said in the first comment. Seen pixels are untouched."""
    from scipy import ndimage
    bad = ~np.isfinite(im).all(-1)
    if not bad.any():
        return im
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    near = im[idx[0], idx[1]]
    soft = np.stack([ndimage.gaussian_filter(near[..., c], 30) for c in range(3)], -1)
    w = np.clip(ndimage.distance_transform_edt(bad) / 40.0, 0, 1)[..., None]
    out = im.copy()
    out[bad] = ((1 - w) * near + w * soft)[bad]
    return out


def pick(box, year: int, prs) -> str:
    from coastline_pics import clear_share
    feats = search(box, year, prs, YEARS[year])
    sc = {f["id"]: clear_share(f, box) for f in feats}
    best = max(sc, key=sc.get)
    print(f"  {year}: {best} clear {sc[best]:.3f}", flush=True)
    return best


def edge_lines(seg: str) -> list:
    """The 1374 sea edge from the measure, as lon/lat polylines (matplotlib's contour of the sea mask)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    box, _, side = SEGMENTS[seg]
    W, S, E, N = box
    z = dict(np.load(OUT / f"{seg}_1995.npz"))
    sea = sea_of(water(z, "half"), side).astype(float)
    ny, nx = sea.shape
    lon = W + (np.arange(nx) + 0.5) * G
    lat = N - (np.arange(ny) + 0.5) * G
    cs = plt.contour(lon, lat, sea, levels=[0.5])
    out = []
    for path in cs.allsegs[0]:
        p = np.asarray(path)
        p = p[p[:, 1] <= NORTH_LIMIT.get(seg, 90.0)]
        km = np.hypot(np.diff(p[:, 0]) * 111.32 * np.cos(np.radians(p[:, 1].mean())), np.diff(p[:, 1]) * 110.574).sum() if len(p) > 1 else 0
        if km >= 3.0:                                    # the shoreline itself, not the rims of inland ponds
            out.append(p[::2].round(5).tolist())
    plt.close("all")
    return out


def pack(name: str) -> dict:
    from PIL import Image
    from rasterio.transform import from_origin
    box, ids, seg = PACKS[name]
    W, S, E, N = box
    d = BUILD / name
    d.mkdir(parents=True, exist_ok=True)
    dem = GS.relief(box, "03s", f"dem_{name}_03s.nc")
    h, lat, lon = S3.relief(dem)
    # the cached relief must cover this box (30 Nov: a stale file from an older, smaller box left the mesh short of the
    # pictures; audit 2)
    assert abs(lon[0] - W) < 0.01 and abs(lon[-1] - E) < 0.01 and abs(min(lat) - S) < 0.01 and abs(max(lat) - N) < 0.01, \
        (name, "stale relief: delete", dem, (lon[0], lon[-1], min(lat), max(lat)), box)
    z = (np.maximum(h, CASPIAN) - CASPIAN).astype(np.float32)
    (d / "heights_full.bin").write_bytes(z.tobytes())
    full = dict(file=f"{name}/heights_full.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(lat[0]), lat1=float(lat[-1]),
                lon0=float(lon[0]), lon1=float(lon[-1]))
    prs = SEGMENTS[seg][1]
    feats = {f["id"]: f for y in (1995, 2026) for f in search(box, y, prs, YEARS[y])}
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    imgs, labels = [], []
    for i, y in zip(ids, (1995, 2026)):
        if i == "median":
            from coastline_pics import clear_share
            cand = sorted(((clear_share(f, box), fid) for fid, f in feats.items() if fid[17:21] == str(y)), reverse=True)
            # September only: the August passes carry an algal bloom on the sea (30 Nov stills)
            use = [fid for c, fid in cand if c >= 0.5 and fid[21:23] == "09"][:4]
            stack = np.stack([rgb_of(feats[fid], box, T, (ny, nx)) for fid in use])
            imgs.append(np.nanmedian(stack, axis=0))
            labels.append("median:" + ",".join(use))
            print(f"  {y}: median of {use}", flush=True)
        else:
            i = i or pick(box, y, prs)
            imgs.append(rgb_of(feats[i], box, T, (ny, nx)))
            labels.append(i)
    ids = labels
    imgs = [fill_outside(im) for im in imgs]
    v = np.concatenate([im[np.isfinite(im)] for im in imgs])
    lo, hi = np.percentile(v, 2), np.percentile(v, 98)
    pics = {}
    for year, im, fid in zip((1995, 2026), imgs, ids):
        rgb = (np.clip(np.nan_to_num((im - lo) / (hi - lo)), 0, 1) ** 0.85 * 255).round().astype(np.uint8)
        Image.fromarray(rgb, "RGB").save(d / f"pic_{year}.jpg", quality=93)
        dates = [x.split("_")[3] for x in fid.replace("median:", "").split(",")]
        pics[str(year)] = dict(file=f"{name}/pic_{year}.jpg", id=fid, date=dates[0], dates=dates)
    water_px = S3.water_mask(box, nx // 2, ny // 2, name)
    fx = np.dstack([water_px * 255] + [np.zeros_like(water_px, np.uint8)] * 3).astype(np.uint8)
    Image.fromarray(fx, "RGBA").save(d / "fx.png", optimize=True)
    return dict(box=list(box), caspian=CASPIAN, heights_full=full, ground_raw=pics["2026"] | dict(w=nx, h=ny),
                pics=pics, fx=dict(file=f"{name}/fx.png", w=nx // 2, h=ny // 2), edge1374=edge_lines(seg))


def gorgan_pack() -> dict:
    """Gorgan Bay from the Gorgan Bay reel's own arrays (data/gorgan/<year>.npz, src/get_gorgan.py: 1995 its one pass of
    8 Sep 1995, 2026 the per-pixel median of five late-summer passes), one stretch for both years; the relief from GMT."""
    from PIL import Image
    name = "gorgan"
    d = BUILD / name
    d.mkdir(parents=True, exist_ok=True)
    box = (53.00, 36.62, 54.40, 37.02)
    dem = GS.relief(box, "03s", "dem_gorgan_03s.nc")
    h, lat, lon = S3.relief(dem)
    z = (np.maximum(h, CASPIAN) - CASPIAN).astype(np.float32)
    (d / "heights_full.bin").write_bytes(z.tobytes())
    full = dict(file=f"{name}/heights_full.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(lat[0]), lat1=float(lat[-1]),
                lon0=float(lon[0]), lon1=float(lon[-1]))
    src = {y: np.load(ROOT / "data" / "gorgan" / f"{y}.npz") for y in (1995, 2026)}
    rgb = {y: np.moveaxis(src[y]["rgb"].astype(np.float32), 0, -1) for y in src}
    for a, b in ((1995, 2026), (2026, 1995)):                     # the few unseen pixels take the other year's value
        bad = ~np.isfinite(rgb[a]).all(-1)
        rgb[a][bad] = rgb[b][bad]
    v = np.concatenate([im[np.isfinite(im)] for im in rgb.values()])
    lo, hi = np.percentile(v, 2), np.percentile(v, 98)
    pics = {}
    for y, im in rgb.items():
        out = (np.clip(np.nan_to_num((im - lo) / (hi - lo)), 0, 1) ** 0.85 * 255).round().astype(np.uint8)
        Image.fromarray(out, "RGB").save(d / f"pic_{y}.jpg", quality=93)
        pics[str(y)] = dict(file=f"{name}/pic_{y}.jpg", dates=[str(x) for x in src[y]["dates"]])
    ny, nx = rgb[2026].shape[:2]
    return dict(box=list(box), caspian=CASPIAN, heights_full=full, ground_raw=pics["2026"] | dict(w=nx, h=ny), pics=pics,
                edge1374=[])


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    sh = json.loads((ROOT / "outputs" / "onebit" / "coasts" / "film.json").read_text(encoding="utf-8"))
    for k in ("iran", "outer"):
        link = BUILD / k
        if not link.exists():
            link.symlink_to(ROOT / "outputs" / "onebit" / "coasts" / k, target_is_directory=True)
    F = dict(fps=25, terrains={k: sh["terrains"][k] for k in ("iran", "outer")})
    for k in PACKS:
        print("==", k, flush=True)
        F["terrains"][k] = pack(k)
        print(f"  {k}: pictures {F['terrains'][k]['pics']}, 1374 edge lines {len(F['terrains'][k]['edge1374'])}", flush=True)
    F["terrains"]["gorgan"] = gorgan_pack()
    import coastline_texts
    F = coastline_texts.apply(F)
    (BUILD / "film.json").write_text(json.dumps(F, ensure_ascii=False), encoding="utf-8")
    print("film.json", (BUILD / "film.json").stat().st_size // 1000, "kB")


if __name__ == "__main__":
    main()
