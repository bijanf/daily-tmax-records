"""«این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟» (arctic_fa): the words, numbers, pictures, camera and clock of the reel on
Rostami, Fallah et al. (2026), "Towards a theoretical understanding of Arctic amplification dynamics", npj Climate and
Atmospheric Science 9:173, doi 10.1038/s41612-026-01439-z.

The paper is about the Arctic atmosphere and holds no result for Iran, and how strongly the warming Arctic changes the
waves of the mid-latitudes is debated (IPCC AR6 WG1, Cross-Chapter Box 10.1: low confidence). So the reel asks nothing
about the Arctic over its opening picture. Six scenes, one idea each, no chart, no narration (the owner, 1 Dec 2026:
at most 60 s; the first 3 s decide; the mechanism as a picture on real places):

  1 hook    low over the rain system of 7 Nov 2026 (16 Aban 1405; NOAA-21 VIIRS), turning, with that hour's wind at
            250 hPa (ERA5 reanalysis): where does it get its fuel? From two things (textbook: Catto et al. 2019). The
            camera stays on the system for the first 3 s and rises afterwards.
  2 waves   the system came on the jet stream's waves, like most rainy days in Iran (Alijani & Harman 1985: over 70 per
            cent of precipitation days).
  3 warm    the first fuel's two ends on the Earth with their measured warming between the paper's two periods (NASA
            GISTEMP: about 1.5 C around the pole, about 0.3 C around the equator); the conclusion and its hedge together.
  4 paper   what the paper shows: in most climate models, with very high emissions (a scenario, not a forecast), water
            vapour becomes decisive too at the North Pole.
  5 limit   what it is not about: Iran's rain; the question stays open. The paper's card.
  6 call    the owner's call, and one question for the comments.

Every number on screen is computed here from the files of src/get_arctic.py and asserted against the value its words
carry. The model table is the paper's own (not public; see get_arctic.py); MPI-ESM1-2-HR is left out as in the released
code. The screen says "most models" and prints no share and no dots.

    python -I src/arctic.py      writes outputs/onebit/arctic/film.json; prints the numbers and the reading-time table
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
LEFT_OUT = ("MPI-ESM1-2-HR",)                                            # left out of the wave diagnostics in the paper's Methods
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
SCENES = ("hook", "waves", "warm", "paper", "limit", "call")
PLACES = dict(iran=(32.3, 54.3), pole=(89.9, 53.0), system=(36.5, 49.0), jet=(56.0, 30.0),
              iran_low=(32.8, 51.8), system_low=(36.0, 50.6))             # where the two names stand during the low pass


def words(n: dict) -> dict:
    g = n["gistemp"]
    span = lambda a, b: f"{persian_year(a)} تا {persian_year(b)}"       # noqa: E731
    sky = "NASA VIIRS (NOAA-21) · ERA5 wind, 250 hPa · 7 Nov 2026 // north of 62 N: Blue Marble + sea ice (GHRSST MUR)"
    return dict(
        tag="هوا و اقلیم",
        scenes=dict(
            hook=("این سامانه‌ی بارشی // {سوختش را از کجا می‌آورد؟}", "از دو چیز: اختلافِ دمای قطب و استوا، // و بخارِ آب"),
            waves=("این سامانه سوارِ موج‌های رودباد آمد، // {مثلِ بیشترِ روزهای بارانیِ ما}", ""),
            warm=(f"گرم شدنِ هوا، {span(*NOW)} // نسبت به {span(*THEN)}:", ""),
            paper=("مقاله‌ی ما: در قطبِ شمال // {بخارِ آب هم تعیین‌کننده می‌شود}", ""),
            limit=("این مقاله درباره‌ی قطبِ شمال است، // {نه بارانِ ایران}", "گرم شدنِ قطب بر بارانِ ما // اثر دارد؟ چقدر؟ هنوز نمی‌دانیم"),
            call=("اگر می‌خواهید ادامه بدهم، // {با بازنشر انگیزه بدهید}", "با هم آگاهی را بیشتر می‌کنیم")),
        sources=dict(
            hook=sky,
            waves=sky + " // Alijani & Harman 1985 · Catto et al. 2019",
            warm="NASA GISTEMP v4 · 64-90 N; 24 S-24 N // debate: IPCC AR6 WG1, Cross-Chapter Box 10.1 // picture: NASA VIIRS, Blue Marble, sea ice · wind: ERA5",
            paper="Rostami, Fallah et al. 2026 (npj Clim. Atmos. Sci.) // CMIP6 models, SSP5-8.5 // picture: NASA VIIRS, Blue Marble, sea ice · wind: ERA5",
            limit="doi.org/10.1038/s41612-026-01439-z // picture: NASA VIIRS, Blue Marble, sea ice · wind: ERA5",
            call=sky),
        hook=dict(iran="ایران", system="۱۶ آبانِ ۱۴۰۵"),
        waves=dict(jet="رودباد (جت‌استریم)", pole="قطبِ شمال"),
        warm=dict(less=f"اطرافِ استوا: حدودِ {dec(g['24S-24N'])} درجه", more=f"اطرافِ قطبِ شمال: حدودِ {dec(g['64N-90N'])} درجه",
                  so="پس نزدیکِ زمین، اختلافِ دمای این دو کم شده", hedge="اثرش بر موج‌های رودباد؟ هنوز محلِ بحث است",
                  at_more=[70.0, 0.0], at_less=[6.0, 0.0]),            # where each tag stands: latitude, longitude from the camera's
        paper=dict(how="در بیشترِ مدل‌های اقلیمی، // با انتشارِ خیلی زیادِ گازهای گلخانه‌ای // (سناریو، نه پیش‌بینی)",
                   when=f"آینده‌ی دور: {span(2080, 2100)}"),
        limit=dict(title="Towards a theoretical understanding of Arctic amplification dynamics", authors="Rostami, Fallah et al. (2026)",
                   journal="npj Climate and Atmospheric Science"),
        call=dict(ask="۱۶ آبان در شهرِ شما باران آمد؟"),
    )


def count(s: str) -> float:
    """Words a reader takes in: digits and signs count 0.4, Latin-only strings nothing (src/onebit_reading.py)."""
    if not re.search(r"[؀-ۿ]", str(s)):
        return 0.0
    toks = [t for t in str(s).replace("//", " ").replace("{", "").replace("}", "").split() if re.search(r"[\w؀-ۿ۰-۹]", t)]
    return sum(0.4 if re.match(r"^[\d۰-۹٪%٫٬.,:+\-−–()\[\]/«»؟?؛]+$", t) else 1.0 for t in toks)


def strings(w: dict, k: str) -> tuple[list, list]:
    """A scene's strings: those read in full (the headline, the small line, the plates) and the labels (half weight)."""
    full = [w["scenes"][k][0], w["scenes"][k][1]]
    half: list = []
    if k == "hook":
        half += [w["hook"]["iran"], w["hook"]["system"]]
    elif k == "waves":
        half += [w["waves"]["jet"], w["waves"]["pole"]]
    elif k == "warm":
        full += [w["warm"][x] for x in ("less", "more", "so", "hedge")]
    elif k == "paper":
        full += [w["paper"]["how"]]
        half += [w["paper"]["when"]]
    elif k == "call":
        full += [w["call"]["ask"]]
    return full, half


