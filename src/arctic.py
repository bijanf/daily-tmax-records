"""«این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟» (arctic_fa): the words, numbers, pictures and clock of the reel on
Rostami, Fallah et al. (2026), "Towards a theoretical understanding of Arctic amplification dynamics", npj Climate and
Atmospheric Science 9:173, doi 10.1038/s41612-026-01439-z.

The paper is about the Arctic atmosphere and holds no result for Iran, and how strongly the warming Arctic changes the
waves of the mid-latitudes is debated (IPCC AR6 WG1, Cross-Chapter Box 10.1: low confidence). So the reel asks nothing
about the Arctic over its opening picture. It opens on a real picture of a rain system over Iran (NOAA-21 VIIRS,
7 Nov 2026 = 16 Aban 1405) with that hour's wind at 250 hPa (ERA5 reanalysis) and asks where the system gets its fuel:
textbook physics (the temperature difference between the high and the low latitudes, and the heat that water vapour
releases when it condenses; Catto et al. 2019). Then: the system came on the jet stream's waves, like most rainy days
in Iran (Alijani & Harman 1985: over 70 per cent of precipitation days); the measured warming around the pole against
the tropics (NASA GISTEMP, the paper's two periods) with the hedge said on the picture; the paper's result (the
diabatic number D of each CMIP6 model against the threshold 0.03, SSP5-8.5); the paper's limit in plain words; the
owner's call.

Every number on screen is computed here from the files of src/get_arctic.py and asserted against the value its words
carry. The model table is the paper's own (not public; see get_arctic.py); MPI-ESM1-2-HR is left out as in the released
code. The screen says "most models" and prints no share.

    python -I src/arctic.py      writes outputs/onebit/arctic/film.json and the narration's text; prints the numbers
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit  # noqa: E402
from onebit import fa  # noqa: E402

ROOT = onebit.ROOT
DATA = ROOT / "data" / "arctic"
BUILD = ROOT / "outputs" / "onebit" / "arctic"
THEN, NOW = (1986, 2005), (2006, 2024)                                   # the paper's two periods (its Fig. 1)
D_LINE = 0.03                                                            # the paper's threshold of the diabatic number
LEFT_OUT = ("MPI-ESM1-2-HR",)                                            # the paper's filter (historical D 0.25, R 5.7)
BELTS = (("64N-90N", 64, 90), ("44N-64N", 44, 64), ("24N-44N", 24, 44), ("24S-24N", -24, 24), ("44S-24S", -44, -24),
         ("64S-44S", -64, -44), ("90S-64S", -90, -64))                    # GISTEMP's belts, the tropics as one
JET_MIN, JET_CORE = 30.0, 50.0                                           # m/s: where a line is drawn; where it is bright


def dec(v: float, n: int = 1) -> str:
    return fa(f"{v:.{n}f}").replace(".", "٫")


def persian_year(y: int) -> str:
    return fa(str(y - 621))                                              # the solar year that holds most of year y


# ── the numbers ──────────────────────────────────────────────────────────────────────────────────────────────────
def gistemp() -> dict:
    """NASA GISTEMP v4, each latitude belt: mean of 2006-2024 minus mean of 1986-2005 (degrees C)."""
    z = pd.read_csv(DATA / "ZonAnn.Ts+dSST.csv", na_values=["***", "****", "*****"]).set_index("Year")
    d = z.loc[NOW[0]:NOW[1]].mean() - z.loc[THEN[0]:THEN[1]].mean()
    return {k: float(d[k]) for k in z.columns}


def noaa() -> dict:
    """NOAAGlobalTemp v6, the same difference for 60-90 N, 20 S-20 N and the globe (the second estimate)."""
    out = {}
    for belt in ("60N.90N", "20S.20N", "90S.90N"):
        p = DATA / f"noaa_{belt}.asc"
        if not p.exists():
            return {}
        s = pd.read_csv(p, sep=r"\s+", header=None, usecols=[0, 1], names=["year", "anom"]).set_index("year").anom
        out[belt] = float(s.loc[NOW[0]:NOW[1]].mean() - s.loc[THEN[0]:THEN[1]].mean())
    return out


def models() -> pd.DataFrame:
    """The diabatic number D of every CMIP6 model that has the historical period, 2040-2060 and 2080-2100 under SSP5-8.5."""
    t = pd.read_csv(DATA / "regime_diagnostics.csv")
    t = t[~t.model.isin(LEFT_OUT)]
    pick = lambda period, scen: t[(t.period == period) & (t.scenario == scen)].set_index("model").D   # noqa: E731
    df = pd.concat(dict(h=pick("historical", "historical"), m=pick("mid_century", "ssp585"), e=pick("end_century", "ssp585")), axis=1).dropna()
    return df.sort_values("e")


# ── the jet stream of the hour: lines along the wind at 250 hPa ────────────────────────────────────────────────────
def jet_lines() -> tuple[list, dict]:
    """Lines that follow the ERA5 wind at 250 hPa on 7 Nov 2026 09 UTC wherever it blows at 30 m/s or more, north of
    the equator, spaced about 2.5 degrees apart. Each line: [[lat, lon, speed], ...] every 80 km or so."""
    d = xr.open_dataset(DATA / "era5_uv250_20261107T0900.nc", engine="netcdf4")
    u, v = d["u"].squeeze().values.astype(float), d["v"].squeeze().values.astype(float)
    lat, lon = d["latitude"].values.astype(float), d["longitude"].values.astype(float)
    assert lat[0] > lat[-1] and abs(lon[0]) < 1e-6 and abs(lon[1] - lon[0] - 0.5) < 1e-6, "an ERA5 grid of another form"
    sp = np.hypot(u, v)

    def at(la: float, lo: float) -> tuple[float, float]:              # bilinear, around the globe in longitude
        y = (lat[0] - la) / 0.5
        x = (lo % 360.0) / 0.5
        j0, i0 = int(np.clip(math.floor(y), 0, len(lat) - 2)), int(math.floor(x)) % len(lon)
        fy, fx, i1 = float(np.clip(y - j0, 0, 1)), x - math.floor(x), (i0 + 1) % len(lon)
        w = ((1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx)
        pick = lambda a: w[0] * a[j0, i0] + w[1] * a[j0, i1] + w[2] * a[j0 + 1, i0] + w[3] * a[j0 + 1, i1]   # noqa: E731
        return pick(u), pick(v)

    step = 80.0                                                          # km
    cell = 2.5
    taken: set = set()

    def walk(la: float, lo: float, sign: float) -> list:
        pts = []
        for _ in range(140):
            a, b = at(la, lo)
            s = math.hypot(a, b)
            if s < JET_MIN - 6 or not (2.0 < la < 88.0):
                break
            # a midpoint step along the wind, on the sphere
            dla = sign * step * b / s / 111.2
            dlo = sign * step * a / s / (111.2 * max(math.cos(math.radians(la)), 0.05))
            a2, b2 = at(la + dla / 2, lo + dlo / 2)
            s2 = math.hypot(a2, b2) or 1.0
            la += sign * step * b2 / s2 / 111.2
            lo += sign * step * a2 / s2 / (111.2 * max(math.cos(math.radians(la)), 0.05))
            key = (round(la / cell), round((lo % 360.0) / cell))
            if key in taken and len(pts) > 3:
                break
            pts.append([la, lo, s2])
        return pts

    seeds = [(float(sp[j, i]), float(lat[j]), float(lon[i])) for j in range(0, len(lat), 4) for i in range(0, len(lon), 6)
             if 6.0 <= lat[j] <= 86.0 and sp[j, i] >= JET_MIN]
    lines = []
    for s, la, lo in sorted(seeds, reverse=True):                        # the strongest wind first
        if (round(la / cell), round((lo % 360.0) / cell)) in taken:
            continue
        back, fwd = walk(la, lo, -1.0), walk(la, lo, 1.0)
        line = back[::-1] + [[la, lo, s]] + fwd
        if len(line) < 12:
            continue
        for p in line:
            taken.add((round(p[0] / cell), round((p[1] % 360.0) / cell)))
        lines.append([[round(p[0], 2), round(((p[1] + 180.0) % 360.0) - 180.0, 2), round(p[2], 1)] for p in line])
    # the facts the picture's words carry: a jet of 40 m/s or more over Iran and its neighbours on that hour
    box = sp[(lat <= 42.0) & (lat >= 24.0)][:, (lon >= 38.0) & (lon <= 64.0)]
    facts = dict(max_near_iran=float(box.max()), share_over_40=float((box >= 40.0).mean()), lines=len(lines),
                 hour=str(d["valid_time"].values.ravel()[0])[:16])
    return lines, facts


def ice() -> Path:
    """ice.png: the sea ice of 7 Nov 2026 as a weight (0 = none, 255 = close ice), 40-90 N, 10 px a degree, read from
    the colours of the GHRSST MUR layer (its scale runs blue, green, yellow, red and white with the concentration).
    Only for the picture: where the day's satellite picture ends (north of about 62 N the November sun stands too low
    for a daylight picture) the Blue Marble shows open water."""
    from PIL import Image, ImageFilter
    out = BUILD / "ice.png"
    a = np.asarray(Image.open(DATA / "ice_20261107.png").convert("RGBA")).astype(float)
    r, g, al = a[..., 0], a[..., 1], a[..., 3]
    w = np.where(r > 200, 1.0, np.where((g > 150) & (r > 150), 0.8, np.where(g > 150, 0.55, 0.3)))
    w = np.where(al > 0, w, 0.0)
    assert w[:60].mean() > 0.9 and w[300:].mean() < 0.05, "the ice is not where the Arctic's ice lies"   # north of 84 N; south of 60 N
    Image.fromarray(np.round(255 * w).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.2)).save(out)
    return out


def border() -> list:
    """Iran's border (Natural Earth 50 m), the largest ring, thinned to about 12 km."""
    import cartopy.io.shapereader as shp
    rd = shp.Reader(shp.natural_earth(resolution="50m", category="cultural", name="admin_0_countries"))
    geom = next(r.geometry for r in rd.records() if r.attributes["ADMIN"] == "Iran")
    poly = max(getattr(geom, "geoms", [geom]), key=lambda g: g.area).simplify(0.1)
    return [[round(y, 3), round(x, 3)] for x, y in poly.exterior.coords]


