"""The ice sequel «برف و یخِ سبلان کجا رفت؟» (zagrosice_fa): the clock, every word and number, the tiles and the places,
written to outputs/onebit/zagrosice/film.json. The owner promised it in public under the Damavand reel (18-19 Nov 2026:
«زردکوه را هم جداگانه بررسی می‌کنم»; Sabalan «ایده‌ی خوبی برای یک ریل است»); on 28 Nov 2026 he said "please start and make
new reels". The Damavand reel (180k views) is the model: late-summer white measured by satellite, in 3D, daylight.

What it may say, and why (measure: src/alborzice_measure.py, outputs/alborzice_measure_zagros.log, 28 Nov 2026):
- The measured thing is the WHITE LEFT AT THE END OF SUMMER: snow, firn and clean ice (NDSI >= 0.40, nir >= 0.11) above a
  fixed height (Sabalan 3,800 m in a 12 km square, Zard-Kuh 3,600 m in a 27 km square), the lowest clear Landsat pass of
  15 Aug - 30 Sep each summer. Never "glacier area": ice under rock and dust is dark (Sabalan's glaciers often carry thick
  debris, Moussavi et al. 2009) and is not in the count; the film says «یخِ زیرِ سنگ و خاک در این شمارش نیست» (not «از فضا
  دیده نمی‌شود»: debris-covered glaciers ARE mapped from space; the audit of 28 Nov).
- The headline is a COUNT (the advisor, 28 Nov): summers that ended "almost bare", under 0.1 km2 (10 hectares) of white,
  1984-1999 against 2013-2026 (the eras of the Damavand reel). Robust to the floor: under 0.05, 0.10 and 0.15 km2 the early
  era has none at either mountain. No percentages and no areas on screen.
- The pictures are EXAMPLES, said so: the passes nearest each era's median on matching calendar days (Sabalan 9 Sept 1997,
  0.63 km2, and 9 Sept 2023, 0.06; Zard-Kuh 24 Sept 1996, 0.74, and 26 Sept 2020, 0.13; medians 0.69/0.14 and 0.74/0.12).
- Sabalan 1405 (2026) kept more white (Landsat 1.51 km2 on 16 Aug; Sentinel-2 0.8-0.9 on 4 Sept (two readers), before the mid-September
  snowfalls): the tile says so (viewers said this summer kept more snow).
- Zard-Kuh 1397 (2018): 0.00 km2 by Landsat (21 Sept) and by Sentinel-2 (26 and 31 Aug): «تقریباً هیچ».
- The rivers: Encyclopaedia Iranica, «Karun River i. Geography and hydrology» (read 28 Nov 2026): "The source of the Karun is
  the western spurs of Kuhrang ... not far from the source of the Zāyandarud, which flows eastwards onto the Isfahan plain";
  Moussavi et al. 2009: the Kuhrang and Bazoft rivers (Karun branches) originate from Zard-Kuh's glaciers. The lines drawn
  are HydroRIVERS reaches walked downstream from Zard-Kuh's slopes (src/zagrosice_maps.py), each asserted to pass its city.
- Iran's glaciers in five regions, Moussavi et al. 2009 (Annals of Glaciology 50(53), read 28 Nov 2026): Takht-e Soleyman,
  Damavand, Sabalan, Zard-Kuh, Oshtorankuh. Damavand's own fall is not robust (the posted reel's measure): not claimed.
- Cause: none on screen (no source read for these two mountains; wet and dry years move the series).

    python -I src/zagrosice_film.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rivers3d import words  # noqa: E402  (the owner's reading weight: a word 1, a number 0.4)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "alborzice"
BUILD = ROOT / "outputs" / "onebit" / "zagrosice"
FLOOR = 0.10                                  # km2: "almost bare" (10 hectares)
EARLY, LATE = (1984, 1999), (2013, 2026)
# Sabalan's recent example is 18 Aug 2018 (0.17 km2, 0.03 above the era's median; three weeks EARLIER in the season than
# the 1997 example, so it errs towards more white). Not 9 Sept 2023 (0.06: 0.08 under the median, would overstate; the
# film's own assert caught it), not 22 Sept 2019 (the wider square is mostly cloud), not 5 Sept 2013 (cumulus and shadows
# south-west of the summit, in the camera's foreground) - all looked at, 28 Nov 2026
EXAMPLES = dict(sabalan=("1997-09-09", "2018-08-18"), zardkuh=("1996-09-24", "2020-09-26"))
FA = "۰۱۲۳۴۵۶۷۸۹"
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def fa(x) -> str:
    return "".join(FA[int(c)] if c.isdigit() else c for c in str(x))


def jalali(d: str) -> tuple:
    """Gregorian 'YYYY-MM-DD' to the Persian solar date (jy, jm, jd): the 2820-year arithmetic of jalaali-js, as
    src/air.py (copied so this film does not import air.py)."""
    gy, gm, gd = (int(v) for v in d.split("-"))
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d_m[gm - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


# known dates (the calendar of the Statistical Centre of Iran): Nowruz 1405 = 21 March 2026, 7 Azar 1405 = 28 Nov 2026,
# 1 Mehr 1375 = 22 Sept 1996 (Gregorian leap year), 18 Shahrivar 1402 = 9 Sept 2023
assert jalali("2026-03-21") == (1405, 1, 1) and jalali("2026-11-28") == (1405, 9, 7)
assert jalali("1996-09-22") == (1375, 7, 1) and jalali("2023-09-09") == (1402, 6, 18)


def pdate(d: str) -> str:
    jy, jm, jd = jalali(d)
    return f"{fa(jd)} {MONTHS[jm - 1]}ِ {fa(jy)}"


def tiles(site: dict) -> dict:
    """The two eras' summers as tiles (Persian years), each measured summer's white and whether it ended almost bare."""
    by = {y["year"]: y for y in site["years"]}
    rows = []
    for y0, y1 in (EARLY, LATE):
        row = []
        for y in range(y0, y1 + 1):
            v = by.get(y)
            row.append(dict(py=y - 621, km2=None if v is None else v["km2"],
                            bare=None if v is None else v["km2"] < FLOOR))
        meas = [t for t in row if t["km2"] is not None]
        rows.append(dict(span=[y0 - 621, y1 - 621], tiles=row, n=len(meas), bare=sum(t["bare"] for t in meas)))
    return dict(rows=rows)


def scenes(S: dict) -> list[dict]:
    sab, zk = tiles(S["sabalan"]), tiles(S["zardkuh"])
    # the counts the film states (28 Nov 2026), asserted against the measure so a re-run cannot change them silently
    assert [(r["bare"], r["n"]) for r in sab["rows"]] == [(0, 12), (5, 12)], sab["rows"]
    assert [(r["bare"], r["n"]) for r in zk["rows"]] == [(0, 11), (6, 14)], zk["rows"]
    for name, (a, b) in EXAMPLES.items():
        v = {y["date"]: y["km2"] for y in S[name]["years"]}
        med_e, med_l = S[name]["median_early"], S[name]["median_late"]
        assert abs(v[a] - med_e) <= 0.07 and abs(v[b] - med_l) <= 0.05, (name, v.get(a), v.get(b), med_e, med_l)
    zk97 = [y for y in S["zardkuh"]["years"] if y["year"] == 2018][0]
    assert zk97["km2"] <= 0.005, zk97
    sab05 = [y for y in S["sabalan"]["years"] if y["year"] == 2026][0]
    assert sab05["km2"] >= 0.5, sab05
    sa, sb = EXAMPLES["sabalan"]
    za, zb = EXAMPLES["zardkuh"]
    assert jalali(sa)[1] in (5, 6) and jalali(sb)[1] in (5, 6)               # Mordad or Shahrivar
    assert sb[5:] <= sa[5:]                         # the recent example no later in the season (errs towards more white)
    assert jalali(za)[1] == jalali(zb)[1] == 7 and jalali(za)[2] <= 5 and jalali(zb)[2] <= 5   # early Mehr, both
    card_floor = "تقریباً بی‌برف: کمتر از ۱۰ هکتار برف و یخ"
    # 28 Nov 2026, two viewers' notes the owner accepted: (1) one column of text in reading order, nothing popping up in
    # a corner while the viewer reads («متن‌ها رو ... به ترتیب بنویس», answered «چشم حتما»): the date is ONE line under
    # the title that flips at the wipe's midpoint, the white is named on the next line, no chips at the frame's sides;
    # (2) a «کجا رفت؟» title promises an answer the film does not give (lakes reel: «نگفتید آب کجا رفت؟»): the title asks
    # what the measure answers, as the 180k Damavand reel did («آخرِ تابستان، چقدر برف و یخ ... می‌مانَد؟»)
    w0, w1 = 0.8, 2.6
    flip_at = round(w0 + (w1 - w0) * (1 - 0.5 ** (1 / 3)), 2)    # easeOut(p) = 0.5: the line at the frame's middle
    white_line = "سفید: برف و یخِ اندازه‌گیری‌شده"
    return [
        dict(key="hook", length=9.0, shot="sabalan", wipe=(w0, w1),
             title="آخرِ تابستان، روی {سبلان} // چقدر برف و یخ می‌ماند؟",
             small=f"تصویرِ ماهواره، {pdate(sa)} (نمونه) // {white_line}", small_at=[0.3, 3.0],
             flip=dict(line=0, at=flip_at, text=f"تصویرِ ماهواره، {pdate(sb)} (نمونه)"),
             card_words=[f"{pdate(sb)}"],
             sources="Landsat 5, 8 (USGS, via Microsoft Planetary Computer) · Copernicus DEM"),
        dict(key="sabalan_count", length=10.0, shot="sabalan", tiles=sab, mark=[dict(py=1405, text="۱۴۰۵: بیشتر ماند")],
             title="تابستان‌هایی که // {تقریباً بی‌برف} تمام شد",
             small=card_floor, small_at=[0.6], card_words=["۱۳۶۳ تا ۱۳۷۸ هیچ‌کدام از ۱۲", "۱۳۹۲ تا ۱۴۰۵ ۵ از ۱۲", "۱۴۰۵ بیشتر ماند"],
             card_at=[1.4, 2.4, 3.2, 4.8],
             sources="Landsat 4-9 (USGS) · each summer's least white, 15 Aug-30 Sep"),
        # both examples fall in early Mehr (3 Mehr 1375, 5 Mehr 1399): autumn in Persian, so the date line says the date
        dict(key="zardkuh", length=7.5, shot="zardkuh", wipe=(w0, w1),
             # the hook says «آخرِ تابستان»; Zard-Kuh's examples are in early Mehr (autumn): the title says so (audit, 28 Nov)
             title="{زردکوه} هم، اوایلِ پاییز",
             small=f"تصویرِ ماهواره، {pdate(za)} (نمونه) // {white_line}", small_at=[0.3, 3.0],
             flip=dict(line=0, at=flip_at, text=f"تصویرِ ماهواره، {pdate(zb)} (نمونه)"),
             card_words=[f"{pdate(zb)}"],
             sources="Landsat 5, 8 (USGS, via Microsoft Planetary Computer) · Copernicus DEM"),
        dict(key="zardkuh_count", length=10.0, shot="zardkuh", tiles=zk, mark=[dict(py=1397, text="۱۳۹۷: تقریباً هیچ")],
             title="تابستان‌هایی که // {تقریباً بی‌برف} تمام شد",
             small=card_floor, small_at=[0.6], card_words=["۱۳۶۳ تا ۱۳۷۸ هیچ‌کدام از ۱۱", "۱۳۹۲ تا ۱۴۰۵ ۶ از ۱۴", "۱۳۹۷ تقریباً هیچ"],
             card_at=[1.4, 2.4, 3.2, 4.8],
             sources="Landsat 4-9 (USGS) · Sentinel-2 (ESA) for 1397 · each summer's least white"),
        dict(key="rivers", length=8.5, map="rivers",
             title="کارون و زاینده‌رود // از دامنه‌های {زردکوه} // راه می‌افتند",          # not «همین کوه‌ها»: neither starts on Sabalan
             pins=[("zardkuh", 0.4), ("ahvaz", 2.4), ("isfahan", 3.4)], draw=[("karun", 0.8, 3.4), ("zayandeh", 1.6, 4.2)],
             sources="Encyclopaedia Iranica (Karun River) · Moussavi et al. 2009 · HydroRIVERS (WWF) · GMT relief"),
        dict(key="icemap", length=12.0, map="iran",
             title="یخچال‌های ایران: {پنج} منطقه",
             small="سفیدیِ این ریل: برف و یخِ تمیز // یخِ زیرِ سنگ و خاک در این شمارش نیست", small_at=[3.4, 4.6],
             pins=[("takht", 0.4), ("damavand", 0.7), ("sabalan", 1.0), ("zardkuh", 1.3), ("oshtoran", 1.6)],
             chips=[dict(text="ریلِ قبل", at=2.0, on=["takht", "damavand"]), dict(text="این ریل", at=2.4, on="sabalan"),
                    dict(text="این ریل", at=2.4, on="zardkuh"), dict(text="؟", at=2.8, on="oshtoran")],
             sources="Moussavi et al. 2009, Annals of Glaciology 50(53) · Natural Earth"),
        dict(key="end", length=10.0, map="iran",
             title="{اشترانکوه} را هم بسنجم؟",
             small="اگر می‌خواهید ادامه بدهم، با بازنشر انگیزه بدهید // برای کسی بفرستید که سبلان یا زردکوه را دیده",
             small_at=[1.4, 2.6], pins=[("oshtoran", 0.0)], sources=""),
    ]


PLACES = {   # lon, lat, name; mountains at their GLO-30 summits (28 Nov 2026), Oshtorankuh at the inventory's 33°20'N 49°18'E
    "sabalan": (47.8365, 38.2671, "سبلان"), "zardkuh": (50.0772, 32.3646, "زردکوه"),
    "takht": (50.961, 36.3754, "تخت‌سلیمان و علم‌کوه"), "damavand": (52.109, 35.9553, "دماوند"),
    "oshtoran": (49.30, 33.333, "اشترانکوه"), "ahvaz": (48.684, 31.318, "اهواز"), "isfahan": (51.668, 32.654, "اصفهان"),
}


def reading(sc: list[dict]) -> None:
    """The house rule (rivers3d.reading): at least 1 s + the words at 2.5 a second (headline and small lines in full;
    chips, pins and card words at half), and 3 s after the last string comes in."""
    for s in sc:
        full = words(s["title"].replace("//", " ")) + words((s.get("small") or "").replace("//", " "))
        half = sum(words(c["text"]) for c in s.get("chips", [])) + sum(words(PLACES[p][2]) for p, _ in s.get("pins", []))
        half += sum(words(x) for x in s.get("card_words", []))
        need = 1.0 + (full + 0.5 * half) / 2.5
        last = max([0.0] + list(s.get("small_at", [])) + [c["at"] for c in s.get("chips", [])] + [a for _, a in s.get("pins", [])]
                   + list(s.get("card_at", [])) + [b for _, _, b in s.get("draw", [])])
        s["reading"] = dict(words=full + 0.5 * half, need=round(need, 2), last=last)
        assert s["length"] >= need - 1e-9, (s["key"], s["length"], need)
        assert s["length"] >= last + 3.0 - 1e-9, (s["key"], s["length"], last)


def film() -> dict:
    S = json.loads((DATA / "series.json").read_text())
    sc = scenes(S)
    reading(sc)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    maps = json.loads((BUILD / "maps" / "maps.json").read_text()) if (BUILD / "maps" / "maps.json").exists() else {}
    out = dict(size=[1080, 1920], fps=25, scenes=sc, end=round(t, 3), places={k: dict(lon=v[0], lat=v[1], name=v[2]) for k, v in PLACES.items()},
               examples={k: dict(before=a, after=b, before_fa=pdate(a), after_fa=pdate(b)) for k, (a, b) in EXAMPLES.items()},
               floor_km2=FLOOR, maps=maps)
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in sc:
        r = s["reading"]
        print(f"{s['key']:14s} {s['start']:6.2f} + {s['length']:4.1f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last at {r['last']:.1f} s")
    print(f"end {t:.2f} s; examples:", {k: (v['before_fa'], v['after_fa']) for k, v in out["examples"].items()})
    return out


if __name__ == "__main__":
    film()