def reading(w: dict, k: str) -> float:
    """1 s + (headline, small line and plates + half the labels) / 2.5 words a second."""
    full, half = strings(w, k)
    return 1.0 + (sum(map(count, full)) + 0.5 * sum(map(count, half))) / 2.5


# ── the clock ────────────────────────────────────────────────────────────────────────────────────────────────────
# moments inside a scene (seconds after its start); the score plays to them
CUES = dict(
    hook=dict(answer=2.0, rise=[3.2, 6.2]),              # the camera stays low over the system for the first 3.2 s
    waves=dict(jet=1.2, pole=1.6),
    warm=dict(less=1.2, more=2.4, so=7.2),               # the hedge lands with the conclusion (one cue)
    paper=dict(how=1.2),
    limit=dict(card=0.6),
    call=dict(icon=1.0, ask=2.4))
LAST = dict(hook=CUES["hook"]["rise"][1], waves=CUES["waves"]["pole"] + 0.5, warm=CUES["warm"]["so"] + 0.5, paper=CUES["paper"]["how"] + 0.5,
            limit=CUES["limit"]["card"] + 0.6, call=CUES["call"]["ask"] + 0.5)
LEAD = 1.0                                                               # seconds a scene's camera takes over from the one before
# The camera of each scene, keyframes [t, latitude and longitude it looks at, its range from that place (Earth radii),
# its tilt off the vertical there (degrees), the compass direction it looks to, its focal length (px), and where its
# axis meets the stage (x, y)]. The Earth rests wherever nothing has to be shown by moving it (a full frame of clouds
# that drifts costs about 30 Mbit/s); the wind's dashes keep every hold alive.
FAR = 11.0                                                               # a camera far enough to see nearly half the Earth
far = lambda disc: round(disc * math.sqrt((FAR + 1) ** 2 - 1))          # noqa: E731  the focal length for a disc of that radius (px)