# ── the words ────────────────────────────────────────────────────────────────────────────────────────────────────
SCENES = ("hook", "fuels", "warm", "line", "paper", "call")
PLACES = dict(iran=(32.3, 54.3), pole=(89.9, 53.0), system=(36.5, 49.0), jet=(56.0, 30.0), cold=(80.0, 53.0), warm=(27.0, 20.0),
              vapour=(36.0, 49.5))


def words(n: dict) -> dict:
    g = n["gistemp"]
    span = lambda a, b: f"{persian_year(a)} تا {persian_year(b)}"       # noqa: E731
    return dict(
        tag="هوا و اقلیم",
        scenes=dict(
            hook=("این سامانه‌ی بارشی // {سوختش را از کجا می‌آورد؟}", "از دو چیز: اختلافِ دمای قطب و استوا، // و بخارِ آب"),
            fuels=("این سامانه سوارِ موج‌های رودباد آمد، // {مثلِ بیشترِ روزهای بارانیِ ما}", ""),
            warm=(f"گرم شدنِ هوا، {span(*NOW)} // نسبت به {span(*THEN)}:", ""),
            line=("مقاله‌ی ما: در قطبِ شمال // {بخارِ آب چقدر مهم می‌شود؟}", ""),
            paper=("این مقاله درباره‌ی قطبِ شمال است، // {نه بارانِ ایران}", "این‌که گرم شدنِ قطب بر بارانِ ما // اثر دارد یا نه، و چقدر، هنوز پرسشی باز است"),
            call=("اگر می‌خواهید ادامه بدهم، // {با بازنشر انگیزه بدهید}", "با هم آگاهی را بیشتر می‌کنیم")),
        sources=dict(
            hook="NASA VIIRS (NOAA-21) · ERA5 wind, 250 hPa · 7 Nov 2026 // north of 62 N: Blue Marble + sea ice (GHRSST MUR)",
            fuels="NASA VIIRS (NOAA-21) · ERA5 wind, 250 hPa · 7 Nov 2026 // north of 62 N: Blue Marble + sea ice (GHRSST MUR) // Alijani & Harman 1985 · Catto et al. 2019",
            warm="NASA GISTEMP v4 · 64-90 N; 24 S-24 N // debate: IPCC AR6 WG1, Cross-Chapter Box 10.1",
            line="Rostami, Fallah et al. 2026 (npj Clim. Atmos. Sci.) // CMIP6 models, SSP5-8.5",
            paper="doi.org/10.1038/s41612-026-01439-z",
            call="NASA VIIRS (NOAA-21) · ERA5 wind, 250 hPa · 7 Nov 2026 // north of 62 N: Blue Marble + sea ice (GHRSST MUR)"),
        hook=dict(iran="ایران", pole="قطبِ شمال", system="سامانه‌ی بارشیِ ۱۶ آبانِ ۱۴۰۵", jet="رودباد (جت‌استریم)"),
        fuels=dict(one="سوختِ اول: اختلافِ دمای قطب و استوا", two="سوختِ دوم: بخارِ آب", two_small="وقتی ابر می‌شود، گرما آزاد می‌کند",
                   cold="هوای سرد", warm="هوای گرم"),
        warm=dict(less=f"اطرافِ استوا: حدودِ {dec(g['24S-24N'])} درجه", more=f"اطرافِ قطبِ شمال: حدودِ {dec(g['64N-90N'])} درجه",
                  so="پس نزدیکِ زمین، // اختلافِ دمای قطب و استوا کم شده", hedge="اثرش بر موج‌های رودباد؟ // هنوز محلِ بحثِ دانشمندان است",
                  north="قطبِ شمال", equator="استوا", south="قطبِ جنوب", unit="درجه گرم‌تر", hot="64N-90N", mid="24S-24N",
                  belts=[dec(g[k]) for k, _, _ in BELTS]),
        line=dict(dot="هر نقطه: یک مدلِ اقلیمی (شبیه‌سازیِ رایانه‌ای)", above="بالای خط: بخارِ آب هم تعیین‌کننده می‌شود", below="پایینِ خط: اختلافِ دما تعیین‌کننده است",
                  past=f"گذشته: {span(1980, 2000)}", mid=f"آینده‌ی نزدیک‌تر: {span(2040, 2060)}", far=f"آینده‌ی دور: {span(2080, 2100)}",
                  end="در آینده‌ی دور، بیشترِ مدل‌ها بالای خط",           # the years stand on the card's chip above it
                  scenario="با انتشارِ خیلی زیادِ گازهای گلخانه‌ای // (سناریو، نه پیش‌بینی)"),
        paper=dict(title="Towards a theoretical understanding of Arctic amplification dynamics", authors="Rostami, Fallah et al. (2026)",
                   journal="npj Climate and Atmospheric Science", free="رایگان؛ لینک در کامنتِ اول"),
        call=dict(send="برای کسی بفرستید که می‌گوید // «قطب فقط کمی گرم‌تر می‌شود، همین»"),
    )


