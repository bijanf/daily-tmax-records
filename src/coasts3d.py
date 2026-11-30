"""TWO COASTS (coasts_fa, «چرا ساحلِ خلیجِ فارس مثلِ ساحلِ کاسپین باران ندارد؟»): the terrains and the measured layers the
3D (src/coasts_blender.py) draws, and outputs/onebit/coasts/film.json. Story approved by the owner on 29 Nov 2026.

Terrains (heights in m above the Caspian's surface, -28 m, as in the Caspian rain reel; both seas drawn at 0):
    iran    44-61 E, 23.5-40.5 N: GMT @earth_relief_01m, EOX Sentinel-2 cloudless 2016 at 0.008 deg (~0.9 km)
    gulf    49-56.8 E, 25.8-32.8 N (Bushehr, Bandar Abbas, Yasuj, Kuhrang): @earth_relief_15s, EOX at 0.0025 deg (~270 m)
    outer   the horizon: the airme reel's 2-arc-minute relief and EOX picture (32-70 E, 18-42 N), the iran box cut out
    fx.png  R water (GSHHG, full); B the winter rain (ERA5 Dec-Feb 1991-2020: 0 at 50 mm a month, 1 at 130, smoothed): where the page
            and Blender may draw winter cloud and rain (ILLUSTRATION placed by the measured field); G the same, for cloud

Layers (all from data/coasts/era5, 1991-2020):
    jet        the January 250 hPa core: for each longitude 44-64 E the latitude of the strongest westerly between 20 and
               45 N, and its speed (jet_u_monthly_1991_2020.nc)
    moisture   water-vapour flux on the days it rained on the Zagros (Shahrekord >= 10 mm, Dec-Feb; src/coasts_wetdays.py):
               stream lines seeded on the Persian Gulf, followed downstream (the Dec-Feb MEAN points east, along the Gulf);
               the direction is measured, the END is drawn: a line stops where it leaves the winter rain belt
    sinking    Sep-Oct omega at 700 hPa: the grid points over both seas, with the value (positive = sinking): Blender draws
               downward arrows where it is above 0.04 Pa/s (the Gulf), none where it is not (the Caspian)
    columns    the checked station normals (WMO 1991-2020; checks in src/coasts_ghcn_check.py): one year's rain

    python -I src/coasts3d.py          # outputs/onebit/coasts/{iran,gulf,outer}/..., film.json
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import get_shomal as GS          # noqa: E402  (the EOX and relief fetchers, pointed at data/coasts)
import shomal3d as S3            # noqa: E402  (water mask, sampling, sea colour)

DATA = ROOT / "data" / "coasts"
ERA = DATA / "era5"
BUILD = ROOT / "outputs" / "onebit" / "coasts"
GS.OUT = DATA
S3.DATA = DATA
CASPIAN = -28.0
TERRAINS = dict(
    iran=dict(box=(44.0, 23.5, 61.0, 40.5), res="01m", deg_px=0.008),
    gulf=dict(box=(49.0, 25.8, 56.8, 32.8), res="15s", deg_px=0.0025),
)
# lat, lon: Anzali, Bandar Abbas, Bushehr from the WMO 1991-2020 files (coasts_normals.py); Yasuj from the GHCN list
# (IRM00040836); Kuhrang and Rasht approximate (labels only)
PLACES = dict(anzali=(37.48, 49.458, "انزلی"), bandarabbas=(27.215, 56.373, "بندرعباس"), bushehr=(28.904, 50.821, "بوشهر"),
              yasuj=(30.667, 51.583, "یاسوج"), kuhrang=(32.43, 50.12, "کوهرنگ"), rasht=(37.32, 49.62, "رشت"))
# one year's rain, mm: WMO 1991-2020 (checks: 1981-2010 within 1.3 %; GHCN month by month: Anzali 1,711, Bandar Abbas 173;
# Bushehr GHCN ~20 % lower, see the README; Yasuj: IRIMO 1987-2010 823.3)
RAIN_MM = dict(anzali=1713.8, bandarabbas=169.9, bushehr=260.0, yasuj=816.8)


def nc_read(path: Path, var: str):
    import netCDF4 as nc
    d = nc.Dataset(path)
    lat, lon = d["latitude"][:].data, d["longitude"][:].data
    return lat, lon, np.ma.filled(d[var][:].astype(np.float64), np.nan), d


def clim(x):
    return np.nanmean(x.reshape(30, 12, *x.shape[1:]), axis=0)


def pack(name: str, spec: dict, rain: tuple) -> dict:
    from PIL import Image
    from scipy import ndimage
    Image.MAX_IMAGE_PIXELS = None
    d = BUILD / name
    d.mkdir(parents=True, exist_ok=True)
    box = spec["box"]
    W, S, E, N = box
    dem = GS.relief(box, spec["res"], f"dem_{name}_{spec['res']}.nc")
    pic = GS.eox(box, spec["deg_px"], f"s2_{name}.jpg")
    h, lat, lon = S3.relief(dem)
    z = (np.maximum(h, CASPIAN) - CASPIAN).astype(np.float32)
    (d / "heights_full.bin").write_bytes(z.tobytes())
    full = dict(file=f"{name}/heights_full.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(lat[0]), lat1=float(lat[-1]),
                lon0=float(lon[0]), lon1=float(lon[-1]))
    im = np.asarray(Image.open(pic).convert("RGB"), np.float64)
    H, Wd = im.shape[:2]
    water = S3.water_mask(box, Wd, H, name)
    im = S3.sea_colour(im, water, (N - S) / H * 110.574)
    Image.fromarray(np.clip(im, 0, 255).round().astype(np.uint8), "RGB").save(d / "ground_raw.jpg", quality=92)
    fw, fh = Wd // 2, H // 2
    wat = S3.water_mask(box, fw, fh, name)
    # the winter rain field, bilinear from the ERA5 0.25-degree grid to the fx pixels, land only
    rlat, rlon, rr = rain
    LO = W + (np.arange(fw) + 0.5) * (E - W) / fw
    LA = N - (np.arange(fh) + 0.5) * (N - S) / fh
    fi = np.interp(LO, rlon, np.arange(len(rlon)))
    fj = np.interp(LA, rlat[::-1], np.arange(len(rlat))[::-1])
    JJ, II = np.meshgrid(fj, fi, indexing="ij")
    r = ndimage.map_coordinates(np.nan_to_num(rr), [JJ, II], order=1)
    r = np.clip((r - 50.0) / 80.0, 0, 1) * (~wat)                           # cloud only where Dec-Feb rain > 50 mm a month
    r = ndimage.gaussian_filter(r, 2.0)
    fx = np.dstack([wat * 255, r * 255, r * 255, np.zeros_like(r)]).round().astype(np.uint8)
    Image.fromarray(fx, "RGBA").save(d / "fx.png", optimize=True)
    return dict(box=list(box), caspian=CASPIAN, heights_full=full, ground_raw=dict(file=f"{name}/ground_raw.jpg", w=Wd, h=H),
                fx=dict(file=f"{name}/fx.png", w=fw, h=fh))


OUTER_BOX = (32.0, 18.0, 70.0, 42.0)


def outer() -> dict:
    import xarray as xr
    from PIL import Image
    d = BUILD / "outer"
    d.mkdir(parents=True, exist_ok=True)
    reg = ROOT / "data" / "airme" / "terrain"
    z = xr.open_dataset(reg / "dem_02m.nc")["z"]
    W, S, E, N = OUTER_BOX
    zz = z.sel(lon=slice(W, E), lat=slice(S, N))
    lat, lon, h = zz.lat.values, zz.lon.values, zz.values.astype(np.float64)
    if lat[0] < lat[-1]:
        lat, h = lat[::-1], h[::-1]
    g = (np.maximum(h, CASPIAN) - CASPIAN).astype(np.float32)
    (d / "heights_full.bin").write_bytes(g.tobytes())
    im = Image.open(reg / "s2.jpg").convert("RGB")
    im.save(d / "ground_raw.jpg", quality=92)                              # the picture covers exactly 32-70 E, 18-42 N
    return dict(box=list(OUTER_BOX), hole=list(TERRAINS["iran"]["box"]),
                heights_full=dict(file="outer/heights_full.bin", nx=int(g.shape[1]), ny=int(g.shape[0]), lat0=float(lat[0]),
                                  lat1=float(lat[-1]), lon0=float(lon[0]), lon1=float(lon[-1])),
                ground_raw=dict(file="outer/ground_raw.jpg", w=im.size[0], h=im.size[1]))


def jet_path(month: int = 1) -> list:
    lat, lon, u, d = nc_read(ERA / "jet_u_monthly_1991_2020.nc", "u")
    lev = list(d["pressure_level"][:].data.astype(int))
    c = clim(u[:, lev.index(250)])[month - 1]                                  # (lat, lon)
    sel = (lat >= 20) & (lat <= 45)
    out = []
    for i, L in enumerate(lon):
        col = c[sel, i]
        k = int(np.argmax(col))
        out.append([float(L), float(lat[sel][k]), float(col[k])])
    a = np.array(out)
    a[:, 1] = np.convolve(np.pad(a[:, 1], 6, mode="edge"), np.ones(13) / 13, mode="same")[6:-6]   # 3-degree running mean
    return a.round(3).tolist()


def moisture_lines(rain, n_seed: int = 60, step_km: float = 12.0, max_km: float = 900.0, land_km: float = 500.0) -> list:
    """Dec-Feb mean vapour flux, stream lines from seeds on the Persian Gulf, followed downstream (direction only)."""
    import netCDF4 as nc
    a = nc.Dataset(ERA / "single_monthly_1991_2020" / "data_stream-moda_stepType-avgua.nc")
    lat, lon = a["latitude"][:].data, a["longitude"][:].data
    U = clim(np.ma.filled(a["viwve"][:].astype(np.float64), np.nan))
    V = clim(np.ma.filled(a["viwvn"][:].astype(np.float64), np.nan))
    sst = clim(np.ma.filled(a["sst"][:].astype(np.float64), np.nan))
    djf = [11, 0, 1]
    u, v = U[djf].mean(0), V[djf].mean(0)
    wd = DATA / "ivt_wetdays.npz"
    if wd.exists():                     # the flux of the days it rained on the Zagros (src/coasts_wetdays.py), not the mean
        z = np.load(wd)
        assert np.allclose(z["lat"], lat) and np.allclose(z["lon"], lon)
        u, v = z["u"], z["v"]
    sea = np.isfinite(sst).all(0)
    from scipy.interpolate import RegularGridInterpolator as RGI
    fu = RGI((lat[::-1], lon), u[::-1], bounds_error=False, fill_value=np.nan)
    fv = RGI((lat[::-1], lon), v[::-1], bounds_error=False, fill_value=np.nan)
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    gulf = sea & (LA > 26.0) & (LA < 29.8) & (LO > 49.2) & (LO < 56.0)
    pts = np.c_[LO[gulf], LA[gulf]]
    rng = np.random.default_rng(1397)
    pts = pts[rng.choice(len(pts), size=min(n_seed, len(pts)), replace=False)] + rng.uniform(-0.12, 0.12, (min(n_seed, len(pts)), 2))
    rlat, rlon, rr = rain
    fr = RGI((rlat[::-1], rlon), np.nan_to_num(rr)[::-1], bounds_error=False, fill_value=0.0)
    fsea = RGI((lat[::-1], lon), sea[::-1].astype(float), bounds_error=False, fill_value=0.0)
    lines = []
    for x, y in pts:
        P = [(x, y)]
        wet, over_land = False, 0.0
        for _ in range(int(max_km / step_km)):
            # the end is DRAWN: a line stops where it leaves the winter rain belt (> 50 mm a month, then < 30), or after
            # land_km over land if it never meets it; the direction at every step is the measured rain-day flux
            r = float(fr((y, x)))
            wet = wet or r > 50.0
            if (wet and r < 30.0) or over_land > land_km:
                break
            if float(fsea((y, x))) < 0.5:
                over_land += step_km
            uu, vv = float(fu((y, x))), float(fv((y, x)))
            sp = math.hypot(uu, vv)
            if not np.isfinite(sp) or sp < 1e-6:
                break
            x += step_km * uu / sp / (111.32 * math.cos(math.radians(y)))
            y += step_km * vv / sp / 110.574
            if not (46.5 < x < 59.5 and 24.5 < y < 39.5):
                break
            P.append((x, y))
        if len(P) > 8:
            lines.append(np.round(P, 4).tolist())
    return lines


def sinking() -> list:
    import netCDF4 as nc
    p = nc.Dataset(ERA / "levels_monthly_1991_2020.nc")
    a = nc.Dataset(ERA / "single_monthly_1991_2020" / "data_stream-moda_stepType-avgua.nc")
    lat, lon = p["latitude"][:].data, p["longitude"][:].data
    lev = list(p["pressure_level"][:].data.astype(int))
    w = clim(np.ma.filled(p["w"][:, lev.index(700)].astype(np.float64), np.nan))[[8, 9]].mean(0)
    sea = np.isfinite(clim(np.ma.filled(a["sst"][:].astype(np.float64), np.nan))).all(0)
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    keep = sea & (((LA > 25.5) & (LA < 30.0) & (LO > 48.5) & (LO < 56.6)) | ((LA > 36.6) & (LA < 39.5) & (LO > 49.0) & (LO < 54.0)))
    keep &= (np.arange(len(lat))[:, None] % 2 == 0) & (np.arange(len(lon))[None, :] % 2 == 0)       # every half degree
    return [[float(LO[j, i]), float(LA[j, i]), round(float(w[j, i]), 4)] for j, i in zip(*np.nonzero(keep))]


def winter_rain():
    lat, lon, tp, _ = nc_read(ERA / "single_monthly_1991_2020" / "data_stream-moda_stepType-avgad.nc", "tp")
    c = clim(tp)                                                                 # m a day
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    mm = c * 1000 * days[:, None, None]
    return lat, lon, mm[[11, 0, 1]].mean(0)


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    rain = winter_rain()
    F = dict(fps=25, terrains={k: pack(k, v, rain) for k, v in TERRAINS.items()})
    F["terrains"]["outer"] = outer()
    # the north shot stands on the Caspian rain reel's region pack (SRTM15+ and EOX at ~120 m, its cloud and rain belts)
    sh = json.loads((ROOT / "outputs" / "onebit" / "shomal" / "film.json").read_text(encoding="utf-8"))
    link = BUILD / "region"
    if not link.exists():
        link.symlink_to(ROOT / "outputs" / "onebit" / "shomal" / "region", target_is_directory=True)
    F["terrains"]["region"] = sh["terrains"]["region"]
    # its cloud belt (fx G) with the faint feathered edge cut: seen from 200 km EEVEE draws that thin fringe as a hatched band
    # (30 Nov stills); G under 0.35 -> 0, the rest stretched back to 0..1. Water, rain belt and forest are kept.
    from PIL import Image
    fxr = np.asarray(Image.open(link / "fx.png")).astype(np.float64)
    g = np.clip((fxr[..., 1] / 255.0 - 0.35) / 0.65, 0, 1)
    fxr[..., 1] = g * 255
    (BUILD / "regionfx").mkdir(exist_ok=True)
    Image.fromarray(fxr.round().astype(np.uint8), "RGBA").save(BUILD / "regionfx" / "fx.png", optimize=True)
    F["terrains"]["region"]["fx"] = dict(F["terrains"]["region"]["fx"], file="regionfx/fx.png")
    F["places"] = {k: dict(lat=v[0], lon=v[1], fa=v[2]) for k, v in PLACES.items()}
    F["rain_mm"] = RAIN_MM
    F["jet"] = jet_path(1)
    F["moisture"] = moisture_lines(rain)
    F["sinking"] = sinking()
    sk = np.array(F["sinking"])
    gulf = sk[sk[:, 1] < 31]
    cas = sk[sk[:, 1] > 36]
    print(f"sinking Sep-Oct w700: Gulf points {len(gulf)}, mean {gulf[:, 2].mean():.3f} Pa/s; Caspian {len(cas)}, mean {cas[:, 2].mean():.3f}")
    j = np.array(F["jet"])
    print("jet Jan 250 hPa, lat at 48/52/56/60 E:", [float(j[np.argmin(abs(j[:, 0] - x)), 1]) for x in (48, 52, 56, 60)],
          "speed max", round(float(j[:, 2].max()), 1))
    print("moisture lines", len(F["moisture"]), "median points", int(np.median([len(L) for L in F["moisture"]])))
    import coasts_texts
    F = coasts_texts.apply(F)
    (BUILD / "film.json").write_text(json.dumps(F, ensure_ascii=False))
    print("film.json", (BUILD / "film.json").stat().st_size // 1000, "kB")


if __name__ == "__main__":
    main()