def flight(low0: list, low1: list, high: list, t1: float, t2: float, bow: float = 0.0, step: float = 0.1) -> list:
    """The opening's camera path, a key every `step` s, each reached at a steady pace: from low0 to low1 in t1 s
    without a start-up (the first frame already moves), then up to `high` by t2 while the low pass's own pace dies
    away, so nothing halts between the two. The range and the focal length are laid out in logarithms. On the way
    up the camera bows `bow` degrees of longitude to the side and comes back (east of the Caspian Sea two passes of
    the satellite meet in a straight edge; the bow keeps that edge at the frame's side while the picture is large)."""
    logs = (2, 5)
    pack = lambda k: [math.log(v) if i in logs else float(v) for i, v in enumerate(k)]                    # noqa: E731
    a, b, c = pack(low0), pack(low1), pack(high)
    pace = [(y - x) / t1 for x, y in zip(a, b)]
    aim = [z - w * (t2 - t1) / 2 for z, w in zip(c, pace)]              # what the eased move aims at; the dying pace adds the rest
    keys = []
    for i in range(round(t2 / step) + 1):
        t = min(i * step, t2)
        if t <= t1:
            x = [p + w * t for p, w in zip(a, pace)]
        else:
            u = (t - t1) / (t2 - t1)
            x = [q + (z - q) * u * u * (3 - 2 * u) + w * (t - t1) * (1 - u / 2) for q, z, w in zip(b, aim, pace)]
            x[1] += bow * math.sin(math.pi * u) ** 2
        keys.append([round(t, 3)] + [round(math.exp(v) if i in logs else v, 5) for i, v in enumerate(x)] + ["l"])
    return keys


# the opening: low over the rain system (about 670 km up, coming down to 540 km: at the range of 0.17 the picture's
# own pixels are about as large as the screen's), from the south-west, the head of the Persian Gulf in front and the
# Caspian Sea behind the clouds, turning round the system towards the south while closing in; then up to the whole Earth
VIEW = dict(
    hook=flight([34.5, 51.5, 0.22, 67.0, 50.0, 1500, 540, 1000], [34.9, 51.2, 0.17, 64.0, 16.0, 1500, 540, 1000],
                [61.0, 53.0, FAR, 0.0, 0.0, far(730), 540, 1030], CUES["hook"]["rise"][0], CUES["hook"]["rise"][1], bow=-8.0),
    waves=[[0.0, 55.0, 53.0, 1.6, 40.0, 0.0, 1500, 540, 780]],
    warm=[[0.0, 40.0, 60.0, FAR, 0.0, 0.0, far(540), 540, 900], [16.0, 40.0, 46.0, FAR, 0.0, 0.0, far(540), 540, 900]],
    paper=[[0.0, 78.0, 40.0, 2.0, 30.0, 10.0, 1600, 540, 900]],
    limit=[[0.0, 38.5, 51.0, FAR, 0.0, 0.0, far(1168), 540, 1100]],
    call=[[0.0, 58.0, 50.0, FAR, 0.0, 0.0, far(730), 540, 1030]])


def seconds(w: dict) -> list[float]:
    """Each scene: long enough to read, and a hold of 3 s after its last picture lands; rounded up to 0.25 s."""
    return [math.ceil(4 * max(reading(w, k), LAST[k] + 3.0)) / 4 for k in SCENES]