def count(s: str) -> float:
    """Words a reader takes in: digits and signs count 0.4, Latin-only strings nothing (src/onebit_reading.py)."""
    if not re.search(r"[؀-ۿ]", str(s)):
        return 0.0
    toks = [t for t in str(s).replace("//", " ").replace("{", "").replace("}", "").split() if re.search(r"[\w؀-ۿ۰-۹]", t)]
    return sum(0.4 if re.match(r"^[\d۰-۹٪%٫٬.,:+\-−–()\[\]/«»؟?؛]+$", t) else 1.0 for t in toks)


def reading(w: dict, k: str) -> float:
    """1 s + (headline and small line + half the labels) / 2.5 words a second."""
    full = [w["scenes"][k][0], w["scenes"][k][1]]
    half: list = []
    if k == "hook":
        half += [w["hook"][x] for x in ("iran", "pole", "system", "jet")]
    elif k == "fuels":
        full += [w["fuels"]["one"], w["fuels"]["two"], w["fuels"]["two_small"]]
        half += [w["fuels"]["cold"], w["fuels"]["warm"], w["hook"]["jet"]]
    elif k == "warm":
        full += [w["warm"]["less"], w["warm"]["more"], w["warm"]["so"], w["warm"]["hedge"]]
        half += [w["warm"][x] for x in ("north", "equator", "south", "unit")]
    elif k == "line":
        full += [w["line"]["end"], w["line"]["scenario"], w["line"]["above"], w["line"]["below"]]
        half += [w["line"][x] for x in ("dot", "past", "far")]
    elif k == "paper":
        full += [w["paper"]["free"]]
    elif k == "call":
        full += [w["call"]["send"]]
    return 1.0 + (sum(map(count, full)) + 0.5 * sum(map(count, half))) / 2.5


