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


# ── the numbers (each checked against a second source: src/shomal_checks/, ~/Documents/shomal_reel/checks/) ─────────────
# WMO 1991-2020 climatological normals, Iran's own submission to WMO (IRIMO), NOAA NCEI accession 0253808 v6.6, monthly
# precipitation in mm. Second method: GHCN-Daily (src/shomal_checks/ghcn_clim.py): Anzali 1,711, Tehran 230, Semnan 133.
WMO = dict(
    anzali=dict(name="انزلی", lat=37.480, lon=49.458, mm=[151.8, 115.0, 89.8, 62.4, 31.5, 44.1, 50.0, 108.0, 277.8, 288.0, 301.3, 194.1], year=1713.8),
    nowshahr=dict(name="نوشهر", lat=36.661, lon=51.467, mm=[106.5, 94.5, 87.0, 60.0, 34.5, 44.0, 49.1, 53.4, 177.7, 253.5, 232.1, 132.8], year=1325.1),
    tehran=dict(name="تهران", lat=35.693, lon=51.309, mm=[31.7, 32.9, 42.5, 34.8, 14.0, 2.3, 2.3, 1.4, 0.9, 13.6, 30.9, 31.8], year=239.1),
    semnan=dict(name="سمنان", lat=35.588, lon=53.421, mm=[15.5, 21.2, 23.1, 19.6, 11.9, 4.4, 3.1, 2.2, 2.7, 6.0, 11.7, 15.7], year=137.1),
)
SAT_DAY = "2018-08-14"                      # MODIS Terra over the south Caspian: the cloud sea stopped at the forest's edge
FA_MONTHS = "فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند".split()


def fa(s) -> str:
    return str(s).translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫"))


def jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """The Persian (solar Hijri) date of a Gregorian date (the arithmetic of the jalaali calendars, valid 1600-3000)."""
    gdm = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    jy, gy = (979, gy - 1600) if gy > 1600 else (0, gy - 621)
    gy2 = gy + 1 if gm > 2 else gy
    days = 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 - 80 + gd + gdm[gm - 1]
    jy += 33 * (days // 12053); days %= 12053
    jy += 4 * (days // 1461); days %= 1461
    if days > 365:
        jy += (days - 1) // 365; days = (days - 1) % 365
    jm, jd = (1 + days // 31, 1 + days % 31) if days < 186 else (7 + (days - 186) // 30, 1 + (days - 186) % 30)
    return jy, jm, jd


def persian_seasons(mm) -> dict:
    """A station's year split into the Persian seasons (spring 21 Mar - 21 Jun, summer 22 Jun - 22 Sep, autumn 23 Sep -
    21 Dec, winter 22 Dec - 20 Mar) from monthly normals, each month's rain spread evenly over its days. Checked against
    the day-by-day GHCN climatology (src/shomal_checks/autumn_share.py: Anzali's autumn 47.5-48.3 %)."""
    import datetime as dt
    dm = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    per_day = [mm[m] / dm[m] for m in range(12)]
    out = dict(spring=0.0, summer=0.0, autumn=0.0, winter=0.0)
    d = dt.date(2001, 1, 1)
    while d.year == 2001:
        md = (d.month, d.day)
        s = ("spring" if (3, 21) <= md <= (6, 21) else "summer" if (6, 22) <= md <= (9, 22) else
             "autumn" if (9, 23) <= md <= (12, 21) else "winter")
        out[s] += per_day[d.month - 1] * (29.25 / 28 if d.month == 2 and d.day == 28 else 1.0)
        d += dt.timedelta(days=1)
    tot = sum(out.values())
    return {k: v / tot for k, v in out.items()}


# ── the clock: words, cues and pins of each scene (Persian; {..} is the headline's red key; // breaks lines) ────────────
def scenes() -> list[dict]:
    jy, jm, jd = jalali(*map(int, SAT_DAY.split("-")))
    sat_chip = f"تصویرِ واقعیِ ماهواره، {fa(jd)} {FA_MONTHS[jm - 1]} {fa(jy)}"
    A = WMO["anzali"]
    seas = persian_seasons(A["mm"])
    assert 0.44 < seas["autumn"] < 0.50, seas                     # «تقریباً نیم»: 46.4 % here, 47.5-48.3 % day by day
    m_ = lambda k: WMO[k]["year"] / 1000.0                        # a year's precipitation as a depth of water, metres
    gauges = [dict(key=k, name=WMO[k]["name"], m=m_(k)) for k in ("anzali", "tehran", "semnan")]
    assert abs(gauges[0]["m"] - 1.714) < 1e-3 and abs(gauges[1]["m"] - 0.239) < 1e-3 and abs(gauges[2]["m"] - 0.137) < 1e-3
    gauges[0]["label"] = f"{fa('1.7')} متر"
    gauges[1]["label"] = f"{fa(round(100 * gauges[1]['m']))} سانتی‌متر"
    gauges[2]["label"] = f"{fa(round(100 * gauges[2]['m']))} سانتی‌متر"
    assert gauges[1]["label"] == "۲۴ سانتی‌متر" and gauges[2]["label"] == "۱۴ سانتی‌متر"
    return [
        dict(key="hook", length=8.0, title="یک کوه، {دو دنیا}",
             small="این‌سو ابر و جنگل، آن‌سو خاک و آفتاب // چرا؟", small_at=[1.0, 3.4],
             chips=[dict(text=sat_chip, at=0.6)], sources="NASA MODIS Terra (GIBS) · EOX Sentinel-2 2016 · SRTM / GMT"),
        dict(key="breeze", length=12.0, title="روزها، {نسیمِ دریا} // به سوی کوه می‌وزد",
             small="هوای گرم و مرطوبِ دریا را با خود می‌برد // شب، باد برمی‌گردد", small_at=[1.6, 7.6],
             chips=[dict(text="ظهرِ تابستان", at=0.4, until=6.4), dict(text="شبِ تابستان", at=6.6)],
             pins=["ramsar", "nowshahr", "babolsar", "sari", "rasht"],
             sources="ERA5 2001-2020, summer, hour by hour · NOAA ISD stations 2001-2020"),
        dict(key="lift", length=14.0, title="کوه، هوا را {بالا} می‌برد",
             small="هوا بالا می‌رود و سرد می‌شود // بخار، ابر می‌شود // و می‌بارد // آن‌سوی کوه: هوای خشک",
             small_at=[2.0, 4.6, 7.0, 9.8], pins=["nowshahr", "kandovan", "tehran"],
             sources="SRTM / GMT · EOX · ESA WorldCover · drawn: air, cloud, rain"),
        dict(key="autumn", length=10.5, title="پاییز، فصلِ {باران}",
             small=f"دریا هنوز گرم است و هوا سرد شده // تقریباً نیمِ بارشِ سالِ انزلی در پاییز است", small_at=[1.4, 4.4],
             seasons=dict(station="anzali", share=seas), pins=["anzali", "rasht"],
             sources="WMO normals 1991-2020 (IRIMO) · ERA5 1991-2020"),
        dict(key="gauges", length=9.5, title="بارشِ یک سال، // اگر روی زمین {بماند}", small=None, small_at=[],
             gauges=gauges, person_m=1.75, sources="WMO normals 1991-2020 (IRIMO, via NOAA NCEI)"),
        dict(key="line", length=11.5, title="جنگلِ هیرکانی، // تا {همین خط}",
             small="ابرهای تابستان هم تا همین‌جا می‌آیند // تاریخچه‌اش به ۲۵ تا ۵۰ میلیون سال پیش می‌رسد // میراثِ جهانیِ یونسکو",
             small_at=[2.6, 5.0, 7.0], sources="ESA WorldCover 2021 · NASA MODIS 2017-2022 · UNESCO"),
        dict(key="end", length=8.5, title="اگر می‌خواهید ادامه بدهم، // {با بازنشر انگیزه بدهید}",
             small="برای کسی بفرستید که شمال را دوست دارد", small_at=[2.0], sources=""),
    ]


PLACES = dict(   # lat, lon: WMO station headers (1991-2020 files) or OpenStreetMap
    anzali=(37.480, 49.458), rasht=(37.323, 49.624), ramsar=(36.904, 50.683), nowshahr=(36.661, 51.467), babolsar=(36.699, 52.642),
    sari=(36.636, 53.194), tehran=(35.693, 51.309), semnan=(35.588, 53.421), kandovan=(36.155, 51.312))
PLACE_FA = dict(anzali="انزلی", rasht="رشت", ramsar="رامسر", nowshahr="نوشهر", babolsar="بابلسر", sari="ساری", tehran="تهران",
                semnan="سمنان", kandovan="تونلِ کندوان")


def words(s: str | None) -> float:
    """The owner's reading weight of a string: a word 1, a number 0.4 (onebit_reading's rule)."""
    if not s:
        return 0.0
    import re
    toks = [t for t in re.split(r"[\s/]+", s.replace("{", "").replace("}", "")) if t and t not in ("،", "؛", ":", "·")]
    return sum(0.4 if re.fullmatch(r"[۰-۹0-9٫.,٬]+", t.strip("،؛:؟")) else 1.0 for t in toks)


def reading(sc: list[dict]) -> None:
    """Each scene at least 1 s + its words at 2.5 a second (headline and small lines in full, chips, pins and card labels
    at half), and 3 s after its last string comes in (the owner, 9 and 12 Nov 2026)."""
    for s in sc:
        full = words(s["title"].replace("//", " ")) + words((s.get("small") or "").replace("//", " "))
        half = sum(words(c["text"]) for c in s.get("chips", [])) + sum(words(PLACE_FA[p]) for p in s.get("pins", []))
        if "gauges" in s:
            half += sum(words(g["name"]) + words(g["label"]) for g in s["gauges"])
        if "seasons" in s:
            half += 4
        need = 1.0 + (full + 0.5 * half) / 2.5
        last = max([0.0] + list(s.get("small_at", [])) + [c["at"] for c in s.get("chips", [])])
        s["reading"] = dict(words=full + 0.5 * half, need=round(need, 2), last=last)
        assert s["length"] >= need - 1e-9, (s["key"], s["length"], need)
        assert s["length"] >= last + 3.0 - 1e-9, (s["key"], s["length"], last)


def film() -> dict:
    BUILD.mkdir(parents=True, exist_ok=True)
    ter = {k: pack(k, s) for k, s in TERRAINS.items()} if not (BUILD / "region" / "fx.png").exists() or "--pack" in sys.argv else \
        json.loads((BUILD / "film.json").read_text(encoding="utf-8"))["terrains"]
    sc = scenes()
    reading(sc)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    places = {k: dict(lat=v[0], lon=v[1], name=PLACE_FA[k]) for k, v in PLACES.items()}
    out = dict(size=[1080, 1920], fps=30, terrains=ter, scenes=sc, end=round(t, 3), places=places, wmo=WMO, sat_day=SAT_DAY,
               cover_t=0.4)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> None:
    assert jalali(2018, 8, 14) == (1397, 5, 23) and jalali(2026, 11, 26) == (1405, 9, 5) and jalali(2026, 3, 21) == (1405, 1, 1)
    f = film()
    for k, t in f["terrains"].items():
        H = t["heights"]
        print(f"{k:7s} heights {H['nx']} x {H['ny']}, highest {H['max_m']:.0f} m above the Caspian; ground {t['ground']['w']} x "
              f"{t['ground']['h']}; fx {t['fx']['w']} x {t['fx']['h']}; forest edge {t['edge']['n']} points")
    for s in f["scenes"]:
        r = s["reading"]
        print(f"{s['key']:7s} {s['start']:6.2f} + {s['length']:5.2f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last string at {r['last']:.1f} s")
    print(f"end {f['end']:.2f} s")


if __name__ == "__main__":
    main()
