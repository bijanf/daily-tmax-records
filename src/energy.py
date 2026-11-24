"""«ایران، سرزمینِ آفتاب و باد» (energy_fa): the words, numbers, pictures and clock of the renewables reel.

The owner, 24 Nov 2026: a positive reel on Iran's potential in new energies (sun, wind, the earth's heat), "maybe not
telling Iran after oil but the potential of Iran on renewables". Built on the research of that day
(~/Documents/reports/Iran renewable energy potential.md) and on the documentary night look of the Kerman reel, no voice.
Six scenes:

    sun      all of Iran from space (EOX Sentinel-2 cloudless 2016) glowing with the sunshine it gets in a year (Global
             Solar Atlas 2.0, GHI): the raw energy of the sunlight of an average hour on Iran is almost a year of its
             electricity; panels on less than 0.3 % of its land would give that year (version 2, after the owner's
             question of 24 Nov 2026: "we could not install panels over all the land area")
    heat     the kaluts of the Lut: heat costs a panel about a tenth of its output (PVGIS 5.3), and a panel in Kerman
             yields as much as one in Riyadh and 1.6 times one in Berlin
    wind     the same Iran with its winds at 100 m (Global Wind Atlas 4): the mountains speed the wind up (the Manjil
             gap, the 120-day wind of Sistan and Khaf); then the windmills of Nashtifan in Khaf, where a mast measured
             10 m/s at 40 m (Mohamadi et al. 2021) and the eastern winds are strongest in summer
    square   a year of Iran's electricity from panels on a square about 60 km a side; the whole Middle East's on
             about 1 % of Iran (annual energy only: nights and storage are not in it); Tehran province for size
    sabalan  under Sabalan the earth's heat became electricity: Meshkinshahr, summer 1405, 5 MW, Iran's first
             geothermal plant; Turkey on the same belt about 1,800 MW
    today    Manjil's turbines over the Sefidrud: the sun and the wind are here, what is left is to build; in 2025 the
             sun and the wind made less than 1 % of Iran's electricity (Ember)

Every number on screen is computed here from data/energy or is a published figure named beside it (LIT), and is
asserted against the words that carry it.

    python -I src/get_energy.py        # data/energy (first)
    python -I src/energy.py            # outputs/onebit/energy: film.json, the pictures
    python -I src/cycles_depth.py outputs/onebit/energy     # depth for the photographs
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit  # noqa: E402
from onebit import fa  # noqa: E402

ROOT = onebit.ROOT
BUILD = ROOT / "outputs" / "onebit" / "energy"
DATA = ROOT / "data" / "energy"
ZOOM = ROOT / "data" / "kerman" / "zoom"                     # EOX Sentinel-2 cloudless 2016 of Iran; geoBoundaries ADM0, ADM1
GSA = DATA / "gsa" / "Iran_GISdata_LTAy_YearlyMonthlyTotals_GlobalSolarAtlas-v2_GEOTIFF"
FPS = 30
TEX_BOX = (40.0, 22.0, 67.0, 44.0)                            # tex_iran.jpg (src/get_subsidence.py's IRAN_BOX)
LAT0 = 32.5                                                   # east-west drawn at cos(32.5 deg) of north-south

# published figures the film quotes (each read at its source; see the report and the caption module)
LIT = dict(
    khaf_ms=10.0, khaf_m=40,           # Mohamadi et al. 2021, Heliyon 7, e07234 (read in full at Europe PMC, PMC8209083, 24 Nov
                                       # 2026): Table 2, Khaf 10 m/s at 40 m (2007-2009), the highest of 22 eastern masts (the
                                       # conclusions say 9.8, hence «حدودِ ۱۰»); "during the warm period of the year (April to
                                       # September) is higher", tied there to the rise in electricity use
    geo_mw=5.4, geo_year=1405,         # ThinkGeoEnergy, 27 Jul 2026 (read at the source): "The 5.4 MW Meshginshahr geothermal power
                                       # plant ... connected to the country's electricity grid", "the first geothermal power plant to
                                       # be operational in Iran" (its headline says 5 MW, hence «حدودِ ۵»)
    turkey_mw=1797,                    # ThinkGeoEnergy, 12 Jan 2026, top 10 at year-end 2025 (read at the source): "Türkiye - 1,797 MW"
    mw_km2=(50.0, 86.5),               # PV on land: 86.5 MWdc/km2 = "0.35 MWDC/acre ... for fixed-tilt" (the arrays' own area),
                                       # Bolinger & Bolinger 2022 (LBNL, IEEE JPV); DC as GSA's PVOUT is per kWp. 50: our own
                                       # cautious whole-site figure (not LBNL's; its lowest median, tracking, is 59.3)
)
PLACES = dict(manjil=(36.74, 49.40), khaf=(34.57, 60.14), zabol=(31.03, 61.49), kerman=(30.28, 57.08), tehran=(35.69, 51.39))
SQUARE_AT = dict(iran=(33.35, 55.25), mideast=(33.05, 57.55))   # where the squares are drawn: open desert, for size only

# the photographs: file in data/energy/photos, credit, the line that says what it shows, the point the 9:16 crop is
# centred on (share of width, height), the camera's zoom from, to, a tone (CSS filter)
PHOTOS = dict(
    lut=("lut_kaluts_lrkrol.jpg", "Photo: Lrkrol · CC BY 4.0", "کلوت‌های لوت، استانِ کرمان", 0.72, 0.5, 1.03, 1.12, ""),
    mills=("nashtifan_hadjisaghati.jpg", "Photo: Sasan Hadji Saghati · CC BY 4.0", "آسیاب‌های بادیِ نشتیفان، خواف", 0.57, 0.5, 1.03, 1.10, ""),
    sabalan=("sabalan_lake_sarhangi.jpg", "Photo: Mehrdad Sarhangi · CC BY 3.0", "سبلان، استانِ اردبیل", 0.45, 0.5, 1.03, 1.12, ""),
    manjil=("manjil_sefidrud_javaheri.jpg", "Photo: Alireza Javaheri · CC BY 3.0", "توربین‌های منجیل و دریاچه‌ی سدِ سفیدرود", 0.33, 0.5, 1.03, 1.10, ""),
)
PV_SITES = ("berlin", "madrid", "riyadh", "kerman", "zahedan")
PV_NAMES = dict(berlin="برلین", madrid="مادرید", riyadh="ریاض", kerman="کرمان", zahedan="زاهدان")


def dec(v: float, n: int = 1) -> str:
    return fa(f"{v:.{n}f}".rstrip("0").rstrip(".")).replace(".", "٫")


def thou(n: int) -> str:
    return fa(f"{n:,}").replace(",", "٬")


# ── the map: Iran from space, its border, Tehran province ────────────────────────────────────────────────────────
def shapes() -> dict:
    from shapely.geometry import shape
    a0 = json.loads((ZOOM / "geob_adm0.geojson").read_text())["features"][0]["geometry"]
    teh = [f for f in json.loads((ZOOM / "geob_adm1.geojson").read_text())["features"] if f["properties"]["shapeName"] == "Tehran"]
    assert len(teh) == 1
    return dict(iran=a0, tehran=teh[0]["geometry"], iran_shape=shape(a0), tehran_shape=shape(teh[0]["geometry"]))


def area_km2(geom) -> float:
    from pyproj import Geod
    return abs(Geod(ellps="WGS84").geometry_area_perimeter(geom)[0]) / 1e6


def rings(geom, tol: float, keep: float = 0.02) -> list:
    from shapely.geometry import shape
    g = shape(geom).simplify(tol)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return [[[round(x, 3), round(y, 3)] for x, y in pl.exterior.coords] for pl in polys if pl.area > keep]


def tex() -> dict:
    from PIL import Image
    im = Image.open(ZOOM / "tex_iran.jpg").convert("RGB")
    w, h = im.size
    assert (w, h) == (2200, 1792), im.size
    BUILD.mkdir(parents=True, exist_ok=True)
    im.save(BUILD / "tex_iran.jpg", quality=92)
    return dict(file="tex_iran.jpg", bounds=list(TEX_BOX), w=w, h=h)


def onto_tex(src: Path, w: int, h: int, factor: int = 1) -> np.ndarray:
    """A raster averaged onto the grid of the picture of Iran (nan outside its data)."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    with rasterio.open(src) as r:
        x = r.read(1, out_shape=(r.height // factor, r.width // factor), resampling=Resampling.average).astype(np.float32)
        T = r.transform * r.transform.scale(r.width / x.shape[1], r.height / x.shape[0])
        x[~np.isfinite(x) | (x <= 0) | (x > 1e6)] = np.nan
    g = np.full((h, w), np.nan, np.float32)
    reproject(x, g, src_transform=T, src_crs="EPSG:4326", dst_transform=from_bounds(*TEX_BOX, w, h), dst_crs="EPSG:4326",
              resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)
    return g


def ramp(u: np.ndarray, stops) -> np.ndarray:
    stops = np.asarray(stops, float)
    x = np.clip(u, 0, 1) * (len(stops) - 1)
    k = np.clip(np.floor(x).astype(int), 0, len(stops) - 2)
    f = (x - k)[..., None]
    return stops[k] * (1 - f) + stops[k + 1] * f


def inside(S: dict, w: int, h: int) -> np.ndarray:
    from rasterio.features import geometry_mask
    from rasterio.transform import from_bounds
    return ~geometry_mask([S["iran"]], (h, w), from_bounds(*TEX_BOX, w, h))


def glow_sun(S: dict, T: dict) -> dict:
    """The sunshine of a year (GHI, kWh/m2) as a glow on the picture: deep amber at 1,400 to white-hot at 2,300."""
    from PIL import Image, ImageFilter
    g = onto_tex(GSA / "GHI.tif", T["w"], T["h"], factor=4)
    m = inside(S, T["w"], T["h"]) & np.isfinite(g)
    lo, hi = 1400.0, 2300.0
    u = np.clip((np.nan_to_num(g, nan=lo) - lo) / (hi - lo), 0, 1)
    rgb = ramp(u ** 1.6, [[120, 28, 12], [206, 64, 20], [244, 122, 28], [255, 178, 52], [255, 226, 130]])   # most of Iran is 1,900-2,250
    a = np.where(m, 0.34 + 0.52 * u ** 1.4, 0.0)
    im = Image.fromarray(np.dstack([rgb, 255 * a]).round().astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(1.2))
    im.save(BUILD / "glow_sun.png", optimize=True)
    return dict(file="glow_sun.png", legend=[[1400, "۱۴۰۰"], [1850, "۱۸۵۰"], [2300, "۲۳۰۰"]], lo=lo, hi=hi)


def glow_wind(S: dict, T: dict) -> dict:
    """The mean wind at 100 m (m/s) as a glow: nothing under 5.5, deep teal at 6, cyan at 8, white at 10.5 and up."""
    from PIL import Image, ImageFilter
    g = onto_tex(DATA / "gwa" / "IRN_wind-speed_100m.tif", T["w"], T["h"], factor=2)
    m = inside(S, T["w"], T["h"]) & np.isfinite(g)
    lo, hi = 5.5, 10.5
    u = np.clip((np.nan_to_num(g, nan=0.0) - lo) / (hi - lo), 0, 1)
    rgb = ramp(u, [[10, 70, 96], [20, 150, 170], [70, 220, 236], [190, 250, 255], [255, 255, 255]])
    a = np.where(m & (u > 0), 0.10 + 0.85 * u ** 0.9, 0.0)
    im = Image.fromarray(np.dstack([rgb, 255 * a]).round().astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(1.0))
    im.save(BUILD / "glow_wind.png", optimize=True)
    return dict(file="glow_wind.png", legend=[[6, "۶"], [8, "۸"], [10, "۱۰"]], lo=lo, hi=hi)


# ── the numbers ──────────────────────────────────────────────────────────────────────────────────────────────────
def mean_in(S: dict, path: Path, factor: int) -> float:
    """The area-weighted mean of a solar atlas raster inside Iran's border."""
    import rasterio
    from rasterio.features import geometry_mask
    with rasterio.open(path) as r:
        x = r.read(1, out_shape=(r.height // factor, r.width // factor)).astype(float)
        T = r.transform * r.transform.scale(factor, factor)
    m = ~geometry_mask([S["iran"]], x.shape, T)
    x[(x <= 0) | ~np.isfinite(x)] = np.nan
    lat = T.f + T.e * (np.arange(x.shape[0]) + 0.5)
    w = np.cos(np.radians(lat))[:, None] * np.ones_like(x)
    ok = m & np.isfinite(x)
    assert ok.sum() / m.sum() > 0.99
    return float((x * w)[ok].sum() / w[ok].sum())


def ember() -> dict:
    import pandas as pd
    d = pd.read_csv(DATA / "ember" / "generation_yearly_global.csv", low_memory=False)
    row = lambda area, src: float(d[(d.Area == area) & (d.Year == 2025) & (d["Electricity source"] == src)]["Generation (TWh)"].iloc[0])   # noqa: E731
    share = float(d[(d.Area == "Iran") & (d.Year == 2025) & (d["Electricity source"] == "Wind and solar")]["Share of generation (%)"].iloc[0])
    return dict(gen=row("Iran", "Total generation"), demand=row("Iran", "Demand"), me_demand=row("Middle East", "Demand"), ws_share=share)


def pvgis() -> dict:
    out = {}
    for k in PV_SITES + ("ahvaz", "yazd", "tehran"):
        t = json.loads((DATA / "pvgis" / f"{k}.json").read_text())["outputs"]["totals"]["fixed"]
        out[k] = dict(yield_=float(t["E_y"]), heat=float(t["l_tg"]))
    return out


def numbers(S: dict) -> dict:
    E = ember()
    A_ir, A_teh = area_km2(S["iran_shape"]), area_km2(S["tehran_shape"])
    ghi = mean_in(S, GSA / "GHI.tif", 4)                     # kWh/m2 a year
    pvout = mean_in(S, GSA / "PVOUT.tif", 1)                 # kWh/kWp a year
    sun_twh = ghi * A_ir * 1e6 / 1e9                          # TWh a year on all of Iran
    hour = sun_twh / 8766.0                                    # TWh in an average hour of the year
    hi_d, lo_d = LIT["mw_km2"][1], LIT["mw_km2"][0]
    per_km2 = lambda d: pvout * d * 1e3 / 1e9                  # noqa: E731  (TWh a year from a km2 of panels)
    sq = dict((k, [E[k] / per_km2(hi_d), E[k] / per_km2(lo_d)]) for k in ("demand", "me_demand"))
    plant = [pvout * d * 1e3 / (ghi * 1e6) for d in (lo_d, hi_d)]   # electricity / sunlight on a plant's whole land (rows, gaps)
    return dict(ember=E, area_iran=A_ir, area_tehran=A_teh, ghi=ghi, pvout=pvout, sun_twh=sun_twh, hour_twh=hour, plant_share=plant,
                hour_share=hour / E["gen"], ratio_year=sun_twh / E["gen"], pv=pvgis(),
                square=dict(iran_km2=sq["demand"], iran_side=[math.sqrt(a) for a in sq["demand"]], iran_share=[100 * a / A_ir for a in sq["demand"]],
                            me_km2=sq["me_demand"], me_side=[math.sqrt(a) for a in sq["me_demand"]],
                            me_share=[100 * a / A_ir for a in sq["me_demand"]], gw_iran=E["demand"] / pvout * 1e3))


# ── the photographs ──────────────────────────────────────────────────────────────────────────────────────────────
def photos() -> dict:
    """Each photograph cut to 9:16 around its point (1620 x 2880, or 1080 x 1920 when the picture is smaller)."""
    from PIL import Image, ImageOps
    out = {}
    for key, (file, credit, what, fx, fy, z0, z1, tone) in PHOTOS.items():
        src, dst = DATA / "photos" / file, BUILD / f"photo_{key}.jpg"
        if not dst.exists() or dst.stat().st_mtime < max(src.stat().st_mtime, Path(__file__).stat().st_mtime):
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            w, h = im.size
            cw = min(w, round(h * 9 / 16))
            ch = round(cw * 16 / 9)
            x0 = min(max(0, round(fx * w - cw / 2)), w - cw)
            y0 = min(max(0, round(fy * h - ch / 2)), h - ch)
            size = (1620, 2880) if cw >= 1300 else (1080, 1920)
            im.crop((x0, y0, x0 + cw, y0 + ch)).resize(size, Image.LANCZOS).save(dst, quality=90)
        out[key] = dict(file=dst.name, credit=credit, what=what, zoom=[z0, z1], tone=tone)
    return out


# ── the words ────────────────────────────────────────────────────────────────────────────────────────────────────
SCENES = ("sun", "heat", "wind", "square", "sabalan", "today")


def words(n: dict) -> dict:
    E, pv, sq = n["ember"], n["pv"], n["square"]
    assert 0.85 < n["hour_share"] < 1.0, n["hour_share"]                  # «آفتابِ یک ساعت ... تقریباً برقِ یک سال»
    ghi = 100 * round(n["ghi"] / 100)
    assert ghi == 2000, n["ghi"]                                          # the caption's «سالی حدودِ ۲۰۰۰ کیلووات‌ساعت»
    assert max(sq["iran_share"]) < 0.3, sq["iran_share"]                 # «پنل روی کمتر از ۰٫۳٪ خاکِ ایران» at both densities
    heat = [-pv[k]["heat"] for k in ("kerman", "zahedan", "yazd", "tehran")]
    assert all(8.5 < h < 10.5 for h in heat), heat                        # «فقط حدودِ ۱۰٪» on the plateau
    assert 12 < -pv["ahvaz"]["heat"] < 14                                 # (the hot lowland loses more; in the comment)
    kb = pv["kerman"]["yield_"] / pv["berlin"]["yield_"]
    assert round(kb, 1) == 1.6, kb                                        # «۱٫۶ برابرِ برلین»
    kr = pv["kerman"]["yield_"] / pv["riyadh"]["yield_"]
    assert 0.96 < kr < 1.04 and pv["zahedan"]["yield_"] >= 0.99 * pv["riyadh"]["yield_"], kr   # «هم‌پای ریاض»
    side = 10 * round(sum(sq["iran_side"]) / 20)
    assert side == 60 and sq["iran_side"][0] < 60 < sq["iran_side"][1], sq["iran_side"]     # «مربعی ۶۰ در ۶۰ کیلومتر»
    assert 0.5 < sq["me_share"][0] and sq["me_share"][1] < 1.2, sq["me_share"]               # «حدودِ ۱٪ خاکِ ایران»
    assert E["ws_share"] < 1.0                                            # «کمتر از ۱٪»
    return dict(
        scenes=dict(
            sun=("آفتابِ یک ساعت روی ایران // {تقریباً برقِ یک سالِ کشور}",
                 "انرژیِ خام، میانگینِ شب و روز // پنل روی کمتر از ۰٫۳٪ خاکِ ایران، برقِ یک سال را می‌دهد"),
            heat=("گرما پنل را ضعیف می‌کند؟ // {فقط حدودِ ۱۰٪}",
                  "پنلِ کرمان هم‌پای ریاض؛ %s برابرِ برلین // فلاتِ بلند پنل را خنک نگه می‌دارد" % dec(kb)),
            wind=("نشتیفانِ خواف: // {قرن‌ها آسیابِ بادی}",
                  "دکلِ خواف: بادِ حدودِ %s متر بر ثانیه // تابستان تندتر؛ همان وقتِ کولرها" % fa(int(LIT["khaf_ms"]))),
            square=("برقِ یک سالِ ایران: // {مربعی %s در %s کیلومتر}" % (fa(side), fa(side)),
                    "برقِ کلِ خاورمیانه: حدودِ ۱٪ خاکِ ایران // حسابِ سالانه؛ بدونِ شب و ذخیره"),
            sabalan=("زیرِ سبلان // {گرمای زمین برق شد}",
                     "مشکین‌شهر، %s: اولین نیروگاه، حدودِ %s مگاوات // ترکیه روی همین کمربند: %s مگاوات"
                     % (fa(LIT["geo_year"]), fa(round(LIT["geo_mw"])), thou(LIT["turkey_mw"]))),
            today=("آفتاب و باد هست؛ // {باید ساخت}",
                   "۲۰۲۵: خورشید و باد کمتر از ۱٪ برقِ ایران // «ایران فقط نفت دارد»؟ جوابش همین ویدیوست")),
        wind_before=("کوه‌ها باد را // {در درّه‌ها تند می‌کنند}", "منجیل: درّه‌ی سفیدرود // خواف و زابل: بادِ ۱۲۰ روزه"),   # the owner,
                     # 24 Nov 2026: "Do topographies make winds heavier?": only where they squeeze it (gaps, corridors)
        sun=dict(place="ایران", legend="تابشِ خورشید، کیلووات‌ساعت بر مترمربع در سال"),
        heat=dict(unit="برقِ سالانه‌ی یک کیلووات پنل، کیلووات‌ساعت", names=PV_NAMES, ratio="%s برابر" % dec(kb)),
        wind=dict(manjil="منجیل", khaf="خواف", zabol="زابل", legend="باد در ارتفاعِ ۱۰۰ متر، متر بر ثانیه"),
        square=dict(iran="برقِ ایران", mideast="برقِ خاورمیانه", tehran="استانِ تهران", note="اندازه‌ها برای مقایسه"),
        sources=dict(sun="Global Solar Atlas 2.0 (Solargis, World Bank) · Ember 2025 · EOX Sentinel-2",
                     heat="PVGIS 5.3 (EU JRC, SARAH-3)",
                     wind="Global Wind Atlas 4 (DTU, World Bank) · Mohamadi 2021",
                     square="Global Solar Atlas · LBNL 2022 · Ember 2025",
                     sabalan="ThinkGeoEnergy 2026",
                     today="Ember 2025"),
    )


def count(s: str) -> float:
    """Words a reader takes in: digits and signs count 0.4 (the rule of src/onebit_reading.py)."""
    toks = [t for t in str(s).replace("//", " ").replace("{", "").replace("}", "").split() if re.search(r"[\w؀-ۿ۰-۹]", t)]
    return sum(0.4 if re.match(r"^[\d۰-۹٪%٫٬.,:+\-−–()\[\]/«»؟?؛]+$", t) else 1.0 for t in toks)


def reading(W: dict, k: str) -> float:
    full = list(W["scenes"][k])
    half: list = []
    if k == "sun":
        half += [W["sun"]["legend"]]
    elif k == "heat":
        half += [W["heat"]["unit"]] + list(PV_NAMES.values())
    elif k == "wind":
        full += list(W["wind_before"])
        half += [W["wind"][x] for x in ("manjil", "khaf", "zabol", "legend")]
    elif k == "square":
        half += [W["square"][x] for x in ("iran", "mideast", "tehran", "note")]
    return 1.0 + (sum(map(count, full)) + 0.5 * sum(map(count, half))) / 2.5


# ── the clock ────────────────────────────────────────────────────────────────────────────────────────────────────
# the small lines come in when the one before has been read (2.5 words a second, and 0.4 s); a scene ends when its last
# line has been read and has stood 1.5 s more (the owner's reading rule of 24 Nov 2026)
READ, HOLD, GAP = 2.5, 1.5, 0.4
CUES = dict(
    sun=dict(glow=[0.0, 0.9], legend=2.2, small=4.2),         # the headline stands from frame 0, with the place's name
    heat=dict(bars=[0.5, 2.9], ratio=3.2, small=3.9),          # the bars are looked at before the first line
    wind=dict(glow=[0.3, 1.5], legend=1.6, chips=[1.2, 4.6, 5.0], manjil=[0.0, 3.6]),   # v3: Manjil's pin in the gap flight
                                                                  # (0-3.6 s), Khaf and Zabol in the corridor; turn: film()
    square=dict(fly=[0.0, 2.2], iran=[1.4, 2.2], small=4.0),   # the Middle East's square comes with the first small line
    sabalan=dict(small=3.0),
    today=dict(small=2.6),
)
END_HOLD = dict(today=1.0)                                    # the last line stands a little longer


def need(s: str) -> float:
    return count(s) / READ


def schedule(first: float, smalls: list) -> list:
    out = [first]
    for x in smalls[:-1]:
        out.append(round(out[-1] + need(x) + GAP, 2))
    return out


# the camera: [t, lon, lat of the anchor point, log10 of screen px per degree of latitude, anchor x, y]
VIEW = dict(
    sun=[[0.0, 53.6, 32.3, math.log10(55), 540, 1060], [14.0, 54.2, 32.0, math.log10(61), 540, 1060]],
    wind=[[0.0, 53.8, 32.3, math.log10(56), 540, 1060], [8.0, 55.4, 32.6, math.log10(63), 540, 1060]],
    square=[[0.0, 53.8, 32.3, math.log10(56), 540, 1060], [2.2, 54.9, 33.6, math.log10(96), 540, 1060],
            [16.0, 55.1, 33.6, math.log10(104), 540, 1060]],
)


def film() -> dict:
    S = shapes()
    n = numbers(S)
    W = words(n)
    T = tex()
    sun, wind = glow_sun(S, T), glow_wind(S, T)
    cues = json.loads(json.dumps(CUES))
    t, scenes = 0.0, []
    for k in SCENES:
        title, small = W["scenes"][k]
        sc = dict(key=k, start=t, title=title, small=small, source=W["sources"][k])
        smalls = [x for x in small.split(" // ") if x] if small else []
        if k == "wind":                                       # the first headline and its lines are read over the map
            first = max(cues[k]["chips"][-1] + 0.6, 0.4 + need(W["wind_before"][0] + " " + W["wind_before"][1]) + 2.6)   # v3: room for
                                                                                         # the Manjil flight and the streamlines
            cues[k].update(turn=round(first, 2), swap=[round(first - 0.5, 2), round(first + 0.4, 2)], small=round(first + 0.4 + need(title) + GAP, 2))
            sc.update(before=W["wind_before"][0], before_small=W["wind_before"][1], turn=cues[k]["turn"])
        at = schedule(cues[k]["small"], smalls)
        sc["small_at"] = at
        cues[k]["small"] = at
        done = at[-1] + need(smalls[-1]) + HOLD + END_HOLD.get(k, 0.0)
        if k == "square":
            cues[k]["mideast"] = [at[0] - 0.2, at[0] + 0.6]
        L = math.ceil(4 * max(done, reading(W, k))) / 4
        sc["length"] = L
        scenes.append(sc)
        t += L
    sq = n["square"]
    out = dict(size=[1080, 1920], fps=FPS, end=t, scenes=scenes, cues=cues, view=VIEW, words=W, lat0=LAT0,
               map=dict(tex=T, sun=sun, wind=wind, iran=rings(S["iran"], 0.03), tehran=rings(S["tehran"], 0.01, 0.0)),
               places=PLACES, squares=dict(at=SQUARE_AT, iran_km=math.sqrt(sum(sq["iran_km2"]) / 2), me_km=math.sqrt(sum(sq["me_km2"]) / 2)),
               pv=dict(sites=list(PV_SITES), values={k: round(n["pv"][k]["yield_"]) for k in PV_SITES}),
               numbers={k: v for k, v in n.items() if k != "pv"} | dict(pv=n["pv"]),
               photos=photos(), cover_t=0.4)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> None:
    f = film()
    n = f["numbers"]
    E, sq = n["ember"], n["square"]
    print("sun: GHI %.1f kWh/m2/yr on %.0f km2 = %.0f TWh/yr; an average hour %.0f TWh = %.2f of 2025's %.1f TWh (x%.0f a year)"
          % (n["ghi"], n["area_iran"], n["sun_twh"], n["hour_twh"], n["hour_share"], E["gen"], n["ratio_year"]))
    print("pv: " + ", ".join("%s %.0f (heat %.1f %%)" % (k, v["yield_"], v["heat"]) for k, v in n["pv"].items()))
    print("square: PVOUT %.0f kWh/kWp; Iran %.1f TWh -> %.0f GW, %.0f-%.0f km2, side %.0f-%.0f km; Middle East %.0f TWh -> %.0f-%.0f km2 (%.2f-%.2f %% of Iran); Tehran province %.0f km2"
          % (n["pvout"], E["demand"], sq["gw_iran"], *sq["iran_km2"], *sq["iran_side"], E["me_demand"], *sq["me_km2"], *sq["me_share"], n["area_tehran"]))
    print("ember 2025: wind and solar %.2f %% of Iran's electricity" % E["ws_share"])
    print("clock: %.2f s, %d frames: " % (f["end"], round(f["end"] * FPS)) + ", ".join(f"{s['key']} {s['start']:g}+{s['length']:g}" for s in f["scenes"]))


if __name__ == "__main__":
    main()
