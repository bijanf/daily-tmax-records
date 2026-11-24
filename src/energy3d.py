"""The renewables reel in daylight 3D (energy_fa, version 3): the owner, 24 Nov 2026, "The energy is also not a 3D version
it is too flat", after naming the Alborz ice reel (real 3D topography, motion) as the standard. The words and every
number come from the film of version 2 (outputs/onebit/energy/film.json, written and asserted by src/energy.py); this
module only builds the terrains they are shown on.

    iran      GMT @earth_relief_02m over 32-70 E, 18-42 N (data/airme/terrain: dem_02m.nc, s2.jpg), every 2nd point
    sun       the Global Solar Atlas GHI over Iran draped in gold (1,700-2,300 kWh/m2 a year), Iran only
    wind      the Global Wind Atlas 4 mean wind at 100 m draped in teal from 6 m/s (Iran only)
    manjil    the Sefidrud gap through the Alborz: GMT @earth_relief_15s (SRTM15+, about 450 m), EOX at about 80 m,
              the wind at 100 m draped
    sabalan   the volcano above Meshkinshahr: @earth_relief_15s and EOX, no drape

    python -I src/energy3d.py      # outputs/onebit/energy3d: the terrains and film.json for src/energy3d_page
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import terrain3d as T  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "outputs" / "onebit" / "energy3d"
V2 = ROOT / "outputs" / "onebit" / "energy" / "film.json"
DATA = ROOT / "data" / "energy"
REG = ROOT / "data" / "airme" / "terrain"
GSA = DATA / "gsa" / "Iran_GISdata_LTAy_YearlyMonthlyTotals_GlobalSolarAtlas-v2_GEOTIFF"
IRAN_BOX = (32.0, 18.0, 70.0, 42.0)
LOCAL = dict(manjil=(48.9, 36.3, 50.5, 37.5), sabalan=(47.2, 37.8, 48.6, 38.75))
GOLD = [(0.0, (255, 246, 214)), (0.5, (255, 204, 92)), (1.0, (232, 120, 24))]
TEAL = [(0.0, (214, 244, 246)), (0.5, (70, 196, 214)), (1.0, (8, 104, 136))]


def raster(path: Path, box, factor: int = 1):
    """A GeoTIFF read over box (W, S, E, N), every factor-th pixel (averaged), nan where it has no value."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds
    with rasterio.open(path) as r:
        win = from_bounds(*box, r.transform).round_offsets().round_lengths()
        x = r.read(1, window=win, out_shape=(int(win.height // factor), int(win.width // factor)), resampling=Resampling.average,
                   boundless=True, fill_value=np.nan).astype(np.float64)
        t = r.window_transform(win)
    x[~np.isfinite(x) | (x <= 0) | (x > 1e6)] = np.nan
    ny, nx = x.shape
    lat = t.f + t.e * factor * (np.arange(ny) + 0.5)
    lon = t.c + t.a * factor * (np.arange(nx) + 0.5)
    return x, lat, lon


def terrain(name: str, dem: Path, pic: Path, box, step: int) -> dict:
    d = BUILD / name
    d.mkdir(parents=True, exist_ok=True)
    h, lat, lon = T.relief(dem)
    out = dict(box=list(box), heights=T.heights(h, lat, lon, d / "heights.bin", step), ground=T.ground(h, lat, lon, pic, box, d / "ground.jpg"))
    out["heights"]["file"] = f"{name}/heights.bin"
    out["ground"]["file"] = f"{name}/ground.jpg"
    return out


STREAM_BOX = (54.0, 26.0, 64.0, 37.5)        # W, S, E, N: eastern Iran, the Sistan-Khaf corridor and its neighbours
ERA5L = DATA / "era5" / "uv10_land_JJAS_1991_2020.nc"


def streamlines(n_seed: int = 2600, steps: int = 90, dt_h: float = 0.35, seed: int = 1405) -> dict:
    """Lines along the mean summer flow (ERA5-Land, 10 m, June-September 1991-2020, the mean of the monthly components):
    seeds spread over the land of STREAM_BOX, each traced forward with second-order Runge-Kutta, dt_h hours a step, so
    a line's points are equal in time (faster wind, longer steps). Stops at the sea (no value) or under 1 m/s. Written as
    iran/stream.bin (float32 lon, lat per point) and the points per line; no number from this is shown on screen."""
    import xarray as xr
    from scipy.interpolate import RegularGridInterpolator
    ds = xr.open_dataset(ERA5L)
    t = [d for d in ds["u10"].dims if d not in ("latitude", "longitude")][0]
    U, V = ds["u10"].mean(t).values, ds["v10"].mean(t).values
    lat, lon = ds.latitude.values, ds.longitude.values
    if lat[0] > lat[-1]:
        lat, U, V = lat[::-1], U[::-1], V[::-1]
    fu = RegularGridInterpolator((lat, lon), U, bounds_error=False, fill_value=np.nan)
    fv = RegularGridInterpolator((lat, lon), V, bounds_error=False, fill_value=np.nan)
    W0, S0, E0, N0 = STREAM_BOX
    rng = np.random.default_rng(seed)
    pts = np.c_[rng.uniform(S0, N0, 6 * n_seed), rng.uniform(W0, E0, 6 * n_seed)]
    ok = np.isfinite(fu(pts))
    pts = pts[ok][:n_seed]
    k_lat = 3600 * dt_h / 110574.0
    def vel(p):
        u, v = fu(p), fv(p)
        return np.c_[v * k_lat, u * k_lat / np.cos(np.radians(p[:, 0]))], np.hypot(u, v)
    lines = [[q.copy()] for q in pts]
    alive = np.ones(len(pts), bool)
    cur = pts.copy()
    for _ in range(steps):
        d1, sp = vel(cur)
        mid = cur + 0.5 * d1
        d2, _ = vel(mid)
        nxt = cur + d2
        stop = ~np.isfinite(nxt).all(1) | ~(sp >= 1.0) | (nxt[:, 0] < S0 - 1) | (nxt[:, 0] > N0 + 1) | (nxt[:, 1] < W0 - 1) | (nxt[:, 1] > E0 + 1)
        alive &= ~stop
        for i in np.flatnonzero(alive):
            lines[i].append(nxt[i].copy())
        cur = np.where(alive[:, None], nxt, cur)
    lines = [np.array(L) for L in lines if len(L) >= 12]
    flat = np.concatenate([L[:, ::-1] for L in lines]).astype(np.float32)        # lon, lat
    (BUILD / "iran" / "stream.bin").write_bytes(flat.tobytes())
    return dict(file="iran/stream.bin", counts=[int(len(L)) for L in lines], box=list(STREAM_BOX), dt_h=dt_h,
                source="ERA5-Land 10 m, June-September 1991-2020 (Copernicus C3S)")


def film() -> dict:
    BUILD.mkdir(parents=True, exist_ok=True)
    v2 = json.loads(V2.read_text(encoding="utf-8"))
    ter = dict(iran=terrain("iran", REG / "dem_02m.nc", REG / "s2.jpg", IRAN_BOX, 2),
               manjil=terrain("manjil", DATA / "terrain" / "dem_manjil.nc", DATA / "terrain" / "s2_manjil.jpg", LOCAL["manjil"], 1),
               sabalan=terrain("sabalan", DATA / "terrain" / "dem_sabalan.nc", DATA / "terrain" / "s2_sabalan.jpg", LOCAL["sabalan"], 1))
    ghi, la, lo = raster(GSA / "GHI.tif", IRAN_BOX, 8)
    wnd, wla, wlo = raster(DATA / "gwa" / "IRN_wind-speed_100m.tif", IRAN_BOX, 16)
    mwd, mla, mlo = raster(DATA / "gwa" / "IRN_wind-speed_100m.tif", LOCAL["manjil"], 1)
    dr = dict(sun=T.drape(ghi, la, lo, IRAN_BOX, BUILD / "iran" / "sun.png", 20, GOLD, 1700, 2300, alpha=(0.12, 0.40, 1.3)),
              wind=T.drape(wnd, wla, wlo, IRAN_BOX, BUILD / "iran" / "wind.png", 20, TEAL, 6.0, 10.5, alpha=(0.0, 0.85, 1.2), start=6.0),
              manjil=T.drape(mwd, mla, mlo, LOCAL["manjil"], BUILD / "manjil" / "wind.png", 300, TEAL, 6.0, 11.0, alpha=(0.0, 0.75, 1.2), start=6.5, blur=2.0))
    for k, sub in (("sun", "iran"), ("wind", "iran"), ("manjil", "manjil")):
        dr[k]["file"] = f"{sub}/{Path(dr[k]['file']).name}"
    out = dict(size=[1080, 1920], fps=30, terrains=ter, drapes=dr, words=v2["words"], numbers={k: v2["numbers"][k] for k in ("square", "hour_share", "ghi")},
               places=v2["places"] | dict(meshkinshahr=(38.398, 47.676), sabalan=(38.269, 47.835)),   # OSM; the summit = the relief's top
               squares=v2["squares"], pv=v2["pv"],
               ramps=dict(gold=[[p, list(c)] for p, c in GOLD], teal=[[p, list(c)] for p, c in TEAL]))
    out["stream"] = streamlines()
    # version 2's clock, cues and photographs: the v3 page draws the same timeline in 3D
    import shutil
    E2 = V2.parent
    for k, ph in v2["photos"].items():
        for f in (ph["file"], ph["file"].replace("photo_", "depth_").replace(".jpg", ".png")):
            if (E2 / f).exists():
                shutil.copy2(E2 / f, BUILD / f)
    out.update(scenes=v2["scenes"], cues=v2["cues"], end=v2["end"], photos=v2["photos"], lat0=v2["lat0"])
    out["words"]["sources"]["wind"] = "Global Wind Atlas 4 · ERA5-Land, Jun-Sep 1991-2020 · Mohamadi 2021"
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> None:
    f = film()
    for k, t in f["terrains"].items():
        H = t["heights"]
        print(f"{k:8s} heights {H['nx']} x {H['ny']}, highest {H['max_m']:.0f} m; ground {t['ground']['w']} x {t['ground']['h']}")
    print("drapes:", ", ".join(f"{k} {d['w']}x{d['h']}" for k, d in f["drapes"].items()))
    c = f["stream"]["counts"]
    print(f"streamlines: {len(c)} lines, {sum(c)} points, median {int(np.median(c))} points a line")


if __name__ == "__main__":
    main()