def table(w: dict, secs: list) -> str:
    """The reading-time table (counted before any preview): words, the time to read them, the last cue, the length."""
    rows = ["scene    words  (full + labels/2)   read   last cue + 3   length"]
    for k, sec in zip(SCENES, secs):
        full, half = strings(w, k)
        a, b = sum(map(count, full)), 0.5 * sum(map(count, half))
        rows.append(f"{k:7s} {a + b:6.1f}  ({a:4.1f} + {b:4.1f})      {reading(w, k):5.1f}   {LAST[k] + 3.0:10.1f}   {sec:6.2f}")
    rows.append(f"total   {sum(sum(map(count, strings(w, k)[0])) + 0.5 * sum(map(count, strings(w, k)[1])) for k in SCENES):6.1f}"
                f"{'':40s}{sum(secs):6.2f} s   ({sum(sum(map(count, strings(w, k)[0])) + 0.5 * sum(map(count, strings(w, k)[1])) for k in SCENES) / sum(secs):.2f} words a second)")
    return "\n".join(rows)


def film() -> dict:
    g, nn, m = gistemp(), noaa(), models()
    lines, jet = jet_lines()
    above = dict(h=int((m.h > D_LINE).sum()), m=int((m.m > D_LINE).sum()), e=int((m.e > D_LINE).sum()))
    n = dict(gistemp=g, noaa=nn, models=len(m), above=above, share_above=round(100 * above["e"] / len(m)), jet=jet,
             ratio_tropics=g["64N-90N"] / g["24S-24N"], ratio_globe=g["64N-90N"] / g["Glob"])
    # the words carry the numbers: assert them against the data
    assert round(g["64N-90N"], 1) == 1.5 and round(g["24S-24N"], 1) == 0.3, (g["64N-90N"], g["24S-24N"])
    if nn:                                                               # the second estimate, on its own belts (60-90 N, 20 S-20 N)
        assert 1.0 < nn["60N.90N"] < 1.8 and 0.2 < nn["20S.20N"] < 0.45 and nn["60N.90N"] / nn["20S.20N"] > 3.0, nn
    assert len(m) == 33 and above["e"] / len(m) > 0.7 and above["h"] / len(m) < 0.35, (len(m), above)   # «در بیشترِ مدل‌های اقلیمی», in the far future
    assert (m.e > m.h).all(), "a model whose D falls"
    assert jet["max_near_iran"] >= 40.0, jet                             # a jet over Iran and its neighbours on that hour
    w = words(n)
    secs = seconds(w)
    assert sum(secs) <= 60.0, f"the film is {sum(secs)} s long, over the owner's 60 s:\n{table(w, secs)}"
    starts = [sum(secs[:i]) for i in range(len(SCENES))]
    return dict(
        fps=onebit.FPS, size=list(onebit.SIZES["reel"]), cover_t=2.6, end=float(sum(secs)), cues=CUES, view=VIEW, lead=LEAD, places=PLACES,
        scenes=[dict(key=k, start=float(starts[i]), length=float(secs[i]), title=w["scenes"][k][0], small=w["scenes"][k][1],
                     source=w["sources"][k]) for i, k in enumerate(SCENES)],
        numbers={k: v for k, v in n.items()}, table=table(w, secs),
        colours=dict(paper="#FBF7F0", ink="#1d140c", gold="#F6C445", temp="#D8452E", vapour="#2B7FD9", less="#BDE7B0", more="#FA8072",
                     cool="#f3ead8", wind="#FFFFFF"),
        maps=dict(world="world.jpg", day="day_20261107.jpg", near="near_20261107.jpg", near_box=[20.0, 90.0, 10.0, 62.0],
                  close="close_20261107.jpg", close_box=[38.0, 64.0, 23.0, 43.0], day_fade=[56.0, 62.0], ice="ice.png", ice_lat0=40.0),
        jet=dict(lines=lines, min=JET_MIN, core=JET_CORE, alt=0.012), border=border(),
        words={k: v for k, v in w.items() if k not in ("scenes", "sources")})


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    ice()
    data = film()
    (BUILD / "film.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    n = data["numbers"]
    print("GISTEMP, 2006-2024 minus 1986-2005:", {k: round(v, 3) for k, v in n["gistemp"].items() if k in ("Glob", "64N-90N", "24S-24N", "44N-64N", "24N-44N")})
    print("NOAAGlobalTemp, same periods:", {k: round(v, 3) for k, v in n["noaa"].items()})
    print("models with three periods (SSP5-8.5):", n["models"], "| above D = 0.03:", n["above"])
    print("jet:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in n["jet"].items()})
    print(data["table"])
    print("saved", BUILD / "film.json")


if __name__ == "__main__":
    main()