# ── the owner's narration (he reads over the finished silent film, about 1.5 words a second, pauses included) ────────
VOICE = dict(
    hook="این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟ از دو چیز: اختلافِ دمای قطب و استوا، و بخارِ آب.",
    fuels="این سامانه سوارِ موج‌های رودباد آمد، مثلِ بیشترِ روزهای بارانیِ ما. این موج‌ها مثلِ ماشینِ دوگانه‌سوز دو سوخت دارند.",
    warm="اطرافِ استوا حدودِ سه‌دهمِ درجه گرم‌تر شده، اطرافِ قطبِ شمال حدودِ یک‌ونیم درجه. پس نزدیکِ زمین، اختلافِ دما کم شده. "
         "اثرش بر موج‌های رودباد هنوز محلِ بحث است.",
    line="در مقاله‌ی ما هر نقطه یک مدلِ اقلیمی است. بالای خط، بخارِ آب هم تعیین‌کننده می‌شود. با انتشارِ خیلی زیادِ گازهای گلخانه‌ای، "
         "در آینده‌ی دور بیشترِ مدل‌ها بالای خط‌اند.",
    paper="این مقاله درباره‌ی قطبِ شمال است، نه بارانِ ایران. اثرِ گرم شدنِ قطب بر بارانِ ما هنوز پرسشی باز است.",
    call="اگر می‌خواهید ادامه بدهم، با بازنشر انگیزه بدهید. با هم آگاهی را بیشتر می‌کنیم.")
