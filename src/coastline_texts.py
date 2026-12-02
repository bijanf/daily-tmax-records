"""CASPIAN COAST THEN AND NOW (coastline_fa): every word, number and cue of the reel (Persian; {..} the headline's red key,
// line breaks), computed from the checked numbers, with the house reading rule (1 s + words / 2.5 a second, and 3 s after
the last string). Story approved by the owner on 30 Nov 2026 (feas_coastline/README.md).

    python -I src/coastline_texts.py       # prints each scene's reading time and writes them into outputs/onebit/coastline/film.json
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coastline_level import nasa  # noqa: E402
from shomal3d import fa, jalali, words  # noqa: E402

BUILD = ROOT / "outputs" / "onebit" / "coastline"
FA_MONTHS = "فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند".split()


def summary() -> dict:
    out = {}
    for r in csv.DictReader(open(ROOT / "data/coastline/summary.csv")):
        if r["later"] == "2026" and r["thr"] == "base" and r["rule"] in ("half", "strict"):
            out[(r["segment"], r["rule"])] = r
    return out


def fa_date(ymd: str) -> str:
    y, m, d = jalali(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:]))
    return f"{fa(d)} {FA_MONTHS[m - 1]} {fa(y)}"


def level_series() -> dict:
    """NASA altimetry (lake 270), monthly means of the 10-day values, as the chart card draws them; the 1374 peak."""
    S = nasa()
    by = {}
    for d, z in S:
        by.setdefault((d.year, d.month), []).append(z)
    keys = sorted(by)
    t = [k[0] + (k[1] - 0.5) / 12 for k in keys]
    z = [float(np.mean(by[k])) for k in keys]
    i = int(np.argmax(z))
    y1374 = np.mean([v for d, v in S if (d.year, d.month) >= (1995, 3) and (d.year, d.month) < (1996, 3)])
    y1405 = np.mean([v for d, v in S if (d.year, d.month) >= (2026, 3)])
    return dict(t=[round(x, 3) for x in t], z=[round(x, 3) for x in z], peak=[round(t[i], 3), round(z[i], 3)],
                drop=round(float(y1374 - y1405), 2), last=[round(t[-1], 3), round(z[-1], 3)],
                mean1374=round(float(y1374), 3), mean1405=round(float(y1405), 3))


def scenes(F: dict) -> list:
    S = summary()
    g_half, g_strict, a_half = S[("gomishan", "half")], S[("gomishan", "strict")], S[("astara", "half")]
    # Gomishan measured to the 1374 water edge (the gold line: the flooded lagoon's inner shore), audit round 1
    from coastline_landward import stats
    LW = stats()
    meds = [v[0] for v in LW.values()]
    p90 = min(v[1] for v in LW.values())
    area = float(g_half["gained_km2"])
    ast = float(a_half["shift_median_km"]) * 1000
    L = level_series()
    assert 2.3 <= L["drop"] <= 2.6, L["drop"]                       # «حدودِ ۲٫۵ متر»
    assert 4.4 <= min(meds) and max(meds) <= 5.4, meds                # «حدودِ ۵ کیلومتر»
    assert 8.5 <= p90 <= 9.0 and max(v[2] for v in LW.values()) <= 10.0, p90      # «جاهایی تا حدودِ ۹ کیلومتر» (p90 8.6-8.7, max 9.2-9.8)
    assert 180 <= area <= 220, area                                  # «حدودِ ۲۰۰ کیلومترِ مربع»
    assert 100 <= ast <= 170, ast                                    # «حدودِ ۱۳۰ متر»
    pg, pa = F["terrains"]["gomishan"]["pics"], F["terrains"]["astara"]["pics"]
    return [
        dict(key="hook", length=9.0, title="ساحلِ کاسپین // از ۱۳۷۴ چقدر {عقب رفته}؟", small="گمیشان، از ماهواره", small_at=[1.2],
             dates=[fa_date(pg["1995"]["date"]), "شهریور و مهرِ ۱۴۰۵"], flip=[3.0, 4.6],          # 2026: the median of the September passes
             sources="Landsat 5, 8, 9 (USGS, via Microsoft Planetary Computer) · SRTM / GMT"),
        dict(key="level", length=9.0, title="۱۳۷۴: {بالاترین} ترازِ دریا // در ۹۰ سالِ اخیر", small="حالا حدودِ ۲٫۵ متر پایین‌تر",
             small_at=[1.6], chart=dict(at=2.0, **L),
             sources="CASPCOM gauges (Baku, Makhachkala) · NASA altimetry"),
        dict(key="gomishan", length=12.5, title="گمیشان: لبه‌ی آب // حدودِ ۵ کیلومتر {عقب رفته}",
             small="جاهایی تا حدودِ ۹ کیلومتر // حدودِ ۲۰۰ کیلومترِ مربع حالا خشکی است", small_at=[2.6, 5.6],
             date="شهریور و مهرِ ۱۴۰۵",
             chips=[dict(text="خطِ طلایی: لبه‌ی آب در ۱۳۷۴", at=0.8, slot=0)],
             sources="Landsat 1995, 2026 (USGS) · Khoshravan et al. 2023"),
        dict(key="astara", length=11.5, title="همان ۲٫۵ متر، // در {آستارا}", small="ساحل فقط حدودِ ۱۳۰ متر عقب رفته // ساحلِ شیب‌دار کم جابه‌جا می‌شود",
             small_at=[3.4, 6.0], dates=[fa_date(pa["1995"]["date"]), fa_date(pa["2026"]["date"])], flip=[1.2, 2.6],
             chips=[dict(text="خطِ طلایی: لبه‌ی آب در ۱۳۷۴", at=3.0, slot=0)],
             sources="Landsat 1995, 2026 (USGS)"),
        dict(key="memory", length=11.0, title="پیش از ۱۳۷۴، // دریا {جلو آمده بود}",
             small="۱۳۵۴ تا حدودِ ۱۳۸۰: آستارا حدودِ ۴۵۰ متر، گمیشان حدودِ ۵ کیلومتر // درخت‌ها و خانه‌هایی زیرِ آب رفت",
             small_at=[1.4, 4.4], date=fa_date(pg["1995"]["date"]), sources="Kakroodi et al. 2014, Journal of Coastal Research"),
        dict(key="gorgan", length=8.0, title="خلیجِ گرگان: // تقریباً {نیمی از آبش} رفته", small="حدودِ ۵۶۰ کیلومترِ مربع در ۱۳۷۴، حدودِ ۲۹۴ در ۱۴۰۵",
             small_at=[1.6], dates=["شهریورِ ۱۳۷۴", "مرداد تا مهرِ ۱۴۰۵"], flip=[2.2, 3.4],          # 1374 long enough to see (audit 2)
             sources="Landsat (USGS), the Gorgan Bay reel's measure"),
        dict(key="end", length=9.52, title="دریا همه‌جا تقریباً همان‌قدر پایین آمد؛ // ساحلِ کم‌شیب {کیلومترها} عقب رفت",
             small="سؤالِ بعدی‌تان؟ // در کامنت بنویسید", small_at=[3.0, 3.0], sources=""),
    ]


def reading(sc: list) -> None:
    for s in sc:
        full = words(s["title"].replace("//", " ")) + words((s.get("small") or "").replace("//", " "))
        half = sum(words(c["text"]) for c in s.get("chips", [])) + sum(words(d) for d in s.get("dates", [])) + words(s.get("date"))
        if "chart" in s:
            half += 4
        need = 1.5 + (full + 0.5 * half) / 1.8          # the slower rule (owner, 1 Dec 2026: «still too fast»)
        last = max([0.0] + list(s.get("small_at", [])) + [c["at"] for c in s.get("chips", [])] + ([s["chart"]["at"]] if "chart" in s else []))
        s["reading"] = dict(words=full + 0.5 * half, need=round(need, 2), last=last)
        import math
        s["length"] = math.ceil(round(max(s["length"], need, last + 4.0) * 25, 6)) / 25   # grows, whole frames; the camera holds after its last key
        assert s["length"] >= need - 1e-9, (s["key"], s["length"], need)
        assert s["length"] >= last + 4.0 - 1e-9, (s["key"], s["length"], last)


def apply(F: dict) -> dict:
    sc = scenes(F)
    reading(sc)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    F.update(scenes=sc, end=round(t, 3), size=[1080, 1920], fps=25, tag="ساحلِ کاسپین", cover_t=0.4)
    F["places"] = dict(gomishan=dict(lat=37.07, lon=54.08, name="گمیشان"), astara=dict(lat=38.42, lon=48.87, name="آستارا"),
                       gorgan_bay=dict(lat=36.83, lon=53.75, name="خلیجِ گرگان"), anzali=dict(lat=37.48, lon=49.46, name="انزلی"))
    return F


def main() -> None:
    path = BUILD / "film.json"
    F = apply(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(F, ensure_ascii=False), encoding="utf-8")
    for s in F["scenes"]:
        r = s["reading"]
        print(f"{s['key']:9s} {s['start']:6.2f} + {s['length']:5.2f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last string at {r['last']:.1f} s")
    print("dates:", [s.get("dates") for s in F["scenes"] if s.get("dates")], "drop", F["scenes"][1]["chart"]["drop"], "end", F["end"])


if __name__ == "__main__":
    main()