VOICE_WPS, VOICE_SLACK = 1.5, 0.75                                       # his pace (13 Nov 2026); a breath a scene


def spoken(k: str) -> float:
    """Seconds the owner needs to read a scene's narration."""
    return len(VOICE[k].split()) / VOICE_WPS + VOICE_SLACK


# ── the clock ────────────────────────────────────────────────────────────────────────────────────────────────────
# moments inside a scene (seconds after its start); the score plays to them
CUES = dict(
    hook=dict(pull=[1.4, 3.8], answer=2.0, jet=3.2, pole=3.8),
    fuels=dict(one=4.2, cold=4.8, warm=5.3, two=8.0, glow=[8.0, 9.0]),
    warm=dict(less=0.5, bars=[0.9, 4.5], more=4.1, so=8.2, hedge=8.2),      # the hedge lands with the conclusion, never after it
    line=dict(dots=[0.5, 1.5], labels=1.8, mid=[7.0, 8.6], far=[11.0, 12.6], end=13.4, scenario=14.2),
    paper=dict(card=0.4, free=8.4),
    call=dict(icon=1.0, send=5.4))
LAST = dict(hook=CUES["hook"]["pole"] + 0.5, fuels=CUES["fuels"]["glow"][1], warm=CUES["warm"]["hedge"] + 0.5, line=CUES["line"]["scenario"] + 0.5,
            paper=CUES["paper"]["free"] + 0.5, call=CUES["call"]["send"] + 0.5)
# the globe: centre latitude, longitude, zoom, disc centre x, y and radius (px); keyframes [t, ...] inside each scene.
# The Earth rests wherever nothing has to be shown by moving it (a full frame of clouds that drifts costs about
# 30 Mbit/s); the wind's dashes keep every hold alive, dimly behind the cards too (film.js: look.jet).
VIEW = dict(
    hook=[[0.0, 33.5, 53.5, 2.9, 540, 1030, 730], [1.5, 34.0, 53.5, 2.8, 540, 1030, 730], [4.0, 61.0, 53.0, 1.0, 540, 1030, 730]],
    fuels=[[0.0, 61.0, 53.0, 1.0, 540, 1030, 730]],
    warm=[[0.0, 61.0, 53.0, 1.0, 540, 1030, 730]],
    line=[[0.0, 72.0, 40.0, 1.15, 540, 1030, 730]],
    paper=[[0.0, 38.5, 51.0, 1.6, 540, 1030, 730]],
    call=[[0.0, 58.0, 50.0, 1.0, 540, 1030, 730]])


def seconds(w: dict) -> list[float]:
    """Each scene: long enough to read, a hold of 3 s after its last picture lands, and long enough for the owner's
    narration; rounded up to 0.25 s."""
    return [math.ceil(4 * max(reading(w, k), LAST[k] + 3.0, spoken(k))) / 4 for k in SCENES]


def film() -> dict:
    g, nn, m = gistemp(), noaa(), models()
    lines, jet = jet_lines()
    above = dict(h=int((m.h > D_LINE).sum()), m=int((m.m > D_LINE).sum()), e=int((m.e > D_LINE).sum()))
    n = dict(gistemp=g, noaa=nn, models=len(m), above=above, share_above=round(100 * above["e"] / len(m)), jet=jet,
             ratio_tropics=g["64N-90N"] / g["24S-24N"], ratio_globe=g["64N-90N"] / g["Glob"])
    # the words carry the numbers: assert them against the data
    assert round(g["64N-90N"], 1) == 1.5 and round(g["24S-24N"], 1) == 0.3, (g["64N-90N"], g["24S-24N"])
    assert 4.0 < n["ratio_tropics"] < 6.0, n["ratio_tropics"]
    if nn:                                                               # the second estimate, on its own belts (60-90 N, 20 S-20 N)
        assert 1.0 < nn["60N.90N"] < 1.8 and 0.2 < nn["20S.20N"] < 0.45 and nn["60N.90N"] / nn["20S.20N"] > 3.0, nn
    assert n["share_above"] == 88 and len(m) == 33 and above["e"] == 29, (len(m), above)   # this table (not printed)
    assert above["e"] / len(m) > 0.7 and above["h"] / len(m) < 0.35, above                  # «بیشترِ مدل‌ها بالای خط» in the far future, not in the past
    assert (m.e > m.h).all(), "a model whose D falls"
    assert jet["max_near_iran"] >= 40.0, jet                             # a jet over Iran and its neighbours on that hour
    w = words(n)
    secs = seconds(w)
    starts = [sum(secs[:i]) for i in range(len(SCENES))]
    belts = [dict(key=k, lat0=a, lat1=b, v=round(g[k], 3), label=w["warm"]["belts"][i]) for i, (k, a, b) in enumerate(BELTS)]
    dots = [dict(h=round(float(r.h), 4), m=round(float(r.m), 4), e=round(float(r.e), 4)) for r in m.itertuples()]
    return dict(
        fps=onebit.FPS, size=list(onebit.SIZES["reel"]), cover_t=4.6, end=float(sum(secs)), cues=CUES, view=VIEW, places=PLACES,
        scenes=[dict(key=k, start=float(starts[i]), length=float(secs[i]), title=w["scenes"][k][0], small=w["scenes"][k][1],
                     source=w["sources"][k]) for i, k in enumerate(SCENES)],
        numbers={k: v for k, v in n.items()},
        colours=dict(paper="#FBF7F0", ink="#1d140c", gold="#F6C445", temp="#D8452E", vapour="#2B7FD9", less="#BDE7B0", more="#FA8072",
                     cool="#f3ead8", wind="#FFFFFF"),
        maps=dict(world="world.jpg", day="day_20261107.jpg", near="near_20261107.jpg", pxd=20, near_pxd=60, near_box=[20.0, 90.0, 10.0, 62.0],
                  day_fade=[56.0, 62.0], ice="ice.png", ice_lat0=40.0),
        jet=dict(lines=lines, min=JET_MIN, core=JET_CORE), border=border(), belts=belts, dots=dots, d_line=D_LINE, d_range=[0.016, 0.058],
        words={k: v for k, v in w.items() if k not in ("scenes", "sources")})


def voice_script(data: dict) -> str:
    """The narration, scene by scene, with each scene's window in the film (for the owner to read over the silent reel)."""
    clock = lambda t: fa(f"{int(t // 60)}:{int(t % 60):02d}")          # noqa: E731
    out = ["متنِ گفتار برای ریلِ «این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟»", f"طولِ فیلم: {fa(round(data['end']))} ثانیه. هر خط را در بازه‌ی خودش بخوانید؛ عجله لازم نیست.", ""]
    for i, sc in enumerate(data["scenes"], 1):
        n = len(VOICE[sc["key"]].split())
        out += [f"{fa(i)}) از {clock(sc['start'])} تا {clock(sc['start'] + sc['length'])}  ({fa(n)} کلمه، حدودِ {fa(round(n / VOICE_WPS))} ثانیه)", VOICE[sc["key"]], ""]
    return "\n".join(out)


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    ice()
    data = film()
    social = ROOT / "outputs" / "onebit" / "social"
    social.mkdir(parents=True, exist_ok=True)
    (social / "arctic_fa_voice_script_fa.txt").write_text(voice_script(data), encoding="utf-8")
    (BUILD / "film.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    n = data["numbers"]
    print("GISTEMP, 2006-2024 minus 1986-2005:", {k: round(v, 3) for k, v in n["gistemp"].items() if k in ("Glob", "64N-90N", "24S-24N", "44N-64N", "24N-44N")})
    print("  Arctic / tropics %.2f, Arctic / globe %.2f" % (n["ratio_tropics"], n["ratio_globe"]))
    print("NOAAGlobalTemp, same periods:", {k: round(v, 3) for k, v in n["noaa"].items()})
    print("models with three periods (SSP5-8.5):", n["models"], "| above D = 0.03:", n["above"], f"| {n['share_above']} %")
    print("jet:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in n["jet"].items()})
    print(f"{data['end']} s, {round(data['end'] * onebit.FPS)} frames:", ", ".join(f"{s['key']} {s['start']:g}+{s['length']:g}" for s in data["scenes"]))
    print("narration:", {k: (len(v.split()), round(spoken(k), 1)) for k, v in VOICE.items()}, "words, seconds")
    print("saved", BUILD / "film.json")


if __name__ == "__main__":
    main()
